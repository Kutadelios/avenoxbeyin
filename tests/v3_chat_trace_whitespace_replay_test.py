import json
import sys
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch


SCRIPTS = Path(__file__).resolve().parents[1] / 'template/.claude/scripts'


class WhitespaceReplayTest(unittest.TestCase):
    def setUp(self):
        modules = patch.dict(sys.modules)
        modules.start()
        self.addCleanup(modules.stop)
        paths = patch.object(sys, 'path', [str(SCRIPTS), *sys.path])
        paths.start()
        self.addCleanup(paths.stop)
        import beyin_v3_chat_trace as trace
        self.trace = trace
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name).resolve() / 'vault'
        self.state = self.vault.parent / 'state'
        self.vault.mkdir()
        self.session = 'a' * 24
        self.summary = 'Sentetik deneyde sabit ray seçildi.'
        trace.configure(self.state, True)

    def change_separator(self, path, whitespace, newline):
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        prefix, boundary, last = raw.rpartition(b'\n\n')
        self.assertTrue(boundary)
        self.assertIn(self.summary.encode(), last)
        changed = (prefix + b'\n' + whitespace + b'\n' + last).replace(b'\n', newline)
        path.write_bytes(changed)
        return changed

    def test_normal_replay_preserves_space_only_separator(self):
        def write():
            return self.trace.write(self.vault, self.state, 'codex', self.session,
                                    self.summary, record=None)

        with patch.object(self.trace, 'datetime', wraps=datetime) as clock:
            clock.now.return_value = datetime(2024, 6, 15, 12, tzinfo=timezone.utc)
            first = write()
            self.assertEqual(first['status'], 'written')
            path = self.vault / first['source']
            before = self.change_separator(path, b'  ', b'\n')
            self.assertEqual(write()['status'], 'unchanged')
            self.assertEqual(path.read_bytes(), before)

    def test_interrupted_backfill_recovers_original_across_tab_separator(self):
        day = date(2023, 5, 12)

        def write(text, record):
            return self.trace.write(self.vault, self.state, 'claude', self.session,
                                    text, day=day, record=record)

        interrupted = Mock(side_effect=OSError('synthetic interruption'))
        with self.assertRaisesRegex(OSError, 'synthetic interruption'):
            write(self.summary, interrupted)
        interrupted.assert_called_once_with()
        marker = self.state / self.trace.SESSIONS / ('claude-' + self.session + '.json')
        self.assertIn('backfill_digest', json.loads(marker.read_text(encoding='utf-8')))
        path = self.vault / 'knowledge/conversations/2023-05.md'
        before = self.change_separator(path, b'\t', b'\r\n')
        record = Mock()
        result = write('Sentetik yeniden denemede farklı metin.', record)
        self.assertEqual(result['status'], 'unchanged')
        self.assertEqual(result['session_date'], day.isoformat())
        self.assertEqual(path.read_bytes(), before)
        record.assert_called_once_with()
        saved = json.loads(marker.read_text(encoding='utf-8'))
        self.assertNotIn('backfill_digest', saved)
        self.assertNotIn('backfill_month', saved)


if __name__ == '__main__':
    unittest.main()

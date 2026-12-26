import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(os.environ.get('BEYIN_TEST_REPO', Path(__file__).resolve().parents[1]))
SCRIPT = ROOT / 'template/.claude/scripts/beyin_v3_references.py'
SPEC = importlib.util.spec_from_file_location('references_under_test', SCRIPT)
references = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(references)


class AbsoluteReferenceTest(unittest.TestCase):
    def test_absolute_targets_require_full_vault_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp).resolve()
            source = vault / 'AGENTS.md'
            source.touch()
            note = vault / 'archive/notes/guide.md'
            note.parent.mkdir(parents=True)
            note.touch()
            index = references._note_index(vault)
            cases = [
                ('/notes/guide.md', False),
                (str(vault / 'notes/guide.md'), False),
                ('notes/guide.md', True),
                ('/archive/notes/guide.md', True),
                ('/ARCHIVE/NOTES/GUIDE', True),
                (str(vault / 'ARCHIVE/NOTES/GUIDE'), True),
            ]
            # Exercise the index even on case-insensitive hosts and ignore external root files.
            with patch.object(references, '_exists', return_value=False):
                for target, expected in cases:
                    with self.subTest(target=target):
                        self.assertIs(references._live(vault, source, target, index), expected)


if __name__ == '__main__':
    unittest.main()

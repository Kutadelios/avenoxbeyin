"""An indexed note without passages can still make a folder link ambiguous."""
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


RESEARCH = Path(__file__).resolve().parents[1] / 'extras' / 'ruya' / 'research'


class RuyaRankingEmptyLinkTargetTest(unittest.TestCase):
    def test_empty_root_note_prevents_false_link_in_both_directions(self):
        with patch.dict(sys.modules), patch.object(
                sys, 'path', [str(RESEARCH), str(RESEARCH.parent), *sys.path]), \
                closing(sqlite3.connect(':memory:')) as db:
            import corpus
            import ranking

            db.row_factory = sqlite3.Row
            view = object.__new__(corpus.Corpus)
            view.db = db
            view._add_fold(db)
            view.key = b'synthetic-test-key'
            view.ready = True
            view.policy = SimpleNamespace(sensitive_fold=corpus.canonical)
            view.state = None
            view.redact = lambda text, state: (text, 0)
            # Ordinary tables suffice because lexical results are controlled below.
            db.executescript('''
                CREATE TABLE docs (
                    id TEXT PRIMARY KEY, locator TEXT, path TEXT, title TEXT,
                    body_start INTEGER, reason TEXT, links TEXT, tags TEXT,
                    sha TEXT, kind TEXT, date TEXT, area TEXT, derived INTEGER,
                    event TEXT, record_id TEXT, source_key TEXT
                );
                CREATE TABLE fragments (
                    id TEXT PRIMARY KEY, doc_id TEXT, section TEXT,
                    start INTEGER, end INTEGER, offset INTEGER, stop INTEGER
                );
                CREATE TABLE terms (id TEXT, title TEXT, body TEXT);
                CREATE TABLE remote_terms (id TEXT, title TEXT, body TEXT);
            ''')
            notes = {
                'source': ('Gun/Odak.md', 'Ortak konu.\n[[A/Karar]] [[B/Sonuc]]'),
                'empty': ('A/Karar.md', ''),
                'near': ('Gun/A/Karar.md', 'Karar ayrıntısı.'),
                'unique': ('B/Sonuc.md', 'Sonuç ayrıntısı.'),
                'word': ('Metin.md', 'Ortak konu.'),
            }
            files = {path: text.encode('utf-8') for path, text in notes.values()}
            view.file_bytes = files.__getitem__
            for ident, (path, text) in notes.items():
                row = dict(id=ident, locator='file:' + path, path=path,
                           title=Path(path).stem, body_start=0,
                           reason='' if text else 'no_clean_body',
                           links=corpus.encoded(corpus.note_links(text)), tags='[]',
                           sha=corpus.sha(files[path]), kind='note', date='',
                           area='other', derived=0, event='', record_id='', source_key='')
                view._store(row, corpus.physical_lines(files[path]), set(), (None, None))

            chunks = {chunk.doc_id: chunk for chunk in view.chunks()}
            self.assertEqual(set(chunks), {'source', 'near', 'unique', 'word'})
            source = view._doc('source')
            self.assertEqual({row['id'] for row in view._link_targets(source, 'A/Karar')},
                             {'empty', 'near'})
            self.assertEqual({row['id'] for row in view._link_targets(source, 'B/Sonuc')},
                             {'unique'})

            # Isolate the remote presentation and lexical lanes from link ranking.
            by_id = {chunk.id: chunk for chunk in chunks.values()}

            def get_chunk(ident, remote=False, *, session=None):
                chunk = by_id[ident]
                if remote:
                    return replace(chunk, path='', links=(), text=chunk.text.splitlines()[0])
                return chunk

            view.get_chunk = get_chunk
            view.remote_session = object
            view.search = lambda query, limit: [chunks['word']]
            focus = chunks['source'].id
            near = chunks['near'].id
            unique = chunks['unique'].id
            word = chunks['word'].id

            def ranked(anchors):
                statements = []
                db.set_trace_callback(statements.append)
                try:
                    with patch.object(view, '_link_targets',
                                      side_effect=AssertionError('per-link SQL lookup')):
                        result = ranking.rank(None, view, None, None, anchors,
                                              retry_ids=[near])
                finally:
                    db.set_trace_callback(None)
                reads = [' '.join(sql.upper().split()) for sql in statements]
                reads = [sql for sql in reads if ' FROM DOCS' in sql
                         and sql != 'SELECT * FROM DOCS ORDER BY LOCATOR']
                return result, reads

            result, reads = ranked([focus])
            lane = result['report']['lanes'][focus]
            self.assertEqual(lane['links'], [unique])
            self.assertEqual(lane['retry'], [])
            self.assertEqual(result['ids'], [unique, word])
            self.assertNotIn(near, result['scores'])
            self.assertEqual(result['report']['prior_retry_unmatched'], [near])
            self.assertEqual(reads, ['SELECT ID, PATH FROM DOCS'])

            reverse, reads = ranked([near, unique])
            lanes = reverse['report']['lanes']
            self.assertEqual(lanes[near]['links'], [])
            self.assertEqual(lanes[unique]['links'], [focus])
            self.assertEqual(reads, ['SELECT ID, PATH FROM DOCS'])

            # A bare link requires no additional document inventory query.
            bare = replace(chunks['source'], links=('Sonuc',))
            with patch.object(view, 'chunks', return_value=tuple(
                    bare if chunk.id == focus else chunk for chunk in by_id.values())):
                result, reads = ranked([focus])
                self.assertEqual(result['report']['lanes'][focus]['links'], [unique])
                self.assertEqual(reads, [])


if __name__ == '__main__':
    unittest.main()

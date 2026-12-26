import importlib.util
import itertools
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1] / 'extras' / 'ruya' / 'research'


def load(name):
    spec = importlib.util.spec_from_file_location('_wide_success_' + name, ROOT / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class WideSuccessTest(unittest.TestCase):
    def setUp(self):
        self.research = load('research')
        trial = SimpleNamespace(**dict.fromkeys(
            'VAULT STATE HOME db gate claim get put log save VERSION'.split()))
        trial.dumps = json.dumps
        modules = {
            'research': self.research, 'trial': trial,
            'sampler': SimpleNamespace(), 'modelio': SimpleNamespace(),
            'ruya_settings': SimpleNamespace(), 'corpus': SimpleNamespace(Corpus=None),
            'embedding': SimpleNamespace(EmbeddingIndex=None),
            'tools_read': SimpleNamespace(ToolsRead=None),
            'repeat_review': SimpleNamespace(phrase=lambda text: text.casefold()),
        }
        self.enterContext(patch.dict(sys.modules, modules))
        self.engine = load('engine')
        first = 'İlk serada sabah sulamasıyla yaprak yanığı durdu.'
        last = 'İkinci serada sabah sulamasıyla yeni yapraklar sağlıklı kaldı.'
        self.refs = {
            'wide': dict(doc_id='log', start=1, end=3, text=first + '\nAra ölçüm\n' + last),
            'first': dict(doc_id='log', start=1, end=1, text=first, event='a'),
            'last': dict(doc_id='log', start=3, end=3, text=last, event='b'),
            'target': dict(doc_id='plan', start=1, end=1, text='Sulama saatini belirle.'),
        }
        for key, ref in self.refs.items():
            ref.update(id=key, path=ref['doc_id'] + '.md')

    def adjudicate(self, ids, separate_target=True):
        r = self.research
        state = r._ArchiveState(lambda *a, **kw: None, lambda: False, r._resolve_budgets({}))
        for ref in self.refs.values():
            state.register_chunk(ref, source='seed', shown_to=r.RESEARCHERS)
        raw = dict(
            local_id='watering', kind='skill', success_ids=list(ids),
            source_ids=(['target'] if separate_target else []) + list(ids),
            target_id='target' if separate_target else 'wide', counter_ids=[],
            target='Sulama saati', scope='Seralar', reason='İki başarılı uygulama.',
            action='Sabah sula.', important=True, is_draft=False,
            skill=dict(when='Yaprak yanığında', steps=['Sabah sula.'],
                       exception='Tuzlu su hariç.', test='Yeni yaprakları kontrol et.'))
        cand = r._build_candidate_record(raw, author=r.RESEARCHER_A, index=1,
                                         state=state, used_ids=set())
        cand['reviews'].append(dict(reviewer=r.RESEARCHER_B, verdict='approve',
                                    reason='Kontrol edildi.', counter_ids=[], duplicate_of=''))
        r._adjudicate_candidate(cand, state)
        return state, cand

    def test_independent_successes_survive_all_orders(self):
        for ids in itertools.permutations(('wide', 'first', 'last')):
            for separate in (True, False):
                with self.subTest(ids=ids, separate_target=separate):
                    state, cand = self.adjudicate(ids, separate)
                    count, duplicates = state.count_distinct_events(ids)
                    self.assertEqual(count, 2)
                    self.assertEqual([duplicate for _, duplicate in duplicates], ['wide'])
                    self.assertEqual(cand['sufficiency']['distinct_success_count'], 2)
                    self.assertEqual(cand['status'], 'accepted')
                    ready, review = self.engine.eligible({'candidates': [cand]}, self.refs)
                    self.assertEqual([item['status'] for item in review], ['ready'])
                    self.assertEqual(len(ready), 1)

    def test_same_event_or_derived_success_is_blocked_by_engine(self):
        ids = ['wide', 'first', 'last']
        for change in ({'event': 'a'}, {'derived': True}):
            with self.subTest(change=change):
                with patch.dict(self.refs['last'], change):
                    _, cand = self.adjudicate(ids)
                    self.assertEqual(cand['status'], 'accepted')
                    self.assertEqual(self.engine.independent(self.refs, ids), 1)
                    ready, review = self.engine.eligible({'candidates': [cand]}, self.refs)
                    self.assertEqual(ready, [])
                    self.assertEqual(review[0]['status'], 'no_two_independent_successes')

    def test_same_text_and_inclusive_overlap_still_count_once(self):
        ids = ['wide', 'first', 'last']
        for change in ({'text': '  ' + self.refs['first']['text'].replace(' ', '  ')},
                       {'start': 1}):
            with self.subTest(change=change):
                with patch.dict(self.refs['last'], change):
                    state, cand = self.adjudicate(ids)
                    self.assertEqual(state.count_distinct_events(ids)[0], 1)
                    self.assertEqual(cand['status'], 'rejected')
                    self.assertTrue(cand['sufficiency']['is_duplicate_event'])
                    self.assertEqual(self.engine.independent(self.refs, ids), 1)
                    self.assertEqual(self.engine.eligible({'candidates': [cand]}, self.refs), ([], []))


if __name__ == '__main__':
    unittest.main()

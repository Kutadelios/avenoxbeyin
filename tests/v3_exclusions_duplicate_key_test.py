import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch


SOURCE = Path(__file__).resolve().parents[1] / 'template/.claude/scripts/beyin_v3_exclusions.py'


class ExclusionsDuplicateKeyTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('exclusions_duplicate_test', SOURCE)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def read(self, payload):
        path = Mock()
        path.name = '.beyin-exclusions.json'
        path.exists.return_value = True
        with patch.object(self.module, 'exclusions_path', return_value=path), \
             patch.object(self.module, '_regular_bytes', return_value=payload):
            return self.module.read_exclusions('fixture')

    def test_conflicting_keys_cannot_silently_replace_selection(self):
        for payload in (
            b'{"excluded_components":["skills"],"excluded_components":[]}',
            b'{"excluded_components":[],"excluded_components":["skills"]}',
            b'{"excluded_components":["skills"],"excluded_\\u0063omponents":[]}',
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError) as caught:
                    self.read(payload)
                self.assertIn('excluded_components', str(caught.exception))
                self.assertIn('.beyin-exclusions.json', str(caught.exception))

    def test_valid_selections_remain_reversible(self):
        self.assertEqual(self.read(b'{"excluded_components":["skills","skills"]}'), ['skills'])
        self.assertEqual(self.read(b'{"excluded_components":[]}'), [])
        self.assertEqual(self.read(b'["launchers","launchers"]'), ['launchers'])


if __name__ == '__main__':
    unittest.main()

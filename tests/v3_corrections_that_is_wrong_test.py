from pathlib import Path
import sys
import unittest
from unittest.mock import patch


class EnglishCorrectionTest(unittest.TestCase):
    def test_explicit_correction_and_ordinary_requests(self):
        scripts = Path(__file__).resolve().parents[1] / 'template/.claude/scripts'
        with patch.object(sys, 'path', [str(scripts), *sys.path]), patch.dict(sys.modules):
            from beyin_v3_corrections import has_cue

            for prompt in ('That is wrong, use tabs.', 'THAT IS WRONG!',
                           'That is wrong.', "That's wrong.", 'That’s wrong.'):
                with self.subTest(prompt=prompt):
                    self.assertTrue(has_cue(prompt))

            for prompt in ('Find the line that is wrong.',
                           'Show me everything that is wrong with this code.',
                           'That is correct.', 'That is wrongness in the abstract.'):
                with self.subTest(prompt=prompt):
                    self.assertFalse(has_cue(prompt))


if __name__ == '__main__':
    unittest.main()

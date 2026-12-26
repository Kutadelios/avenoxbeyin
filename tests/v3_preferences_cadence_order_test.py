import importlib.util
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


class CadenceOrderTest(unittest.TestCase):
    def test_delayed_client_respects_interval_after_another_client_claims(self):
        source = (Path(__file__).resolve().parents[1] / 'template' / '.claude' /
                  'scripts' / 'beyin_v3_preferences.py')
        spec = importlib.util.spec_from_file_location('isolated_cadence_prefs', source)
        prefs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(prefs)
        settings = prefs.PROFILES['economical']
        prefs.time = SimpleNamespace(time=Mock(side_effect=[1000.0, 1000.25]))

        with TemporaryDirectory() as state:
            def delayed_connect(*args, **kwargs):
                # The second client finishes before the first opens its database.
                prefs.sqlite3 = sqlite3
                self.assertTrue(prefs.claim_check(state, settings, 'Stop'))
                return sqlite3.connect(*args, **kwargs)

            prefs.sqlite3 = SimpleNamespace(connect=delayed_connect,
                                            OperationalError=sqlite3.OperationalError)
            reasons = []
            self.assertFalse(prefs.claim_check(state, settings, 'Stop', skip_reason=reasons))
            self.assertEqual(reasons, [prefs.SKIP_INTERVAL])
            self.assertFalse(prefs.claim_check(state, settings, 'Stop', now=1899.99))
            self.assertTrue(prefs.claim_check(state, settings, 'Stop', now=1900.0))


if __name__ == '__main__':
    unittest.main()

import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch


YOL = Path(__file__).resolve().parents[1] / 'extras/uzun-cikti/kisalt.py'
SPEC = importlib.util.spec_from_file_location('uzun_cikti_renkli_npm', YOL)
kisalt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(kisalt)


class RenkliNpmTest(unittest.TestCase):
    def test_uzun_ciktida_renkli_hata_baglami_ve_tam_kayit_korunur(self):
        hata = 'npm \x1b[31mERR!\x1b[39m code ERESOLVE'
        baglam = '\n'.join(['paketler inceleniyor', hata, 'Found: lib@2', 'peer lib@1']) + '\n'
        dolgu = 'npm info paket indiriliyor\n' * 300
        metin = dolgu + 'önceki aşama\n' + baglam + 'sonraki aşama\n' + dolgu
        self.assertGreater(len(metin), 12_000)
        self.assertIn(baglam, metin[kisalt.BAS:-kisalt.SON])

        with patch.object(kisalt, 'kaydet', return_value='onbellek/cikti-1.txt') as kaydet:
            gorunen = kisalt.kisalt(metin, 'onbellek')

        kaydet.assert_called_once_with('onbellek', metin.encode('utf-8'))
        self.assertIsNotNone(gorunen)
        self.assertLess(len(gorunen), len(metin))
        self.assertIn(baglam, gorunen)
        self.assertEqual(gorunen.count(hata), 1)
        self.assertNotIn('önceki aşama', gorunen)
        self.assertNotIn('sonraki aşama', gorunen)

    def test_renksiz_kisa_hatalar_korunur(self):
        for hata in ('npm ERR! x', 'error: x', 'HATA: yazılamadı', 'İŞLEM BAŞARISIZ'):
            with self.subTest(hata=hata):
                self.assertEqual(kisalt.hatalar(hata), hata + '\n')

    def test_renkli_bilgi_satiri_hata_sayilmaz(self):
        self.assertEqual(kisalt.hatalar('npm \x1b[32minfo\x1b[39m ok'), '')


if __name__ == '__main__':
    unittest.main()

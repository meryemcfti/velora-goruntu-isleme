import unittest
import numpy as np

from unittest.mock import patch, Mock
from src.inci_auto_ai import otomatik_duzelt
from src.ocr_temizleme import norm


class InciAutoAiTestleri(unittest.TestCase):

    def calistir(self, metin, hedefler, skorlar=None):
        sozluk = {norm(h): h for h in hedefler}
        adaylar = [
            (norm(h), 99.0, i)
            for i, h in enumerate(hedefler)
        ]

        model = None

        if skorlar is not None:
            model = Mock()
            model.predict_proba.return_value = np.array([
                [1-s, s] for s in skorlar
            ])

        with patch(
            "src.inci_auto_ai.sozluk",
            return_value=sozluk
        ), patch(
            "src.inci_auto_ai.genis_sozluk",
            return_value=sozluk
        ), patch(
            "src.inci_auto_ai.process.extract",
            return_value=adaylar
        ), patch(
            "src.inci_auto_ai.ozellikler",
            return_value=[0.0] * 11
        ), patch(
            "src.inci_auto_ai.model_yukle",
            return_value=model
        ):
            return otomatik_duzelt(metin)

    def test_yuksek_guven_duzeltme(self):
        r = self.calistir(
            "Alcohol Den at",
            ["Alcohol Denat."],
            [0.99]
        )
        self.assertTrue(r["degisti"])
        self.assertEqual(r["sonuc"], "Alcohol Denat.")

    def test_dusuk_guven_reddi(self):
        r = self.calistir(
            "Alcohol Den at",
            ["Alcohol Denat."],
            [0.94]
        )
        self.assertFalse(r["degisti"])

    def test_yetersiz_skor_farki(self):
        r = self.calistir(
            "Alcohol Den at",
            ["Alcohol Denat.", "Alcohol"],
            [0.99, 0.90]
        )
        self.assertFalse(r["degisti"])

    def test_sayisal_ifade_korunarak_duzeltme(self):
        r = self.calistir(
            "PEG-40 Hydrogenated Castor Oi",
            ["PEG-40 Hydrogenated Castor Oil"],
            [0.99]
        )
        self.assertTrue(r["degisti"])
        self.assertEqual(
            r["sonuc"],
            "PEG-40 Hydrogenated Castor Oil"
        )

    def test_sayi_degistirme_reddi(self):
        r = self.calistir(
            "Polysorbate 20",
            ["Polysorbate 80"],
            [0.99]
        )
        self.assertFalse(r["degisti"])
        self.assertEqual(r["sonuc"], "Polysorbate 20")

    def test_sayi_silme_reddi(self):
        r = self.calistir(
            "Synthetic4 Fluorphlogopite",
            ["Synthetic Fluorphlogopite"],
            [0.99]
        )
        self.assertFalse(r["degisti"])

    def test_sayi_ekleme_reddi(self):
        r = self.calistir(
            "Polysorbate",
            ["Polysorbate 20"],
            [0.99]
        )
        self.assertFalse(r["degisti"])

    def test_ci_kodu_korunur(self):
        r = self.calistir(
            "CI 77499",
            ["CI 77491"],
            [0.99]
        )
        self.assertFalse(r["degisti"])
        self.assertEqual(r["sonuc"], "CI 77499")

    def test_bilinen_icerik_korunur(self):
        r = self.calistir(
            "Glycerin",
            ["Glycerin", "Glycine"],
            [0.99, 0.98]
        )
        self.assertFalse(r["degisti"])
        self.assertEqual(r["sonuc"], "Glycerin")

    def test_model_yoksa_duzeltme_yok(self):
        r = self.calistir(
            "Alcohol Den at",
            ["Alcohol Denat."],
            None
        )
        self.assertFalse(r["degisti"])
        self.assertEqual(r["sonuc"], "Alcohol Den at")


if __name__ == "__main__":
    unittest.main()

import unittest

from unittest.mock import patch

from src.ocr_temizleme import (
    norm,
    temizle,
    icerik_parcalari,
)

from src.hibrit_ocr import yerel_ai_uygula


class OcrTemizlemeTestleri(unittest.TestCase):

    def setUp(self):
        sozluk = {
            "aqua": "Aqua",
            "glycerin": "Glycerin",
            "alcohol denat": "Alcohol Denat.",
            "ci 77491": "CI 77491",
        }

        genis = {
            **sozluk,
            "sodium hyaluronate": "Sodium Hyaluronate",
        }

        for hedef, veri in [
            ("src.ocr_temizleme.sozluk", sozluk),
            ("src.ocr_temizleme.genis_sozluk", genis),
        ]:
            p = patch(hedef, return_value=veri)
            p.start()
            self.addCleanup(p.stop)

    def test_normalizasyon(self):
        self.assertEqual(
            norm("  ALCOHOL DENAT. "),
            "alcohol denat"
        )
        self.assertEqual(
            norm("İÇERİKLER"),
            "icerikler"
        )

    def test_ingilizce_baslik(self):
        r = temizle("Product Name Ingredients: Aqua, Glycerin")

        self.assertTrue(r["baslik_bulundu"])
        self.assertEqual(r["icerikler"], ["Aqua", "Glycerin"])
        self.assertEqual(r["taninan"], 2)

    def test_turkce_baslik(self):
        r = temizle("Ürün İçindekiler: Aqua, Glycerin")

        self.assertTrue(r["baslik_bulundu"])
        self.assertEqual(r["taninan"], 2)

    def test_hatali_baslik(self):
        r = temizle("Product keindekiler: Aqua, Glycerin")

        self.assertTrue(r["baslik_bulundu"])
        self.assertEqual(r["taninan"], 2)

    def test_tekrarlanan_baslik(self):
        r = temizle("Ingredients / İçindekiler: Aqua, Glycerin")

        self.assertEqual(r["icerikler"], ["Aqua", "Glycerin"])

    def test_ingilizce_bitis(self):
        r = temizle(
            "Ingredients: Aqua, Glycerin. Directions for use: Apply"
        )

        self.assertTrue(r["bitis_bulundu"])
        self.assertEqual(r["icerikler"], ["Aqua", "Glycerin"])

    def test_turkce_bitis(self):
        r = temizle(
            "İçindekiler: Aqua, Glycerin. Nasıl kullanılır: Uygulayın"
        )

        self.assertTrue(r["bitis_bulundu"])
        self.assertEqual(r["icerikler"], ["Aqua", "Glycerin"])

    def test_parantez_koruma(self):
        r = icerik_parcalari("Aqua, Extract (A, B), Glycerin")

        self.assertEqual(
            [p.strip() for p in r],
            ["Aqua", "Extract (A, B)", "Glycerin"]
        )

    def test_ci_normalizasyonu(self):
        r = temizle("Ingredients: Aqua, C1-77491")

        self.assertEqual(r["icerikler"], ["Aqua", "CI 77491"])
        self.assertEqual(r["taninan"], 2)

    def test_genis_sozluk_onerisi(self):
        r = temizle("Ingredients: Aqua, Sodium Hyaluronate")

        self.assertEqual(r["taninan"], 1)
        self.assertEqual(r["taninmayan"], 1)
        self.assertEqual(len(r["duzeltme_onerileri"]), 1)
        self.assertTrue(
            r["duzeltme_onerileri"][0]["dogrulama_gerekli"]
        )
        self.assertTrue(r["onay_gerekli"])

    def test_ham_metin_koruma(self):
        ham = "Product Ingredients: Aqua, Glycerin. Warnings: Test"
        r = temizle(ham)

        self.assertEqual(r["ham_metin"], ham)
        self.assertEqual(r["metin"], "Aqua, Glycerin")


class HibritOcrTestleri(unittest.TestCase):

    def test_secilen_adayin_ham_metni_korunur(self):
        ham = "Ingredients: Aqua, Glycerin. Warnings: Test"

        sonuc = {
            "basarili": True,
            "metin": "Aqua, Glycerin",
            "adaylar": [{
                "ham_metin": ham,
                "icerikler": ["Aqua", "Glycerin"],
            }],
        }

        def degistirme(ad):
            return {
                "orijinal": ad,
                "sonuc": ad,
                "degisti": False,
            }

        with patch(
            "src.hibrit_ocr.model_yukle",
            return_value=None
        ), patch(
            "src.hibrit_ocr.otomatik_duzelt",
            side_effect=degistirme
        ), patch(
            "src.hibrit_ocr.temizle"
        ) as tekrar_temizle:

            r = yerel_ai_uygula(sonuc)

            tekrar_temizle.assert_not_called()

        self.assertEqual(r["orijinal_ocr_metni"], ham)
        self.assertEqual(r["icerikler"], ["Aqua", "Glycerin"])
        self.assertFalse(r["yerel_ai_kullanildi"])
        self.assertEqual(r["otomatik_duzeltme_sayisi"], 0)
        self.assertTrue(r["onay_gerekli"])


if __name__ == "__main__":
    unittest.main()

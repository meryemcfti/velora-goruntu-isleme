import unittest

from src.gorsel_bakim import (
    gorsel_oneri_olustur,
    BULGU_ONERILERI
)
from src.bakim_asistani import bakim_onerisi_olustur


class GorselBakimTest(unittest.TestCase):

    def test_analiz_yok(self):
        self.assertEqual(gorsel_oneri_olustur(None), [])

    def test_bos_analiz(self):
        self.assertEqual(gorsel_oneri_olustur({}), [])

    def test_eski_analiz(self):
        self.assertEqual(gorsel_oneri_olustur({
            "sol_yanak": {"parlaklik": 150}
        }), [])

    def test_yetersiz_veri(self):
        self.assertEqual(gorsel_oneri_olustur({
            "burun": {
                "gozenek": {
                    "durum": "yetersiz_veri",
                    "seviye": None
                }
            }
        }), [])

    def test_hafif_bulgu(self):
        self.assertEqual(gorsel_oneri_olustur({
            "alin": {
                "kizariklik": {
                    "durum": "tamamlandi",
                    "seviye": "Hafif"
                }
            }
        }), [])

    def test_tekrarlanan_bulgular(self):
        sonuc = gorsel_oneri_olustur({
            "sol_yanak": {
                "sivilce": {
                    "durum": "tamamlandi",
                    "seviye": "Orta"
                }
            },
            "sag_yanak": {
                "sivilce": {
                    "durum": "tamamlandi",
                    "seviye": "Belirgin"
                }
            }
        })

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["seviye"], "Belirgin")
        self.assertEqual(len(sonuc[0]["bolgeler"]), 2)

    def test_goz_alti(self):
        sonuc = gorsel_oneri_olustur({
            "sol_goz_alti": {
                "durum": "tamamlandi",
                "morluk_gorunumu": {"seviye": "Orta"},
                "golgelenme_gorunumu": {"seviye": "Belirgin"}
            }
        })

        self.assertEqual(len(sonuc), 2)
        self.assertEqual(
            sonuc[0]["bulgu"], "golgelenme_gorunumu"
        )

    def test_yetersiz_goz_alti(self):
        self.assertEqual(gorsel_oneri_olustur({
            "sol_goz_alti": {
                "durum": "yetersiz_veri",
                "morluk_gorunumu": None
            }
        }), [])

    def test_sekiz_bulgu(self):
        normal = {
            k: {
                "durum": "tamamlandi",
                "seviye": "Orta"
            }
            for k in BULGU_ONERILERI
            if k not in (
                "morluk_gorunumu",
                "golgelenme_gorunumu"
            )
        }

        sonuc = gorsel_oneri_olustur({
            "sol_yanak": normal,
            "sol_goz_alti": {
                "durum": "tamamlandi",
                "morluk_gorunumu": {"seviye": "Orta"},
                "golgelenme_gorunumu": {"seviye": "Orta"}
            }
        })

        self.assertEqual(len(sonuc), 8)

    def test_profil_korunuyor(self):
        sonuc = bakim_onerisi_olustur(
            cilt_tipi="Kuru",
            hassasiyet="Yuksek",
            gorunum={
                "burun": {
                    "gozenek": {
                        "durum": "tamamlandi",
                        "seviye": "Orta"
                    }
                }
            },
            analiz_id=1
        )

        self.assertEqual(sonuc["cilt_tipi"], "Kuru")
        self.assertIn("Yoğun nemlendirici", sonuc["sabah"])
        self.assertTrue(sonuc["gorsel_analiz_mevcut"])
        self.assertEqual(len(sonuc["gorsel_oneriler"]), 1)

    def test_analizsiz_bakim(self):
        sonuc = bakim_onerisi_olustur()

        self.assertTrue(sonuc["basarili"])
        self.assertFalse(sonuc["gorsel_analiz_mevcut"])
        self.assertEqual(sonuc["gorsel_oneriler"], [])


if __name__ == "__main__":
    unittest.main()

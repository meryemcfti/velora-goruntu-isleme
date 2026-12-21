import unittest

from src.cilt_gelisimi import (
    olcumleri_cikar,
    karsilastir
)


def ornek(deger, durum="tamamlandi",
          yontem="lab_goreceli_v1"):
    return {
        "alin": {
            "kizariklik": {
                "durum": durum,
                "seviye": "Hafif",
                "kizariklik_aday_orani": deger,
                "yontem": yontem
            }
        }
    }


class CiltGelisimiTestleri(unittest.TestCase):

    def test_01_azalis(self):
        r = karsilastir(ornek(20), ornek(12))
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["fark"], -8)
        self.assertEqual(r[0]["degisim"], "azalis")

    def test_02_artis(self):
        r = karsilastir(ornek(10), ornek(15))
        self.assertEqual(r[0]["fark"], 5)
        self.assertEqual(r[0]["degisim"], "artis")

    def test_03_degismedi(self):
        r = karsilastir(ornek(10), ornek(10))
        self.assertEqual(r[0]["degisim"], "degismedi")

    def test_04_eksik_bolge(self):
        self.assertEqual(
            karsilastir(ornek(10), {}), []
        )

    def test_05_yetersiz_veri(self):
        self.assertEqual(
            karsilastir(
                ornek(10),
                ornek(0, "yetersiz_veri")
            ), []
        )

    def test_06_farkli_yontem(self):
        self.assertEqual(
            karsilastir(
                ornek(10),
                ornek(20, yontem="v2")
            ), []
        )

    def test_07_gecersiz_degerler(self):
        for deger in [
            None, True, "10", -5,
            float("nan"), float("inf")
        ]:
            with self.subTest(deger=deger):
                self.assertEqual(
                    olcumleri_cikar(ornek(deger)), {}
                )

    def test_08_sifir_gecerli(self):
        r = karsilastir(ornek(10), ornek(0))
        self.assertEqual(r[0]["sonra"], 0)
        self.assertEqual(r[0]["fark"], -10)

    def test_09_goz_alti(self):
        veri = {
            "sol_goz_alti": {
                "durum": "tamamlandi",
                "yontem": "lab_goz_alti_v1",
                "morluk_gorunumu": {
                    "seviye": "Orta",
                    "renk_puani": 12
                },
                "golgelenme_gorunumu": {
                    "seviye": "Hafif",
                    "golge_puani": 10
                }
            }
        }

        r = olcumleri_cikar(veri)
        self.assertEqual(len(r), 2)

        self.assertEqual(
            r[("sol_goz_alti", "morluk_gorunumu")]
            ["deger"], 12
        )

        self.assertEqual(
            r[("sol_goz_alti", "golgelenme_gorunumu")]
            ["deger"], 10
        )

    def test_10_bos_kayit(self):
        self.assertEqual(olcumleri_cikar(None), {})
        self.assertEqual(karsilastir(None, None), [])


if __name__ == "__main__":
    unittest.main()

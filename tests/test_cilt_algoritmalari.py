import unittest

from src.cilt_analizi import (
    aday_koordinatlarini_duzelt,
    sivilce_leke_ayir,
)


def aday(x=0, y=0, w=10, h=10, alan=100):
    return {
        "x": x,
        "y": y,
        "genislik": w,
        "yukseklik": h,
        "alan": alan,
    }


def leke_sonucu(adaylar, oran=4.0):
    return {
        "durum": "tamamlandi",
        "adaylar": adaylar,
        "leke_aday_sayisi": len(adaylar),
        "leke_aday_orani": oran,
    }


class KoordinatTestleri(unittest.TestCase):

    def test_yarim_olcek(self):
        sonuc = {"adaylar": [aday(10, 20, 5, 8, 20)]}
        r = aday_koordinatlarini_duzelt(sonuc, 0.5, 0.5)

        self.assertEqual(
            r["adaylar"][0],
            aday(20, 40, 10, 16, 80.0)
        )

    def test_farkli_eksen_olcekleri(self):
        sonuc = {"adaylar": [aday(10, 20, 5, 8, 20)]}
        r = aday_koordinatlarini_duzelt(sonuc, 0.5, 0.25)

        self.assertEqual(
            r["adaylar"][0],
            aday(20, 80, 10, 32, 160.0)
        )

    def test_birim_olcek(self):
        sonuc = {"adaylar": [aday()]}
        r = aday_koordinatlarini_duzelt(sonuc, 1, 1)

        self.assertEqual(r["adaylar"][0], aday())

    def test_bos_aday_listesi(self):
        sonuc = {"adaylar": []}

        self.assertEqual(
            aday_koordinatlarini_duzelt(sonuc, 0.5, 0.5),
            {"adaylar": []}
        )


class SivilceLekeAyrimTestleri(unittest.TestCase):

    def test_tam_ortusme(self):
        r = sivilce_leke_ayir(
            {"adaylar": [aday()]},
            leke_sonucu([aday()])
        )

        self.assertEqual(r["leke_aday_sayisi"], 0)
        self.assertEqual(r["cakisan_aday_sayisi"], 1)
        self.assertEqual(r["leke_aday_orani"], 0)
        self.assertEqual(r["seviye"], "Düşük")

    def test_ortusme_yok(self):
        r = sivilce_leke_ayir(
            {"adaylar": [aday(100, 100)]},
            leke_sonucu([aday()])
        )

        self.assertEqual(r["leke_aday_sayisi"], 1)
        self.assertEqual(r["cakisan_aday_sayisi"], 0)
        self.assertEqual(r["leke_aday_orani"], 4.0)

    def test_yuzde_seksen_ortusme(self):
        r = sivilce_leke_ayir(
            {"adaylar": [aday(2, 0)]},
            leke_sonucu([aday()])
        )

        self.assertEqual(r["cakisan_aday_sayisi"], 1)
        self.assertEqual(
            r["sivilce_ile_cakisan_adaylar"][0]["kesisim_orani"],
            0.8
        )

    def test_esik_alti_ortusme(self):
        r = sivilce_leke_ayir(
            {"adaylar": [aday(3, 0)]},
            leke_sonucu([aday()])
        )

        self.assertEqual(r["leke_aday_sayisi"], 1)
        self.assertEqual(r["cakisan_aday_sayisi"], 0)

    def test_oran_yeniden_hesaplama(self):
        r = sivilce_leke_ayir(
            {"adaylar": [aday()]},
            leke_sonucu([aday(), aday(50, 50)], 6.0)
        )

        self.assertEqual(r["leke_aday_sayisi"], 1)
        self.assertEqual(r["cakisan_aday_sayisi"], 1)
        self.assertEqual(r["leke_aday_orani"], 3.0)
        self.assertEqual(r["seviye"], "Orta")

    def test_tamamlanmamis_olcum(self):
        sonuc = {"durum": "yetersiz_veri"}

        self.assertEqual(
            sivilce_leke_ayir({"adaylar": []}, sonuc),
            {"durum": "yetersiz_veri"}
        )


if __name__ == "__main__":
    unittest.main()

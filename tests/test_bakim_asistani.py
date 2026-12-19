import unittest
from fastapi.testclient import TestClient
from src.api import app
from src.bakim_asistani import bakim_onerisi_olustur


class BakimAsistaniTest(unittest.TestCase):

    def test_kuru(self):
        self.assertIn("Yoğun nemlendirici",
                      bakim_onerisi_olustur("Kuru")["sabah"])

    def test_yagli(self):
        self.assertIn("Hafif yapılı nemlendirici",
                      bakim_onerisi_olustur("Yağlı")["sabah"])

    def test_karma(self):
        self.assertIn("Bölgesel ihtiyaca uygun nemlendirici",
                      bakim_onerisi_olustur("Karma")["sabah"])

    def test_normal(self):
        self.assertTrue(bakim_onerisi_olustur("Normal")["basarili"])

    def test_yuksek_hassasiyet(self):
        sonuc = bakim_onerisi_olustur("Kuru", "Yüksek")
        self.assertTrue(any("Parfümsüz" in x for x in sonuc["oneriler"]))

    def test_orta_hassasiyet(self):
        sonuc = bakim_onerisi_olustur("Normal", "Orta")
        self.assertTrue(any("tek tek" in x for x in sonuc["oneriler"]))

    def test_dusuk_hassasiyet(self):
        sonuc = bakim_onerisi_olustur("Normal", "Düşük")
        self.assertTrue(sonuc["profil_tamamlandi"])

    def test_eksik_profil(self):
        self.assertFalse(bakim_onerisi_olustur()["profil_tamamlandi"])

    def test_hedefler(self):
        sonuc = bakim_onerisi_olustur(
            hedefler=["Nemlendirme", "Leke görünümü"])
        self.assertEqual(len(sonuc["hedef_onerileri"]), 2)

    def test_filtreler(self):
        sonuc = bakim_onerisi_olustur(
            filtreler=["parfum", "alcohol denat."])
        self.assertEqual(len(sonuc["filtre_uyarilari"]), 2)

    def test_tekrarlar(self):
        sonuc = bakim_onerisi_olustur(
            hedefler=["Nemlendirme", "Nemlendirme"],
            filtreler=["parfum", "parfum"])
        self.assertEqual(len(sonuc["hedef_onerileri"]), 1)
        self.assertEqual(len(sonuc["filtre_uyarilari"]), 1)

    def test_gecersiz_hedef(self):
        self.assertEqual(bakim_onerisi_olustur(
            hedefler=["Bilinmeyen"])["hedef_onerileri"], [])

    def test_rutinler(self):
        sonuc = bakim_onerisi_olustur()
        self.assertEqual(len(sonuc["sabah"]), 3)
        self.assertEqual(len(sonuc["aksam"]), 2)

    def test_uyari(self):
        self.assertIn("Tıbbi teşhis",
                      bakim_onerisi_olustur()["uyari"])

    def test_yetkisiz_api(self):
        with TestClient(app) as client:
            self.assertEqual(
                client.get("/bakim/oneriler").status_code, 401)


if __name__ == "__main__":
    unittest.main()

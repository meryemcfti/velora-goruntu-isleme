import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici


class ProfilTestleri(unittest.TestCase):

    def test_profil_ve_filtre_yonetimi(self):
        client = TestClient(app)

        email1 = f"test-{uuid4().hex}@example.com"
        email2 = f"test-{uuid4().hex}@example.com"
        sifre = "VeloraTest123!"

        def kullanici_olustur(email):
            r = client.post("/auth/kayit", json={
                "ad": "Test Kullanici",
                "email": email,
                "sifre": sifre
            })

            self.assertEqual(r.status_code, 201, r.text)

            r = client.post("/auth/giris", json={
                "email": email,
                "sifre": sifre
            })

            self.assertEqual(r.status_code, 200, r.text)

            return {
                "Authorization": "Bearer " + r.json()["access_token"]
            }

        try:
            h1 = kullanici_olustur(email1)
            h2 = kullanici_olustur(email2)

            r = client.get("/profil/cilt")
            self.assertEqual(r.status_code, 401)
            print("OK - Yetkisiz profil erisimi engellendi")

            r = client.get("/profil/cilt", headers=h1)
            self.assertEqual(r.status_code, 200)
            self.assertIsNone(r.json()["cilt_tipi"])
            print("OK - Bos profil getirildi")

            r = client.put("/profil/cilt", headers=h1, json={
                "cilt_tipi": "karma",
                "hassasiyet": "yuksek",
                "cilt_hedefleri": ["nemlendirme", "akne"],
                "notlar": "Test profili"
            })

            self.assertEqual(r.status_code, 200, r.text)
            print("OK - Cilt profili kaydedildi")

            r = client.get("/profil/cilt", headers=h1)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["cilt_tipi"], "karma")
            print("OK - Kayitli profil getirildi")

            r = client.get("/profil/cilt", headers=h2)
            self.assertEqual(r.status_code, 200)
            self.assertIsNone(r.json()["cilt_tipi"])
            print("OK - Profil izolasyonu saglandi")

            r = client.put("/profil/cilt", headers=h1, json={
                "cilt_tipi": "kuru",
                "hassasiyet": "orta"
            })

            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["cilt_tipi"], "kuru")
            print("OK - Profil guncellendi")

            r = client.post("/profil/filtreler", headers=h1, json={
                "icerik_adi": "Parfum",
                "aciklama": "Kacinmak istedigim icerik"
            })

            self.assertEqual(r.status_code, 201, r.text)
            filtre_id = r.json()["id"]
            print("OK - Kisisel filtre eklendi")

            r = client.post("/profil/filtreler", headers=h1, json={
                "icerik_adi": "PARFUM"
            })

            self.assertEqual(r.status_code, 409, r.text)
            print("OK - Tekrarli filtre engellendi")

            r = client.get("/profil/filtreler", headers=h1)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(len(r.json()), 1)
            print("OK - Kisisel filtreler listelendi")

            r = client.get("/profil/filtreler", headers=h2)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json(), [])
            print("OK - Filtre izolasyonu saglandi")

            r = client.delete(
                f"/profil/filtreler/{filtre_id}",
                headers=h2
            )

            self.assertEqual(r.status_code, 404)
            print("OK - Baskasinin filtresini silme engellendi")

            r = client.delete(
                f"/profil/filtreler/{filtre_id}",
                headers=h1
            )

            self.assertEqual(r.status_code, 200)
            print("OK - Kisisel filtre silindi")

            r = client.get("/profil/filtreler", headers=h1)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json(), [])
            print("OK - Silme islemi dogrulandi")

        finally:
            with SessionLocal() as db:
                db.execute(
                    delete(Kullanici).where(
                        Kullanici.email.in_([email1, email2])
                    )
                )
                db.commit()

            client.close()


if __name__ == "__main__":
    unittest.main()

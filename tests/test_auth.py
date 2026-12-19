import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici


class AuthTestleri(unittest.TestCase):

    def test_kullanici_yonetimi(self):
        email = f"velora-{uuid4().hex}@example.com"
        sifre = "VeloraTest123!"

        veri = {
            "ad": "Velora Test",
            "email": email,
            "sifre": sifre
        }

        try:
            with TestClient(app) as client:

                r = client.post("/auth/kayit", json=veri)
                self.assertEqual(r.status_code, 201, r.text)
                self.assertEqual(r.json()["paket"], "free")
                self.assertNotIn("sifre_hash", r.json())
                print("OK - Kullanici kaydi")

                r = client.post("/auth/kayit", json=veri)
                self.assertEqual(r.status_code, 409, r.text)
                print("OK - Tekrarli kayit engellendi")

                r = client.post("/auth/giris", json={
                    "email": email,
                    "sifre": sifre
                })
                self.assertEqual(r.status_code, 200, r.text)
                token = r.json()["access_token"]
                headers = {"Authorization": f"Bearer {token}"}
                print("OK - Giris ve JWT")

                r = client.get("/auth/ben", headers=headers)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["email"], email)
                print("OK - Profil bilgileri")

                r = client.get("/auth/ben")
                self.assertEqual(r.status_code, 401, r.text)
                print("OK - Yetkisiz erisim engellendi")

                r = client.get("/auth/ben", headers={
                    "Authorization": "Bearer gecersiz-token"
                })
                self.assertEqual(r.status_code, 401, r.text)
                print("OK - Gecersiz token engellendi")

                r = client.post("/auth/giris", json={
                    "email": email,
                    "sifre": "YanlisSifre"
                })
                self.assertEqual(r.status_code, 401, r.text)
                print("OK - Yanlis sifre engellendi")

                with SessionLocal() as db:
                    kullanici = db.scalar(
                        select(Kullanici).where(
                            Kullanici.email == email
                        )
                    )
                    self.assertIsNotNone(kullanici)
                    self.assertNotEqual(
                        kullanici.sifre_hash, sifre
                    )
                    kullanici.aktif = False
                    db.commit()

                r = client.get("/auth/ben", headers=headers)
                self.assertEqual(r.status_code, 401, r.text)
                print("OK - Pasif hesap engellendi")

        finally:
            with SessionLocal() as db:
                db.execute(
                    delete(Kullanici).where(
                        Kullanici.email == email
                    )
                )
                db.commit()


if __name__ == "__main__":
    unittest.main()

import unittest
from uuid import uuid4
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import delete

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici


class AnalizKayitTestleri(unittest.TestCase):

    def test_analiz_gecmisi(self):
        emailler = [
            f"velora-{uuid4().hex}@example.com"
            for _ in range(2)
        ]

        try:
            with TestClient(app) as client:
                headers = []

                for email in emailler:
                    veri = {
                        "ad": "Velora Test",
                        "email": email,
                        "sifre": "VeloraTest123!"
                    }

                    r = client.post("/auth/kayit", json=veri)
                    self.assertEqual(r.status_code, 201, r.text)

                    r = client.post("/auth/giris", json={
                        "email": email,
                        "sifre": veri["sifre"]
                    })
                    self.assertEqual(r.status_code, 200, r.text)

                    headers.append({
                        "Authorization": "Bearer " + r.json()["access_token"]
                    })

                h1, h2 = headers

                veri = {
                    "metin": "Aqua, Glycerin, Niacinamide",
                    "onaylandi": False
                }

                r = client.post("/icerik-analizi", json=veri, headers=h1)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertIsNone(r.json()["kayit_id"])
                print("OK - Onaylanmamis analiz kaydedilmedi")

                veri["onaylandi"] = True

                r = client.post("/icerik-analizi", json=veri, headers=h1)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertIsNotNone(r.json()["kayit_id"], r.text)
                print("OK - Kozmetik analizi kaydedildi")

                r = client.get("/gecmis/kozmetik", headers=h1)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(len(r.json()), 1)

                r = client.get("/gecmis/kozmetik", headers=h2)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json(), [])
                print("OK - Kozmetik gecmisi kullaniciya ozel")

                with patch("src.api.fotograf_yukle"), patch(
                    "src.api.cilt_analiz",
                    return_value={
                        "basarili": True,
                        "kalite": {"test": True},
                        "yontem": "bolgesel_cilt_analizi_v3",
                        "bolge_sayisi": 7,
                        "eksik_bolgeler": [],
                        "gorunum": {
                            ad: {
                                "durum": "tamamlandi"
                            }
                            for ad in [
                                "alin", "burun", "cene",
                                "sol_yanak", "sag_yanak",
                                "sol_goz_alti", "sag_goz_alti"
                            ]
                        }
                    }
                ):
                    r = client.post(
                        "/cilt-analizi",
                        files={"dosya": ("test.jpg", b"test", "image/jpeg")},
                        headers=h1
                    )

                self.assertEqual(r.status_code, 200, r.text)
                self.assertIsNotNone(r.json()["kayit_id"])
                kayit_id = r.json()["kayit_id"]
                beklenen_gorunum = r.json()["gorunum"]

                self.assertEqual(r.json()["bolge_sayisi"], 7)
                self.assertEqual(r.json()["eksik_bolgeler"], [])
                self.assertEqual(len(beklenen_gorunum), 7)

                print("OK - Yedi bolgeli cilt analizi kaydedildi")

                r = client.get("/gecmis/cilt", headers=h1)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(len(r.json()), 1)

                kayit = r.json()[0]

                self.assertEqual(kayit["id"], kayit_id)
                self.assertEqual(kayit["model_surumu"], "V4")
                self.assertEqual(kayit["gorunum"], beklenen_gorunum)

                print("OK - V4 kaydi ve bolgesel JSON dogrulandi")

                with patch("src.api.fotograf_yukle"), patch(
                    "src.api.cilt_analiz",
                    return_value={
                        "basarili": False,
                        "mesaj": "Test kalite reddi"
                    }
                ):
                    r = client.post(
                        "/cilt-analizi",
                        files={"dosya": ("test.jpg", b"test", "image/jpeg")},
                        headers=h1
                    )

                self.assertEqual(r.status_code, 200)
                self.assertIsNone(r.json()["kayit_id"])

                r = client.get("/gecmis/cilt", headers=h1)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(len(r.json()), 1)

                print("OK - Basarisiz cilt analizi kaydedilmedi")

                r = client.get("/gecmis/cilt", headers=h2)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json(), [])
                print("OK - Cilt gecmisi kullaniciya ozel")

                for yol in ["/gecmis/cilt", "/gecmis/kozmetik"]:
                    self.assertEqual(client.get(yol).status_code, 401)

                r = client.post("/icerik-analizi", json=veri)
                self.assertEqual(r.status_code, 401)

                for yol in ["/ocr", "/cilt-analizi"]:
                    r = client.post(
                        yol,
                        files={"dosya": ("test.jpg", b"test", "image/jpeg")}
                    )
                    self.assertEqual(r.status_code, 401)

                print("OK - Yetkisiz analiz ve gecmis erisimi engellendi")

        finally:
            with SessionLocal() as db:
                db.execute(delete(Kullanici).where(
                    Kullanici.email.in_(emailler)
                ))
                db.commit()


if __name__ == "__main__":
    unittest.main()

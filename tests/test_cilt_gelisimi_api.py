import unittest
from uuid import uuid4
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select, delete

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici, CiltAnalizi


class CiltGelisimiApiTestleri(unittest.TestCase):

    def test_api(self):
        emailler = [
            f"gelisim-{uuid4().hex}@example.com"
            for _ in range(2)
        ]

        try:
            with TestClient(app) as client:
                headers = []

                for email in emailler:
                    veri = {
                        "ad": "Gelisim Test",
                        "email": email,
                        "sifre": "VeloraTest123!"
                    }

                    r = client.post(
                        "/auth/kayit", json=veri
                    )
                    self.assertEqual(
                        r.status_code, 201, r.text
                    )

                    r = client.post(
                        "/auth/giris",
                        json={
                            "email": email,
                            "sifre": veri["sifre"]
                        }
                    )
                    self.assertEqual(r.status_code, 200)

                    headers.append({
                        "Authorization":
                            "Bearer " + r.json()["access_token"]
                    })

                h1, h2 = headers

                with SessionLocal() as db:
                    kullanici = db.scalar(
                        select(Kullanici).where(
                            Kullanici.email == emailler[0]
                        )
                    )

                    ids = []

                    for i, (deger, surum) in enumerate([
                        (25, "V4"),
                        (15, "V4"),
                        (5, "V3")
                    ]):
                        kayit = CiltAnalizi(
                            kullanici_id=kullanici.id,
                            basarili=True,
                            kalite_sonucu={"uygun": True},
                            model_surumu=surum,
                            analiz_tarihi=(
                                datetime.now(timezone.utc)
                                - timedelta(days=3-i)
                            ),
                            gorunum_sonucu={
                                "alin": {
                                    "kizariklik": {
                                        "durum": "tamamlandi",
                                        "seviye": "Orta",
                                        "kizariklik_aday_orani": deger,
                                        "yontem": "lab_goreceli_v1"
                                    }
                                }
                            }
                        )

                        db.add(kayit)
                        db.flush()
                        ids.append(kayit.id)

                    db.commit()

                yol = "/cilt-gelisimi/karsilastir"
                grafik = "/cilt-gelisimi/grafik"

                params = {
                    "ilk_id": ids[0],
                    "son_id": ids[1]
                }

                r = client.get(
                    yol, params=params, headers=h1
                )
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["olcum_sayisi"], 1)
                self.assertEqual(
                    r.json()["olcumler"][0]["fark"], -10
                )
                print("OK 1 - Karsilastirma")

                r = client.get(
                    yol,
                    params={
                        "ilk_id": ids[1],
                        "son_id": ids[0]
                    },
                    headers=h1
                )
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["ilk_id"], ids[0])
                print("OK 2 - Kronolojik siralama")

                r = client.get(
                    yol, params=params, headers=h2
                )
                self.assertEqual(r.status_code, 404)
                print("OK 3 - Kullanici izolasyonu")

                r = client.get(yol, params=params)
                self.assertEqual(r.status_code, 401)
                print("OK 4 - Yetkisiz erisim")

                r = client.get(
                    yol,
                    params={
                        "ilk_id": ids[0],
                        "son_id": ids[0]
                    },
                    headers=h1
                )
                self.assertEqual(r.status_code, 400)
                print("OK 5 - Ayni kayit reddedildi")

                r = client.get(
                    yol,
                    params={
                        "ilk_id": ids[0],
                        "son_id": ids[2]
                    },
                    headers=h1
                )
                self.assertEqual(r.status_code, 409)
                print("OK 6 - Model uyumsuzlugu")

                gp = {
                    "bolge": "alin",
                    "olcum": "kizariklik"
                }

                r = client.get(
                    grafik, params=gp, headers=h1
                )
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(
                    [n["deger"] for n in r.json()["noktalar"]],
                    [5]
                )
                self.assertEqual(r.json()["model_surumu"], "V3")
                print("OK 7 - Grafik model uyumlulugu")

                r = client.get(
                    grafik, params=gp, headers=h2
                )
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["noktalar"], [])
                print("OK 8 - Grafik kullanici izolasyonu")

                r = client.get(
                    grafik,
                    params={
                        "bolge": "gecersiz",
                        "olcum": "kizariklik"
                    },
                    headers=h1
                )
                self.assertEqual(r.status_code, 400)
                print("OK 9 - Gecersiz parametre")

                r = client.get(grafik, params=gp)
                self.assertEqual(r.status_code, 401)
                print("OK 10 - Grafik yetkisiz erisim")

                with SessionLocal() as db:
                    kayit = db.get(CiltAnalizi, ids[2])
                    db.delete(kayit)
                    db.commit()

                r = client.get(
                    grafik, params=gp, headers=h1
                )
                self.assertEqual(r.status_code, 200)
                self.assertEqual(
                    [n["deger"] for n in r.json()["noktalar"]],
                    [25, 15]
                )
                print("OK 11 - Grafik kronolojik siralama")

        finally:
            with SessionLocal() as db:
                db.execute(
                    delete(Kullanici).where(
                        Kullanici.email.in_(emailler)
                    )
                )
                db.commit()


if __name__ == "__main__":
    unittest.main()

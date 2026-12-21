import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici, BakimTamamlanmaKaydi


class BakimTakvimiTestleri(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.emailler = []
        self.addCleanup(self.temizle)

        self.h1 = self.kullanici_olustur()
        self.h2 = self.kullanici_olustur()

        self.bugun = datetime.now(
            ZoneInfo("Europe/Istanbul")
        ).date()

        r = self.client.post(
            "/rutinler",
            json={
                "rutin_adi": "Test Sabah Rutini",
                "rutin_tipi": "sabah",
                "adimlar": [
                    {"adim_adi": "Temizleyici"}
                ]
            },
            headers=self.h1
        )

        self.assertEqual(r.status_code, 201, r.text)
        self.rid = r.json()["id"]
        self.yol = f"/rutinler/{self.rid}/tamamlanma"

        self.parametreler = {
            "baslangic": self.bugun.isoformat(),
            "bitis": self.bugun.isoformat()
        }

    def kullanici_olustur(self):
        email = f"takvim-{uuid4().hex}@example.com"
        self.emailler.append(email)

        veri = {
            "email": email,
            "sifre": uuid4().hex
        }

        r = self.client.post(
            "/auth/kayit",
            json={"ad": "Takvim Test", **veri}
        )
        self.assertEqual(r.status_code, 201, r.text)

        r = self.client.post("/auth/giris", json=veri)
        self.assertEqual(r.status_code, 200, r.text)

        return {
            "Authorization": "Bearer " + r.json()["access_token"]
        }

    def temizle(self):
        with SessionLocal() as db:
            db.execute(
                delete(Kullanici).where(
                    Kullanici.email.in_(self.emailler)
                )
            )
            db.commit()

        self.client.close()

    def kaydet(self, tamamlandi=True, tarih=None, headers=None):
        return self.client.put(
            self.yol,
            json={
                "bakim_tarihi": (
                    tarih or self.bugun
                ).isoformat(),
                "tamamlandi": tamamlandi
            },
            headers=self.h1 if headers is None else headers
        )

    def test_01_tamamlanma(self):
        r = self.kaydet()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["tamamlandi"])

    def test_02_kalici_kayit(self):
        r = self.kaydet()
        self.assertEqual(r.status_code, 200, r.text)

        with SessionLocal() as db:
            kayit = db.scalar(
                select(BakimTamamlanmaKaydi).where(
                    BakimTamamlanmaKaydi.rutin_id == self.rid
                )
            )
            self.assertIsNotNone(kayit)
            self.assertTrue(kayit.tamamlandi)
            self.assertIsNotNone(kayit.tamamlanma_zamani)

    def test_03_takvim_listeleme(self):
        r = self.kaydet()
        self.assertEqual(r.status_code, 200, r.text)

        r = self.client.get(
            "/rutinler/takvim/kayitlar",
            params=self.parametreler,
            headers=self.h1
        )

        self.assertEqual(r.status_code, 200, r.text)
        kayitlar = r.json()["kayitlar"]
        self.assertEqual(len(kayitlar), 1)
        self.assertTrue(kayitlar[0]["tamamlandi"])

    def test_04_isareti_geri_alma(self):
        self.assertEqual(self.kaydet().status_code, 200)
        r = self.kaydet(False)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertFalse(r.json()["tamamlandi"])

        with SessionLocal() as db:
            kayit = db.scalar(
                select(BakimTamamlanmaKaydi).where(
                    BakimTamamlanmaKaydi.rutin_id == self.rid
                )
            )
            self.assertFalse(kayit.tamamlandi)
            self.assertIsNone(kayit.tamamlanma_zamani)

    def test_05_tekrarli_kayit(self):
        for _ in range(3):
            self.assertEqual(self.kaydet().status_code, 200)

        with SessionLocal() as db:
            kayitlar = db.scalars(
                select(BakimTamamlanmaKaydi).where(
                    BakimTamamlanmaKaydi.rutin_id == self.rid
                )
            ).all()
            self.assertEqual(len(kayitlar), 1)

    def test_06_kullanici_izolasyonu(self):
        self.assertEqual(self.kaydet().status_code, 200)

        r = self.kaydet(headers=self.h2)
        self.assertEqual(r.status_code, 404)

        r = self.client.get(
            "/rutinler/takvim/kayitlar",
            params=self.parametreler,
            headers=self.h2
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["kayitlar"], [])

    def test_07_gelecek_tarih(self):
        r = self.kaydet(
            tarih=self.bugun + timedelta(days=1)
        )
        self.assertEqual(r.status_code, 400)

    def test_08_yetkisiz_erisim(self):
        r = self.kaydet(headers={})
        self.assertEqual(r.status_code, 401)

        r = self.client.get(
            "/rutinler/takvim/kayitlar",
            params=self.parametreler
        )
        self.assertEqual(r.status_code, 401)

    def test_09_gecersiz_tarih_araligi(self):
        r = self.client.get(
            "/rutinler/takvim/kayitlar",
            params={
                "baslangic": self.bugun.isoformat(),
                "bitis": (
                    self.bugun - timedelta(days=1)
                ).isoformat()
            },
            headers=self.h1
        )
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main()

import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici, RutinAdimi, Hatirlatma


class RutinTestleri(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.emailler = []
        self.addCleanup(self.temizle)
        self.h1 = self.kullanici_olustur()
        self.h2 = self.kullanici_olustur()

    def kullanici_olustur(self):
        email = f"rutin-{uuid4().hex}@example.com"
        self.emailler.append(email)

        veri = {
            "email": email,
            "sifre": uuid4().hex
        }

        r = self.client.post(
            "/auth/kayit",
            json={"ad": "Rutin Test", **veri}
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

    def test_rutin_yonetimi(self):
        c = self.client

        veri = {
            "rutin_adi": "Sabah Bakimim",
            "rutin_tipi": "sabah",
            "adimlar": [
                {"adim_adi": "Temizleyici"},
                {"adim_adi": "Nemlendirici"}
            ]
        }

        r = c.post("/rutinler", json=veri, headers=self.h1)
        self.assertEqual(r.status_code, 201, r.text)
        rid = r.json()["id"]
        yol = f"/rutinler/{rid}"

        self.assertEqual(
            [a["sira"] for a in r.json()["adimlar"]],
            [1, 2]
        )
        print("OK - Rutin olusturma ve adim sirasi")

        r = c.get("/rutinler", headers=self.h1)
        self.assertEqual(len(r.json()["rutinler"]), 1)

        r = c.get(yol, headers=self.h1)
        self.assertEqual(r.status_code, 200)
        print("OK - Rutin listeleme ve detay")

        veri["rutin_adi"] = "Yeni rutin"
        veri["adimlar"] = [{"adim_adi": "Gunes koruyucu"}]

        r = c.put(yol, json=veri, headers=self.h1)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["rutin_adi"], "Yeni rutin")
        self.assertEqual(len(r.json()["adimlar"]), 1)
        print("OK - Rutin ve adim guncelleme")

        r = c.get("/rutinler", headers=self.h2)
        self.assertEqual(r.json()["rutinler"], [])

        self.assertEqual(c.get(yol, headers=self.h2).status_code, 404)
        self.assertEqual(
            c.put(yol, json=veri, headers=self.h2).status_code, 404
        )
        self.assertEqual(
            c.delete(yol, headers=self.h2).status_code, 404
        )
        print("OK - Rutin kullanici izolasyonu")

        r = c.post(
            "/rutinler",
            json={**veri, "rutin_tipi": "gecersiz"},
            headers=self.h1
        )
        self.assertEqual(r.status_code, 422)
        print("OK - Gecersiz rutin tipi engellendi")

        h_yol = yol + "/hatirlatmalar"

        hatirlatma = {
            "baslik": "Sabah bakim zamani",
            "saat": 8,
            "dakika": 30
        }

        r = c.post(h_yol, json=hatirlatma, headers=self.h1)
        self.assertEqual(r.status_code, 201, r.text)
        hid = r.json()["id"]
        detay = f"{h_yol}/{hid}"

        r = c.get(h_yol, headers=self.h1)
        self.assertEqual(len(r.json()["hatirlatmalar"]), 1)
        print("OK - Hatirlatma olusturma ve listeleme")

        hatirlatma["saat"] = 9
        hatirlatma["aktif"] = False

        r = c.put(detay, json=hatirlatma, headers=self.h1)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["saat"], 9)
        self.assertFalse(r.json()["aktif"])
        print("OK - Hatirlatma guncelleme ve pasiflestirme")

        r = c.post(
            h_yol,
            json={**hatirlatma, "saat": 25},
            headers=self.h1
        )
        self.assertEqual(r.status_code, 422)

        r = c.post(
            h_yol,
            json={**hatirlatma, "dakika": 60},
            headers=self.h1
        )
        self.assertEqual(r.status_code, 422)
        print("OK - Gecersiz saat ve dakika engellendi")

        self.assertEqual(
            c.get(h_yol, headers=self.h2).status_code, 404
        )
        self.assertEqual(
            c.post(h_yol, json=hatirlatma, headers=self.h2).status_code,
            404
        )
        self.assertEqual(
            c.put(detay, json=hatirlatma, headers=self.h2).status_code,
            404
        )
        self.assertEqual(
            c.delete(detay, headers=self.h2).status_code, 404
        )
        print("OK - Hatirlatma kullanici izolasyonu")

        self.assertEqual(
            c.delete(detay, headers=self.h1).status_code, 200
        )
        self.assertEqual(
            c.get(h_yol, headers=self.h1).json()["hatirlatmalar"], []
        )
        print("OK - Hatirlatma silme")

        r = c.post(h_yol, json=hatirlatma, headers=self.h1)
        self.assertEqual(r.status_code, 201, r.text)

        self.assertEqual(
            c.delete(yol, headers=self.h1).status_code, 200
        )

        with SessionLocal() as db:
            self.assertIsNone(db.scalar(
                select(RutinAdimi.id).where(RutinAdimi.rutin_id == rid)
            ))
            self.assertIsNone(db.scalar(
                select(Hatirlatma.id).where(Hatirlatma.rutin_id == rid)
            ))

        print("OK - Rutin silme ve bagli kayitlarin temizlenmesi")

    def test_otomatik_rutin(self):
        for tip, sayi in [("sabah", 3), ("aksam", 2)]:
            r = self.client.post(
                "/rutinler/oneriden/olustur",
                params={"rutin_tipi": tip},
                headers=self.h1
            )
            self.assertEqual(r.status_code, 201, r.text)
            self.assertEqual(r.json()["rutin_tipi"], tip)
            self.assertEqual(len(r.json()["adimlar"]), sayi)

        print("OK - Otomatik sabah ve aksam rutini")

    def test_yetkisiz_erisim(self):
        self.assertEqual(
            self.client.get("/rutinler").status_code, 401
        )
        print("OK - Yetkisiz erisim engellendi")


if __name__ == "__main__":
    unittest.main()

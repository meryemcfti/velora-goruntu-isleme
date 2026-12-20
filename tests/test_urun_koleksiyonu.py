import unittest
from uuid import uuid4
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select, delete

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici, Urun, Uyelik


class UrunKoleksiyonuTest(unittest.TestCase):

    def test_koleksiyon_senaryolari(self):
        client = TestClient(app)
        ek = uuid4().hex
        kullanici_idleri = []
        urun_idleri = []

        def kullanici_olustur(sira):
            email = f"urun_test_{ek}_{sira}@example.com"
            sifre = "VeloraTest123!"

            r = client.post("/auth/kayit", json={
                "ad": "Test Kullanici",
                "email": email,
                "sifre": sifre
            })
            self.assertEqual(r.status_code, 201, r.text)

            with SessionLocal() as db:
                k = db.scalar(select(Kullanici).where(
                    Kullanici.email == email
                ))
                kullanici_idleri.append(k.id)

            r = client.post("/auth/giris", json={
                "email": email,
                "sifre": sifre
            })
            self.assertEqual(r.status_code, 200, r.text)

            return {
                "Authorization": "Bearer " + r.json()["access_token"]
            }

        def urun_ekle(headers, sira):
            r = client.post("/urunler", headers=headers, json={
                "urun_adi": f"Test Urun {ek} {sira}",
                "marka": "Velora Test",
                "kategori": "Cilt Bakimi",
                "icerikler": "Aqua, Glycerin"
            })

            if r.status_code == 201:
                urun_idleri.append(r.json()["urun_id"])

            return r

        try:
            h1 = kullanici_olustur(1)
            h2 = kullanici_olustur(2)

            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["toplam"], 0)
            self.assertEqual(r.json()["kalan"], 5)
            print("1. Bos koleksiyon: OK")

            r = urun_ekle(h1, 1)
            self.assertEqual(r.status_code, 201, r.text)
            kayit_id = r.json()["id"]
            print("2. Urun ekleme: OK")

            r = client.patch(
                f"/urunler/{kayit_id}",
                headers=h1,
                json={"favori": True, "notlar": "Test notu"}
            )
            self.assertEqual(r.status_code, 200, r.text)
            self.assertTrue(r.json()["favori"])
            self.assertEqual(r.json()["notlar"], "Test notu")
            print("3. Favori ve not guncelleme: OK")

            r = client.get("/urunler", headers=h2)
            self.assertEqual(r.json()["toplam"], 0)

            r = client.patch(
                f"/urunler/{kayit_id}",
                headers=h2,
                json={"favori": False}
            )
            self.assertEqual(r.status_code, 404)

            r = client.delete(
                f"/urunler/{kayit_id}", headers=h2
            )
            self.assertEqual(r.status_code, 404)
            print("4. Kullanici izolasyonu: OK")

            for i in range(2, 6):
                r = urun_ekle(h1, i)
                self.assertEqual(r.status_code, 201, r.text)

            r = urun_ekle(h1, 6)
            self.assertEqual(r.status_code, 403, r.text)

            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.json()["toplam"], 5)
            self.assertEqual(r.json()["kalan"], 0)
            print("5. Free bes urun limiti: OK")

            with SessionLocal() as db:
                uyelik = db.scalar(select(Uyelik).where(
                    Uyelik.kullanici_id == kullanici_idleri[0]
                ))

                if uyelik is None:
                    uyelik = Uyelik(
                        kullanici_id=kullanici_idleri[0]
                    )
                    db.add(uyelik)

                uyelik.paket = "premium"
                uyelik.durum = "aktif"
                uyelik.bitis_tarihi = (
                    datetime.now(timezone.utc) + timedelta(days=30)
                )
                db.commit()

            r = urun_ekle(h1, 6)
            self.assertEqual(r.status_code, 201, r.text)

            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.json()["paket"], "premium")
            self.assertEqual(r.json()["toplam"], 6)
            self.assertIsNone(r.json()["limit"])
            print("6. Premium limit muafiyeti: OK")

            with SessionLocal() as db:
                uyelik = db.scalar(select(Uyelik).where(
                    Uyelik.kullanici_id == kullanici_idleri[0]
                ))
                uyelik.bitis_tarihi = (
                    datetime.now(timezone.utc) - timedelta(days=1)
                )
                db.commit()

            r = urun_ekle(h1, 7)
            self.assertEqual(r.status_code, 403, r.text)
            print("7. Suresi dolmus Premium kontrolu: OK")

            r = client.delete(
                f"/urunler/{kayit_id}", headers=h1
            )
            self.assertEqual(r.status_code, 200, r.text)

            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.json()["toplam"], 5)
            print("8. Koleksiyondan urun silme: OK")

            r = client.post("/urunler", headers=h1, json={
                "urun_adi": "Gecersiz Barkod",
                "barkod": "123"
            })
            self.assertEqual(r.status_code, 400)
            print("9. Gecersiz barkod kontrolu: OK")

            r = client.get("/urunler")
            self.assertEqual(r.status_code, 401)
            print("10. Yetkisiz erisim engeli: OK")

        finally:
            with SessionLocal() as db:
                if kullanici_idleri:
                    db.execute(delete(Kullanici).where(
                        Kullanici.id.in_(kullanici_idleri)
                    ))

                if urun_idleri:
                    db.execute(delete(Urun).where(
                        Urun.id.in_(urun_idleri)
                    ))

                db.commit()

            print("Gecici test verileri temizlendi.")


if __name__ == "__main__":
    unittest.main()

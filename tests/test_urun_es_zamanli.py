import unittest
from uuid import uuid4
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import select, delete

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici, Urun


class EsZamanliUrunTest(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.ek = uuid4().hex
        self.urun_idleri = []
        self.kullanici_id = None

        self.addCleanup(self.temizle)

        email = f"es_zamanli_{self.ek}@example.com"
        sifre = "VeloraTest123!"

        r = self.client.post("/auth/kayit", json={
            "ad": "Es Zamanli Test",
            "email": email,
            "sifre": sifre
        })
        self.assertEqual(r.status_code, 201, r.text)

        with SessionLocal() as db:
            k = db.scalar(select(Kullanici).where(
                Kullanici.email == email
            ))
            self.kullanici_id = k.id

        r = self.client.post("/auth/giris", json={
            "email": email,
            "sifre": sifre
        })
        self.assertEqual(r.status_code, 200, r.text)

        self.headers = {
            "Authorization": "Bearer " + r.json()["access_token"]
        }

        r = self.client.post("/listeler", headers=self.headers, json={
            "liste_adi": "Es Zamanli Test"
        })
        self.assertEqual(r.status_code, 201, r.text)

        self.yol = f"/listeler/{r.json()['id']}"

    def temizle(self):
        with SessionLocal() as db:
            if self.kullanici_id is not None:
                db.execute(delete(Kullanici).where(
                    Kullanici.id == self.kullanici_id
                ))

            if self.urun_idleri:
                db.execute(delete(Urun).where(
                    Urun.id.in_(self.urun_idleri)
                ))

            db.commit()

        self.client.close()
        print("Gecici test kayitlari temizlendi.")

    def urun_olustur(self):
        r = self.client.post(
            "/urunler",
            headers=self.headers,
            json={
                "urun_adi": f"Test {self.ek} {uuid4().hex}",
                "icerikler": "Aqua, Glycerin"
            }
        )

        self.assertEqual(r.status_code, 201, r.text)

        veri = r.json()
        self.urun_idleri.append(veri["urun_id"])

        return veri["id"], veri["urun_id"]

    def paralel(self, *istekler):
        bariyer = Barrier(len(istekler))

        def calistir(istek):
            metod, yol, veri = istek

            with TestClient(app) as client:
                bariyer.wait(timeout=10)

                kwargs = {"headers": self.headers}

                if veri is not None:
                    kwargs["json"] = veri

                return client.request(metod, yol, **kwargs)

        with ThreadPoolExecutor(
            max_workers=len(istekler)
        ) as havuz:
            futures = [
                havuz.submit(calistir, i)
                for i in istekler
            ]

            return [f.result(timeout=30) for f in futures]

    def liste_idleri(self):
        r = self.client.get(self.yol, headers=self.headers)
        self.assertEqual(r.status_code, 200, r.text)

        return [
            u["urun_id"]
            for u in r.json()["urunler"]
        ]

    def koleksiyon_idleri(self):
        r = self.client.get("/urunler", headers=self.headers)
        self.assertEqual(r.status_code, 200, r.text)

        return {
            u["urun_id"]
            for u in r.json()["urunler"]
        }

    def butunlugu_dogrula(self):
        liste = self.liste_idleri()
        koleksiyon = self.koleksiyon_idleri()

        self.assertEqual(len(liste), len(set(liste)))
        self.assertTrue(set(liste).issubset(koleksiyon))

    def test_01_ekleme_ve_silme(self):
        kayit, urun = self.urun_olustur()

        ekle, sil = self.paralel(
            ("POST", self.yol + "/urunler", {
                "urun_id": urun
            }),
            ("DELETE", f"/urunler/{kayit}", None)
        )

        self.assertIn(ekle.status_code, (201, 404), ekle.text)
        self.assertEqual(sil.status_code, 200, sil.text)

        self.assertNotIn(urun, self.liste_idleri())
        self.assertNotIn(urun, self.koleksiyon_idleri())

        self.butunlugu_dogrula()
        print("E1. Es zamanli ekleme ve silme: OK")

    def test_02_toplu_ekleme_ve_silme(self):
        kayit1, u1 = self.urun_olustur()
        _, u2 = self.urun_olustur()

        ekle, sil = self.paralel(
            ("POST", self.yol + "/urunler/toplu", {
                "urun_idleri": [u1, u2]
            }),
            ("DELETE", f"/urunler/{kayit1}", None)
        )

        self.assertIn(ekle.status_code, (201, 404), ekle.text)
        self.assertEqual(sil.status_code, 200, sil.text)

        beklenen = {u2} if ekle.status_code == 201 else set()

        self.assertEqual(set(self.liste_idleri()), beklenen)
        self.assertNotIn(u1, self.koleksiyon_idleri())
        self.assertIn(u2, self.koleksiyon_idleri())

        self.butunlugu_dogrula()
        print("E2. Toplu ekleme ve es zamanli silme: OK")

    def test_03_mukerrer_ekleme(self):
        _, urun = self.urun_olustur()

        istek = ("POST", self.yol + "/urunler", {
            "urun_id": urun
        })

        a, b = self.paralel(istek, istek)

        self.assertEqual(
            sorted([a.status_code, b.status_code]),
            [201, 409]
        )

        self.assertEqual(self.liste_idleri(), [urun])

        self.butunlugu_dogrula()
        print("E3. Es zamanli mukerrer ekleme engeli: OK")

    def test_04_cakisan_toplu_ekleme(self):
        _, u1 = self.urun_olustur()
        _, u2 = self.urun_olustur()
        _, u3 = self.urun_olustur()

        a, b = self.paralel(
            ("POST", self.yol + "/urunler/toplu", {
                "urun_idleri": [u1, u2]
            }),
            ("POST", self.yol + "/urunler/toplu", {
                "urun_idleri": [u2, u3]
            })
        )

        self.assertEqual(
            sorted([a.status_code, b.status_code]),
            [201, 409]
        )

        beklenen = {u1, u2} if a.status_code == 201 else {u2, u3}

        self.assertEqual(set(self.liste_idleri()), beklenen)

        self.butunlugu_dogrula()
        print("E4. Cakisan toplu isteklerde atomik islem: OK")


if __name__ == "__main__":
    unittest.main()

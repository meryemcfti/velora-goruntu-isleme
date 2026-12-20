import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select, delete

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici, Urun


class UrunListeleriTest(unittest.TestCase):

    def test_liste_paylasim_senaryolari(self):
        client = TestClient(app)
        ek = uuid4().hex
        kullanici_idleri = []
        urun_idleri = []

        def kullanici_olustur(sira):
            email = f"liste_test_{ek}_{sira}@example.com"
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

        def urun_olustur(headers, sira):
            r = client.post("/urunler", headers=headers, json={
                "urun_adi": f"Test Serum {ek} {sira}",
                "marka": "Velora Test",
                "icerikler": "Aqua, Glycerin",
                "favori": True,
                "notlar": "GIZLI_KISISEL_NOT"
            })
            self.assertEqual(r.status_code, 201, r.text)
            urun_idleri.append(r.json()["urun_id"])
            return r.json()["urun_id"]

        try:
            h1 = kullanici_olustur(1)
            h2 = kullanici_olustur(2)

            u1 = urun_olustur(h1, 1)
            u2 = urun_olustur(h2, 2)

            r = client.post("/listeler", headers=h1, json={
                "liste_adi": "Favori Bakim Urunlerim",
                "aciklama": "Test listesi"
            })
            self.assertEqual(r.status_code, 201, r.text)
            liste_id = r.json()["id"]
            self.assertFalse(r.json()["paylasim_aktif"])
            self.assertIsNone(r.json()["qr_verisi"])
            yol = f"/listeler/{liste_id}"
            print("1. Ozel liste olusturma: OK")

            r = client.get("/listeler", headers=h1)
            self.assertEqual(len(r.json()["listeler"]), 1)

            r = client.get("/listeler", headers=h2)
            self.assertEqual(len(r.json()["listeler"]), 0)
            print("2. Kullaniciya ozel listeleme: OK")

            r = client.put(yol, headers=h1, json={
                "liste_adi": "Yeni Favorilerim",
                "aciklama": "Guncel liste"
            })
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["liste_adi"], "Yeni Favorilerim")
            print("3. Liste duzenleme: OK")

            r = client.post(yol + "/urunler", headers=h1, json={
                "urun_id": u1
            })
            self.assertEqual(r.status_code, 201, r.text)
            self.assertEqual(r.json()["urun_sayisi"], 1)
            print("4. Koleksiyondan listeye urun ekleme: OK")

            r = client.post(yol + "/urunler", headers=h1, json={
                "urun_id": u1
            })
            self.assertEqual(r.status_code, 409)
            print("5. Mukerrer urun engeli: OK")

            r = client.post(yol + "/urunler", headers=h1, json={
                "urun_id": u2
            })
            self.assertEqual(r.status_code, 404)
            print("6. Baskasinin urununu ekleme engeli: OK")

            for method, adres, veri in [
                ("GET", yol, None),
                ("PUT", yol, {"liste_adi": "Yetkisiz"}),
                ("DELETE", yol, None),
                ("POST", yol + "/paylas", None),
                ("DELETE", yol + "/paylas", None),
                ("POST", yol + "/urunler", {"urun_id": u2}),
                ("DELETE", yol + f"/urunler/{u1}", None)
            ]:
                kwargs = {"headers": h2}
                if veri is not None:
                    kwargs["json"] = veri

                r = client.request(method, adres, **kwargs)
                self.assertEqual(r.status_code, 404, r.text)

            print("7. Yetkisiz liste yonetimi engeli: OK")

            r = client.post(yol + "/paylas", headers=h1)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertTrue(r.json()["paylasim_aktif"])

            qr = r.json()["qr_verisi"]
            self.assertTrue(qr.startswith("velora://liste/"))
            anahtar = qr.rsplit("/", 1)[-1]
            paylasim_yolu = f"/listeler/paylasilan/{anahtar}"
            print("8. QR paylasim anahtari olusturma: OK")

            r = client.get(paylasim_yolu, headers=h2)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["urun_sayisi"], 1)
            self.assertEqual(r.json()["urunler"][0]["urun_id"], u1)
            print("9. Baska kullanicinin listeyi goruntulemesi: OK")

            self.assertNotIn("GIZLI_KISISEL_NOT", r.text)
            self.assertNotIn("kullanici_id", r.json())
            self.assertNotIn("qr_verisi", r.json())
            self.assertNotIn("paylasim_anahtari", r.json())

            for urun in r.json()["urunler"]:
                self.assertNotIn("notlar", urun)
                self.assertNotIn("favori", urun)

            print("10. Kisisel verilerin korunmasi: OK")

            r = client.get(paylasim_yolu)
            self.assertEqual(r.status_code, 401)
            print("11. Oturumsuz paylasim erisimi engeli: OK")


            aktarim_yolu = paylasim_yolu + f"/urunler/{u1}/kaydet"

            r = client.post(aktarim_yolu, headers=h2)
            self.assertEqual(r.status_code, 201, r.text)
            self.assertEqual(r.json()["urun_id"], u1)
            self.assertIsNone(r.json()["notlar"])
            self.assertFalse(r.json()["favori"])
            print("A1. Paylasilan urunu koleksiyona aktarma: OK")

            r = client.get("/urunler", headers=h2)
            self.assertEqual(r.json()["toplam"], 2)
            print("A2. Aktarilan urunun koleksiyonda bulunmasi: OK")

            r = client.post(aktarim_yolu, headers=h2)
            self.assertEqual(r.status_code, 409)
            print("A3. Mukerrer aktarim engeli: OK")

            r = client.post(
                paylasim_yolu + f"/urunler/{u2}/kaydet",
                headers=h2
            )
            self.assertEqual(r.status_code, 404)
            print("A4. Liste disindaki urunu aktarma engeli: OK")

            r = client.post(aktarim_yolu)
            self.assertEqual(r.status_code, 401)
            print("A5. Yetkisiz aktarim engeli: OK")

            for i in range(3, 6):
                urun_olustur(h2, i)

            u3 = urun_olustur(h1, 6)

            r = client.post(yol + "/urunler", headers=h1, json={
                "urun_id": u3
            })
            self.assertEqual(r.status_code, 201, r.text)

            r = client.post(
                paylasim_yolu + f"/urunler/{u3}/kaydet",
                headers=h2
            )
            self.assertEqual(r.status_code, 403)
            print("A6. Aktarimda Free urun limiti: OK")

            r = client.delete(
                yol + f"/urunler/{u3}", headers=h1
            )
            self.assertEqual(r.status_code, 200)

            r = client.get("/urunler", headers=h1)
            for urun in r.json()["urunler"]:
                if urun["urun_id"] == u3:
                    r = client.delete(
                        f"/urunler/{urun['id']}", headers=h1
                    )
                    self.assertEqual(r.status_code, 200)
                    break

            r = client.delete(yol + "/paylas", headers=h1)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertIsNone(r.json()["qr_verisi"])

            r = client.get(paylasim_yolu, headers=h2)
            self.assertEqual(r.status_code, 404)
            print("12. Paylasim iptali ve eski QR engeli: OK")

            r = client.post(aktarim_yolu, headers=h2)
            self.assertEqual(r.status_code, 404)
            print("A7. Iptal edilen QR ile aktarim engeli: OK")


            r = client.post(yol + "/paylas", headers=h1)
            self.assertEqual(r.status_code, 200, r.text)
            yeni_qr = r.json()["qr_verisi"]
            self.assertNotEqual(qr, yeni_qr)

            yeni_anahtar = yeni_qr.rsplit("/", 1)[-1]
            yeni_yol = f"/listeler/paylasilan/{yeni_anahtar}"

            r = client.get(yeni_yol, headers=h2)
            self.assertEqual(r.status_code, 200)

            r = client.get(paylasim_yolu, headers=h2)
            self.assertEqual(r.status_code, 404)
            print("13. Yeni QR anahtari ve eski kodun gecersizligi: OK")

            r = client.delete(
                yol + f"/urunler/{u1}", headers=h1
            )
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["urun_sayisi"], 0)

            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.json()["toplam"], 1)
            print("14. Listeden silme ve koleksiyonu koruma: OK")

            r = client.delete(yol, headers=h1)
            self.assertEqual(r.status_code, 200, r.text)

            r = client.get(yeni_yol, headers=h2)
            self.assertEqual(r.status_code, 404)

            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.json()["toplam"], 1)
            print("15. Liste silme ve QR gecersizlestirme: OK")

            # Koleksiyon ve liste senkronizasyonu

            yollar = []

            for i in range(2):
                r = client.post("/listeler", headers=h1, json={
                    "liste_adi": f"Senkronizasyon Test {i}"
                })
                self.assertEqual(r.status_code, 201, r.text)

                adres = f"/listeler/{r.json()['id']}"
                yollar.append(adres)

                r = client.post(
                    adres + "/urunler",
                    headers=h1,
                    json={"urun_id": u1}
                )
                self.assertEqual(r.status_code, 201, r.text)

            # Ikinci kullanicinin ayni urunu kendi listesine eklemesi
            r = client.post("/listeler", headers=h2, json={
                "liste_adi": "Diger Kullanici Listesi"
            })
            self.assertEqual(r.status_code, 201, r.text)
            diger_yol = f"/listeler/{r.json()['id']}"

            r = client.post(
                diger_yol + "/urunler",
                headers=h2,
                json={"urun_id": u1}
            )
            self.assertEqual(r.status_code, 201, r.text)

            # Birinci kullanicinin listesini paylas
            r = client.post(yollar[0] + "/paylas", headers=h1)
            self.assertEqual(r.status_code, 200, r.text)

            kod = r.json()["qr_verisi"].rsplit("/", 1)[-1]
            ortak_yol = f"/listeler/paylasilan/{kod}"

            # Koleksiyon kaydini bul ve sil
            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.status_code, 200, r.text)

            kayit = next(
                u for u in r.json()["urunler"]
                if u["urun_id"] == u1
            )

            r = client.delete(
                f"/urunler/{kayit['id']}",
                headers=h1
            )
            self.assertEqual(r.status_code, 200, r.text)

            for adres in yollar:
                r = client.get(adres, headers=h1)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["urun_sayisi"], 0)

            r = client.get("/urunler", headers=h1)
            self.assertEqual(r.json()["toplam"], 0)

            print("S1. Tum listelerden otomatik silme: OK")

            # Diger kullanicinin kayitlari korunmali
            r = client.get(diger_yol, headers=h2)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["urun_sayisi"], 1)
            self.assertEqual(r.json()["urunler"][0]["urun_id"], u1)

            r = client.get("/urunler", headers=h2)
            self.assertTrue(any(
                u["urun_id"] == u1
                for u in r.json()["urunler"]
            ))

            print("S2. Diger kullanicinin kayitlarini koruma: OK")

            # Paylasilan listede silinen urun bulunmamali
            r = client.get(ortak_yol, headers=h2)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["urun_sayisi"], 0)

            r = client.post(
                ortak_yol + f"/urunler/{u1}/kaydet",
                headers=h2
            )
            self.assertEqual(r.status_code, 404, r.text)

            print("S3. QR listesinin otomatik guncellenmesi: OK")

            # Ayni urunu ikinci kullanicidan geri aktar
            r = client.post(diger_yol + "/paylas", headers=h2)
            self.assertEqual(r.status_code, 200, r.text)

            kod = r.json()["qr_verisi"].rsplit("/", 1)[-1]

            r = client.post(
                f"/listeler/paylasilan/{kod}/urunler/{u1}/kaydet",
                headers=h1
            )
            self.assertEqual(r.status_code, 201, r.text)
            self.assertEqual(r.json()["urun_id"], u1)

            for adres in yollar:
                r = client.get(adres, headers=h1)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["urun_sayisi"], 0)

            print("S4. Yeniden eklemede eski listelerin korunmasi: OK")

            # Toplu urun ekleme testleri

            t1 = urun_olustur(h1, 10)
            t2 = urun_olustur(h1, 11)
            t3 = urun_olustur(h1, 12)

            r = client.post("/listeler", headers=h1, json={
                "liste_adi": "Toplu Ekleme Testi"
            })
            self.assertEqual(r.status_code, 201, r.text)

            toplu_liste = f"/listeler/{r.json()['id']}"
            toplu_yol = toplu_liste + "/urunler/toplu"

            def listeyi_dogrula(beklenen):
                r = client.get(toplu_liste, headers=h1)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(
                    {u["urun_id"] for u in r.json()["urunler"]},
                    set(beklenen)
                )
                self.assertEqual(
                    r.json()["urun_sayisi"], len(beklenen)
                )

            r = client.post(toplu_yol, headers=h1, json={
                "urun_idleri": [t1, t2]
            })
            self.assertEqual(r.status_code, 201, r.text)
            listeyi_dogrula([t1, t2])

            print("T1. Toplu urun ekleme: OK")

            r = client.post(toplu_yol, headers=h1, json={
                "urun_idleri": [t3, u2]
            })
            self.assertEqual(r.status_code, 404, r.text)
            listeyi_dogrula([t1, t2])

            print("T2. Baskasinin urunu ve atomik islem: OK")

            r = client.post(toplu_yol, headers=h1, json={
                "urun_idleri": [t1, t3]
            })
            self.assertEqual(r.status_code, 409, r.text)
            listeyi_dogrula([t1, t2])

            print("T3. Mukerrer urun ve atomik islem: OK")

            r = client.post(toplu_yol, headers=h1, json={
                "urun_idleri": [t3, t3]
            })
            self.assertEqual(r.status_code, 400, r.text)
            listeyi_dogrula([t1, t2])

            print("T4. Tekrarlanan kimlik engeli: OK")

            for veri, kod in [
                ([], 422),
                ([0], 400),
                ([-1], 400),
                (list(range(1, 102)), 422)
            ]:
                r = client.post(toplu_yol, headers=h1, json={
                    "urun_idleri": veri
                })
                self.assertEqual(r.status_code, kod, r.text)
                listeyi_dogrula([t1, t2])

            print("T5. Gecersiz istek kontrolleri: OK")

            r = client.post(toplu_yol, headers=h2, json={
                "urun_idleri": [u2]
            })
            self.assertEqual(r.status_code, 404, r.text)
            listeyi_dogrula([t1, t2])

            print("T6. Kullanici izolasyonu: OK")

            r = client.post(toplu_yol, json={
                "urun_idleri": [t3]
            })
            self.assertEqual(r.status_code, 401, r.text)
            listeyi_dogrula([t1, t2])

            print("T7. Yetkisiz erisim engeli: OK")

            r = client.post(toplu_yol, headers=h1, json={
                "urun_idleri": [t3]
            })
            self.assertEqual(r.status_code, 201, r.text)
            listeyi_dogrula([t1, t2, t3])

            print("T8. Mevcut listeye yeni urun ekleme: OK")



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

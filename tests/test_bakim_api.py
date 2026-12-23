import unittest

from uuid import uuid4
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select, delete

from src.api import app
from src.database import SessionLocal
from src.models import Kullanici, CiltAnalizi


class BakimApiTest(unittest.TestCase):

    def test_gorsel_bakim_entegrasyonu(self):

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
                        "Authorization":
                            "Bearer " + r.json()["access_token"]
                    })

                h1, h2 = headers

                def onerileri_al(header):
                    r = client.get(
                        "/bakim/oneriler",
                        headers=header
                    )
                    self.assertEqual(r.status_code, 200, r.text)
                    return r.json()

                sonuc = onerileri_al(h1)

                self.assertFalse(sonuc["gorsel_analiz_mevcut"])
                self.assertEqual(sonuc["gorsel_oneriler"], [])

                print("OK - Analizsiz kullanici")

                with SessionLocal() as db:

                    k1 = db.scalar(
                        select(Kullanici).where(
                            Kullanici.email == emailler[0]
                        )
                    )

                    k2 = db.scalar(
                        select(Kullanici).where(
                            Kullanici.email == emailler[1]
                        )
                    )

                    simdi = datetime.now(timezone.utc)

                    def analiz_ekle(
                        kullanici_id,
                        bulgu,
                        tarih,
                        surum="V3",
                        basarili=True
                    ):
                        kayit = CiltAnalizi(
                            kullanici_id=kullanici_id,
                            basarili=basarili,
                            kalite_sonucu={"test": True},
                            gorunum_sonucu={
                                "sol_yanak": {
                                    bulgu: {
                                        "durum": "tamamlandi",
                                        "seviye": "Belirgin"
                                    }
                                }
                            },
                            model_surumu=surum,
                            analiz_tarihi=tarih
                        )

                        db.add(kayit)
                        db.flush()
                        return kayit.id

                    eski_id = analiz_ekle(
                        k1.id,
                        "leke",
                        simdi - timedelta(days=2)
                    )

                    db.commit()

                    sonuc = onerileri_al(h1)

                    self.assertEqual(
                        sonuc["gorsel_analiz_id"], eski_id
                    )

                    self.assertEqual(
                        sonuc["gorsel_oneriler"][0]["bulgu"],
                        "leke"
                    )

                    print("OK - V3 analizinden oneri")

                    yeni_id = analiz_ekle(
                        k1.id,
                        "sivilce",
                        simdi - timedelta(days=1),
                        surum="V4"
                    )

                    db.commit()

                    sonuc = onerileri_al(h1)

                    self.assertEqual(
                        sonuc["gorsel_analiz_id"], yeni_id
                    )

                    self.assertEqual(
                        sonuc["gorsel_oneriler"][0]["bulgu"],
                        "sivilce"
                    )

                    print("OK - En guncel V4 analizi secildi")

                    analiz_ekle(
                        k1.id,
                        "kizariklik",
                        simdi,
                        basarili=False
                    )

                    db.commit()

                    self.assertEqual(
                        onerileri_al(h1)["gorsel_analiz_id"],
                        yeni_id
                    )

                    print("OK - Basarisiz analiz dislandi")

                    analiz_ekle(
                        k1.id,
                        "doku",
                        simdi,
                        surum="V2"
                    )

                    db.commit()

                    self.assertEqual(
                        onerileri_al(h1)["gorsel_analiz_id"],
                        yeni_id
                    )

                    print("OK - Eski V2 analiz dislandi")

                    self.assertFalse(
                        onerileri_al(h2)["gorsel_analiz_mevcut"]
                    )

                    diger_id = analiz_ekle(
                        k2.id,
                        "gozenek",
                        simdi
                    )

                    db.commit()

                    self.assertEqual(
                        onerileri_al(h1)["gorsel_analiz_id"],
                        yeni_id
                    )

                    self.assertEqual(
                        onerileri_al(h2)["gorsel_analiz_id"],
                        diger_id
                    )

                    self.assertEqual(
                        onerileri_al(h2)["gorsel_oneriler"][0]["bulgu"],
                        "gozenek"
                    )

                    print("OK - Kullanici veri izolasyonu")

                self.assertEqual(
                    client.get("/bakim/oneriler").status_code,
                    401
                )

                print("OK - Yetkisiz erisim engellendi")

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

import unittest
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, update

from src.api import app
from src.database import get_db
from src.models import Kullanici, Uyelik


class UyelikTestleri(unittest.TestCase):

    def test_uyelik(self):
        emails = [
            f"uyelik-{uuid4().hex}@example.com"
            for _ in range(2)
        ]

        yollar = app.openapi()["paths"]

        kayit_yolu = next(
            p for p in yollar if p.endswith("/kayit")
        )

        giris_yolu = next(
            p for p in yollar if p.endswith("/giris")
        )

        profil_yolu = next(
            p for p in yollar if p.endswith("/ben")
        )

        sifre = "VeloraTest!9Xq"

        def kontrol(yanit, kod=200):
            self.assertEqual(
                yanit.status_code, kod, yanit.text
            )
            return yanit.json()

        try:
            with TestClient(app) as client:

                headers = []

                for email in emails:
                    r = client.post(kayit_yolu, json={
                        "ad": "Uyelik Testi",
                        "email": email,
                        "sifre": sifre
                    })

                    self.assertIn(
                        r.status_code, (200, 201), r.text
                    )

                    token = kontrol(client.post(
                        giris_yolu,
                        json={"email": email, "sifre": sifre}
                    ))["access_token"]

                    headers.append({
                        "Authorization": f"Bearer {token}"
                    })

                a, b = headers

                sonuc = kontrol(client.get(
                    "/uyelik", headers=a
                ))

                self.assertEqual(sonuc["paket"], "free")
                self.assertEqual(sonuc["urun_limiti"], 5)
                print("OK 1 - Varsayilan Free uyelik")

                sonuc = kontrol(client.post(
                    "/uyelik/demo-odeme",
                    headers=a,
                    json={"sonuc": "basarisiz"}
                ))

                self.assertFalse(sonuc["basarili"])
                self.assertEqual(
                    sonuc["uyelik"]["paket"], "free"
                )
                print("OK 2 - Basarisiz demo odeme")

                sonuc = kontrol(client.post(
                    "/uyelik/demo-odeme",
                    headers=a,
                    json={"sonuc": "basarili"}
                ))

                self.assertTrue(sonuc["basarili"])
                self.assertEqual(
                    sonuc["uyelik"]["paket"], "premium"
                )
                self.assertIsNone(
                    sonuc["uyelik"]["urun_limiti"]
                )
                print("OK 3 - Premium aktivasyonu")

                urunler = kontrol(client.get(
                    "/urunler", headers=a
                ))

                self.assertEqual(urunler["paket"], "premium")
                self.assertIsNone(urunler["limit"])
                print("OK 4 - Koleksiyon entegrasyonu")

                kontrol(client.post(
                    "/uyelik/demo-odeme",
                    headers=a,
                    json={"sonuc": "basarili"}
                ), 409)
                print("OK 5 - Tekrar odeme engeli")

                profil = kontrol(client.get(
                    profil_yolu, headers=a
                ))

                self.assertEqual(profil["paket"], "premium")
                print("OK 6 - Profil entegrasyonu")

                diger = kontrol(client.get(
                    "/uyelik", headers=b
                ))
                self.assertEqual(diger["paket"], "free")

                gecmis = kontrol(client.get(
                    "/uyelik/odemeler", headers=b
                ))
                self.assertEqual(gecmis, [])
                print("OK 7 - Kullanici izolasyonu")

                gecmis = kontrol(client.get(
                    "/uyelik/odemeler", headers=a
                ))
                self.assertEqual(len(gecmis), 2)
                self.assertEqual(
                    {k["durum"] for k in gecmis},
                    {"basarili", "basarisiz"}
                )
                print("OK 8 - Odeme gecmisi")

                self.assertIn(
                    client.get("/uyelik").status_code,
                    (401, 403)
                )
                print("OK 9 - Yetkisiz erisim engeli")

                iptal = kontrol(client.delete(
                    "/uyelik/premium", headers=a
                ))
                self.assertEqual(iptal["paket"], "free")
                self.assertEqual(iptal["urun_limiti"], 5)
                print("OK 10 - Uyelik iptali")

                kontrol(client.post(
                    "/uyelik/demo-odeme",
                    headers=a,
                    json={"sonuc": "basarili"}
                ))

                kaynak = get_db()
                db = next(kaynak)

                try:
                    db.execute(
                        update(Uyelik)
                        .where(
                            Uyelik.kullanici_id == profil["id"]
                        )
                        .values(
                            bitis_tarihi=(
                                datetime.now(timezone.utc)
                                - timedelta(days=1)
                            )
                        )
                    )
                    db.commit()
                finally:
                    kaynak.close()

                sonuc = kontrol(client.get(
                    "/uyelik", headers=a
                ))
                self.assertEqual(sonuc["paket"], "free")

                sonuc = kontrol(client.get(
                    profil_yolu, headers=a
                ))
                self.assertEqual(sonuc["paket"], "free")
                print("OK 11 - Suresi dolan Premium uyelik")

        finally:
            kaynak = get_db()
            db = next(kaynak)

            try:
                db.execute(
                    delete(Kullanici).where(
                        Kullanici.email.in_(emails)
                    )
                )
                db.commit()
            finally:
                kaynak.close()


if __name__ == "__main__":
    unittest.main()

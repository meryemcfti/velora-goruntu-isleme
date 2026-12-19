import unittest
from datetime import datetime, timedelta, timezone

import jwt

from src.security import (
    sifre_hashle,
    sifre_dogrula,
    token_olustur,
    token_dogrula,
    SECRET_KEY,
    ALGORITHM
)


class GuvenlikTestleri(unittest.TestCase):

    def test_01_sifre_hashleme(self):
        sifre = "VeloraTest123!"
        sonuc = sifre_hashle(sifre)

        self.assertNotEqual(sifre, sonuc)
        self.assertTrue(sonuc.startswith("$argon2id$"))

    def test_02_dogru_sifre(self):
        sifre = "VeloraTest123!"
        sonuc = sifre_hashle(sifre)

        self.assertTrue(sifre_dogrula(sifre, sonuc))

    def test_03_yanlis_sifre(self):
        sonuc = sifre_hashle("VeloraTest123!")

        self.assertFalse(
            sifre_dogrula("YanlisSifre", sonuc)
        )

    def test_04_benzersiz_salt(self):
        sifre = "VeloraTest123!"

        self.assertNotEqual(
            sifre_hashle(sifre),
            sifre_hashle(sifre)
        )

    def test_05_gecerli_token(self):
        token = token_olustur(1)

        self.assertEqual(token_dogrula(token), 1)

    def test_06_gecersiz_token(self):
        self.assertIsNone(
            token_dogrula("gecersiz.token")
        )

    def test_07_degistirilmis_token(self):
        token = token_olustur(1)
        baslik, icerik, imza = token.split(".")

        yeni_icerik = (
            ("A" if icerik[0] != "A" else "B")
            + icerik[1:]
        )

        bozuk_token = ".".join(
            [baslik, yeni_icerik, imza]
        )

        self.assertIsNone(token_dogrula(bozuk_token))

    def test_08_suresi_dolmus_token(self):
        simdi = datetime.now(timezone.utc)

        token = jwt.encode(
            {
                "sub": "1",
                "iat": simdi - timedelta(minutes=10),
                "exp": simdi - timedelta(minutes=1),
                "type": "access"
            },
            SECRET_KEY,
            algorithm=ALGORITHM
        )

        self.assertIsNone(token_dogrula(token))

    def test_09_gecersiz_kullanici_id(self):
        token = token_olustur(0)

        self.assertIsNone(token_dogrula(token))

    def test_10_yanlis_token_tipi(self):
        simdi = datetime.now(timezone.utc)

        token = jwt.encode(
            {
                "sub": "1",
                "iat": simdi,
                "exp": simdi + timedelta(minutes=5),
                "type": "refresh"
            },
            SECRET_KEY,
            algorithm=ALGORITHM
        )

        self.assertIsNone(token_dogrula(token))


if __name__ == "__main__":
    unittest.main()

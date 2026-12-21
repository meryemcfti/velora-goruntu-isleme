
from uuid import uuid4

from sqlalchemy import select

from src.database import SessionLocal
from src.models import Kullanici


def test_persistence():

    email = f"test-{uuid4().hex}@example.invalid"

    try:

        with SessionLocal() as db:

            kullanici = Kullanici(
                ad="Velora Kalicilik Testi",
                email=email,
                sifre_hash="TEST_ONLY_NOT_A_REAL_HASH"
            )

            db.add(kullanici)
            db.commit()

            print("[BASARILI] Kayit commit ile saklandi.")


        with SessionLocal() as db:

            kullanici = db.execute(
                select(Kullanici).where(
                    Kullanici.email == email
                )
            ).scalar_one()

            assert kullanici.ad == "Velora Kalicilik Testi"

            print("[BASARILI] Yeni oturumda kayit bulundu.")

            db.delete(kullanici)
            db.commit()

            print("[BASARILI] Test kaydi silindi.")


        with SessionLocal() as db:

            kullanici = db.execute(
                select(Kullanici).where(
                    Kullanici.email == email
                )
            ).scalar_one_or_none()

            assert kullanici is None

            print("[BASARILI] Kalici silme dogrulandi.")

        print("\nKALICILIK TESTLERI: 4/4 BASARILI")

    finally:

        with SessionLocal() as db:

            kullanici = db.execute(
                select(Kullanici).where(
                    Kullanici.email == email
                )
            ).scalar_one_or_none()

            if kullanici is not None:
                db.delete(kullanici)
                db.commit()


if __name__ == "__main__":
    test_persistence()

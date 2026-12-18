
from uuid import uuid4

from sqlalchemy import select

from src.database import SessionLocal
from src.models import Kullanici


def test_crud():
    db = SessionLocal()

    try:
        # 1. CREATE - Veri ekleme
        email = f"test-{uuid4().hex}@example.invalid"

        kullanici = Kullanici(
            ad="Velora Test",
            email=email,
            sifre_hash="TEST_ONLY_NOT_A_REAL_HASH"
        )

        db.add(kullanici)
        db.flush()

        kullanici_id = kullanici.id

        assert kullanici_id is not None
        print("[BASARILI] CREATE - Kullanici eklendi.")

        # 2. READ - Veri okuma
        kayit = db.execute(
            select(Kullanici).where(
                Kullanici.email == email
            )
        ).scalar_one()

        assert kayit.ad == "Velora Test"
        print("[BASARILI] READ - Kullanici okundu.")

        # 3. UPDATE - Veri guncelleme
        kayit.ad = "Velora Guncel Test"

        db.flush()
        db.refresh(kayit)

        assert kayit.ad == "Velora Guncel Test"
        print("[BASARILI] UPDATE - Kullanici guncellendi.")

        # 4. DELETE - Veri silme
        db.delete(kayit)
        db.flush()

        silinen_kayit = db.execute(
            select(Kullanici).where(
                Kullanici.id == kullanici_id
            )
        ).scalar_one_or_none()

        assert silinen_kayit is None
        print("[BASARILI] DELETE - Kullanici silindi.")

        print("\nCRUD TESTLERI: 4/4 BASARILI")

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    test_crud()

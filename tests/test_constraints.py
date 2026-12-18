
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.database import SessionLocal
from src.models import (
    Kullanici,
    CiltProfili,
    KisiselFiltre,
    Uyelik
)


def hata_bekle(db, nesne, kod, mesaj):
    try:
        with db.begin_nested():
            db.add(nesne)
            db.flush()

    except IntegrityError as hata:
        assert hata.orig.sqlstate == kod
        print(f"[BASARILI] {mesaj}")

    else:
        raise AssertionError(
            f"Kisitlama calismadi: {mesaj}"
        )


def test_constraints():
    db = SessionLocal()

    try:
        email = f"test-{uuid4().hex}@example.invalid"

        kullanici = Kullanici(
            ad="Velora Iliski Testi",
            email=email,
            sifre_hash="TEST_ONLY_NOT_A_REAL_HASH"
        )

        db.add(kullanici)
        db.flush()

        kullanici_id = kullanici.id

        # 1. Gecerli tablo iliskisi
        profil = CiltProfili(
            kullanici_id=kullanici_id,
            cilt_tipi="karma"
        )

        db.add(profil)
        db.flush()

        assert profil.kullanici_id == kullanici_id
        print("[BASARILI] Gecerli tablo iliskisi.")

        # 2. Foreign Key kontrolu
        hata_bekle(
            db,
            KisiselFiltre(
                kullanici_id=-1,
                icerik_adi="Test"
            ),
            "23503",
            "FOREIGN KEY - Gecersiz kullanici engellendi."
        )

        # 3. Benzersiz email kontrolu
        hata_bekle(
            db,
            Kullanici(
                ad="Tekrar Test",
                email=email,
                sifre_hash="TEST_ONLY"
            ),
            "23505",
            "UNIQUE - Tekrar eden email engellendi."
        )

        # 4. Bir kullaniciya tek cilt profili
        hata_bekle(
            db,
            CiltProfili(
                kullanici_id=kullanici_id,
                cilt_tipi="kuru"
            ),
            "23505",
            "UNIQUE - Ikinci cilt profili engellendi."
        )

        # 5. Gecersiz uyelik paketi
        hata_bekle(
            db,
            Uyelik(
                kullanici_id=kullanici_id,
                paket="gecersiz_paket"
            ),
            "23514",
            "CHECK - Gecersiz uyelik engellendi."
        )

        # 6. Tekrar eden kisisel filtre
        filtre = KisiselFiltre(
            kullanici_id=kullanici_id,
            icerik_adi="Glycerin"
        )

        db.add(filtre)
        db.flush()

        hata_bekle(
            db,
            KisiselFiltre(
                kullanici_id=kullanici_id,
                icerik_adi="Glycerin"
            ),
            "23505",
            "UNIQUE - Tekrar eden filtre engellendi."
        )

        # 7. CASCADE silme kontrolu
        db.delete(kullanici)
        db.flush()

        kalan_profil = db.execute(
            select(CiltProfili).where(
                CiltProfili.kullanici_id == kullanici_id
            )
        ).scalar_one_or_none()

        kalan_filtre = db.execute(
            select(KisiselFiltre).where(
                KisiselFiltre.kullanici_id == kullanici_id
            )
        ).scalar_one_or_none()

        assert kalan_profil is None
        assert kalan_filtre is None

        print("[BASARILI] CASCADE - Iliskili kayitlar silindi.")

        print("\nVERI BUTUNLUGU TESTLERI: 7/7 BASARILI")

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    test_constraints()

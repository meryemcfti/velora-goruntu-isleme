from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, func, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from src.auth import aktif_kullanici
from src.database import get_db
from src.barkod import barkod_gecerli_mi
from src.models import (
    Kullanici, Urun, KullaniciUrunu, Uyelik,
    UrunListesi, UrunListeAdimi
)

router = APIRouter(
    prefix="/urunler",
    tags=["Urun Koleksiyonu"]
)

FREE_URUN_LIMITI = 5


class UrunIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    urun_adi: str = Field(min_length=1, max_length=255)
    marka: str | None = Field(default=None, max_length=150)
    kategori: str | None = Field(default=None, max_length=100)
    barkod: str | None = Field(default=None, max_length=50)
    icerikler: str | None = Field(default=None, max_length=20000)
    favori: bool = False
    notlar: str | None = Field(default=None, max_length=2000)


class UrunGuncellemeIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    favori: bool | None = None
    notlar: str | None = Field(default=None, max_length=2000)


def premium_mu(db, kullanici_id):
    uyelik = db.scalar(
        select(Uyelik).where(
            Uyelik.kullanici_id == kullanici_id
        )
    )

    return bool(
        uyelik
        and uyelik.paket == "premium"
        and uyelik.durum == "aktif"
        and uyelik.bitis_tarihi is not None
        and uyelik.bitis_tarihi > datetime.now(timezone.utc)
    )


def urun_sayisi(db, kullanici_id):
    return db.scalar(
        select(func.count(KullaniciUrunu.id)).where(
            KullaniciUrunu.kullanici_id == kullanici_id
        )
    )


def koleksiyon_kaydi_bul(db, kullanici_id, kayit_id):
    kayit = db.scalar(
        select(KullaniciUrunu).where(
            KullaniciUrunu.id == kayit_id,
            KullaniciUrunu.kullanici_id == kullanici_id
        )
    )

    if kayit is None:
        raise HTTPException(404, "Urun bulunamadi.")

    return kayit


def urun_verisi(kayit, urun):
    return {
        "id": kayit.id,
        "urun_id": urun.id,
        "urun_adi": urun.urun_adi,
        "marka": urun.marka,
        "kategori": urun.kategori,
        "barkod": urun.barkod,
        "icerikler": urun.icerikler,
        "favori": kayit.favori,
        "notlar": kayit.notlar,
        "eklenme_tarihi": kayit.eklenme_tarihi
    }


@router.get("")
def urunleri_getir(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    kayitlar = db.execute(
        select(KullaniciUrunu, Urun)
        .join(Urun, Urun.id == KullaniciUrunu.urun_id)
        .where(KullaniciUrunu.kullanici_id == kullanici.id)
        .order_by(
            KullaniciUrunu.favori.desc(),
            KullaniciUrunu.id.desc()
        )
    ).all()

    premium = premium_mu(db, kullanici.id)
    toplam = len(kayitlar)

    return {
        "paket": "premium" if premium else "free",
        "toplam": toplam,
        "limit": None if premium else FREE_URUN_LIMITI,
        "kalan": None if premium else max(
            0, FREE_URUN_LIMITI - toplam
        ),
        "urunler": [
            urun_verisi(k, u) for k, u in kayitlar
        ]
    }


@router.post("", status_code=201)
def urun_ekle(
    istek: UrunIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    barkod = istek.barkod or None

    if barkod and not barkod_gecerli_mi(barkod):
        raise HTTPException(400, "Gecersiz barkod.")

    # Es zamanli isteklerde limitin asilmasini engelle.
    db.execute(
        select(Kullanici.id)
        .where(Kullanici.id == kullanici.id)
        .with_for_update()
    )

    urun = None

    if barkod:
        urun = db.scalar(
            select(Urun).where(Urun.barkod == barkod)
        )

    if urun is not None:
        mevcut = db.scalar(
            select(KullaniciUrunu).where(
                KullaniciUrunu.kullanici_id == kullanici.id,
                KullaniciUrunu.urun_id == urun.id
            )
        )

        if mevcut is not None:
            raise HTTPException(
                409, "Bu urun zaten koleksiyonunuzda."
            )

    if not premium_mu(db, kullanici.id):
        if urun_sayisi(db, kullanici.id) >= FREE_URUN_LIMITI:
            raise HTTPException(
                403,
                "Ucretsiz urun limitiniz doldu. "
                "Premium uyelige gecebilirsiniz."
            )

    if urun is None:
        bilgiler = {
            "urun_adi": istek.urun_adi,
            "marka": istek.marka,
            "kategori": istek.kategori,
            "barkod": barkod,
            "icerikler": istek.icerikler
        }

        if barkod:
            db.execute(
                insert(Urun)
                .values(**bilgiler)
                .on_conflict_do_nothing(
                    index_elements=["barkod"]
                )
            )

            urun = db.scalar(
                select(Urun).where(Urun.barkod == barkod)
            )
        else:
            urun = Urun(**bilgiler)
            db.add(urun)
            db.flush()

    kayit = KullaniciUrunu(
        kullanici_id=kullanici.id,
        urun_id=urun.id,
        favori=istek.favori,
        notlar=istek.notlar
    )

    db.add(kayit)
    db.commit()
    db.refresh(kayit)

    return urun_verisi(kayit, urun)


@router.patch("/{kayit_id}")
def urun_guncelle(
    kayit_id: int,
    istek: UrunGuncellemeIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    kayit = koleksiyon_kaydi_bul(
        db, kullanici.id, kayit_id
    )

    if istek.favori is not None:
        kayit.favori = istek.favori

    if "notlar" in istek.model_fields_set:
        kayit.notlar = istek.notlar

    db.commit()

    return urun_verisi(
        kayit, db.get(Urun, kayit.urun_id)
    )


@router.delete("/{kayit_id}")
def urun_sil(
    kayit_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    # Ayni kullanicinin koleksiyon islemlerini sirala.
    db.execute(
        select(Kullanici.id)
        .where(Kullanici.id == kullanici.id)
        .with_for_update()
    )

    kayit = koleksiyon_kaydi_bul(
        db, kullanici.id, kayit_id
    )

    # Yalnizca kullanicinin kendi listelerini belirle.
    kullanici_listeleri = select(UrunListesi.id).where(
        UrunListesi.kullanici_id == kullanici.id
    )

    # Urunu kullanicinin tum listelerinden kaldir.
    db.execute(
        delete(UrunListeAdimi).where(
            UrunListeAdimi.liste_id.in_(kullanici_listeleri),
            UrunListeAdimi.urun_id == kayit.urun_id
        )
    )

    # Koleksiyon kaydini ayni transaction icinde sil.
    db.delete(kayit)
    db.commit()

    return {
        "basarili": True,
        "mesaj": "Urun koleksiyondan silindi."
    }

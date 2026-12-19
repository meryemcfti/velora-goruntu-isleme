from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from src.database import get_db
from src.auth import aktif_kullanici
from src.models import Kullanici, CiltProfili, KisiselFiltre


router = APIRouter(
    prefix="/profil",
    tags=["Profil ve Kisisel Filtreler"]
)


class ProfilIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    cilt_tipi: str | None = Field(default=None, max_length=50)
    hassasiyet: str | None = Field(default=None, max_length=50)
    cilt_hedefleri: list[str] = Field(default_factory=list, max_length=20)
    notlar: str | None = Field(default=None, max_length=2000)


class FiltreIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    icerik_adi: str = Field(min_length=1, max_length=255)
    aciklama: str | None = Field(default=None, max_length=1000)


def profil_verisi(profil):
    return {
        "cilt_tipi": profil.cilt_tipi if profil else None,
        "hassasiyet": profil.hassasiyet if profil else None,
        "cilt_hedefleri": (profil.cilt_hedefleri or []) if profil else [],
        "notlar": profil.notlar if profil else None
    }


def filtre_verisi(filtre):
    return {
        "id": filtre.id,
        "icerik_adi": filtre.icerik_adi,
        "aciklama": filtre.aciklama
    }


@router.get("/cilt")
def cilt_profili_getir(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    profil = db.scalar(
        select(CiltProfili).where(
            CiltProfili.kullanici_id == kullanici.id
        )
    )

    return profil_verisi(profil)


@router.put("/cilt")
def cilt_profili_guncelle(
    istek: ProfilIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    profil = db.scalar(
        select(CiltProfili).where(
            CiltProfili.kullanici_id == kullanici.id
        )
    )

    if profil is None:
        profil = CiltProfili(kullanici_id=kullanici.id)
        db.add(profil)

    profil.cilt_tipi = istek.cilt_tipi
    profil.hassasiyet = istek.hassasiyet
    profil.cilt_hedefleri = istek.cilt_hedefleri
    profil.notlar = istek.notlar

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Profil kaydi cakisti. Tekrar deneyiniz.")

    db.refresh(profil)

    return profil_verisi(profil)


@router.get("/filtreler")
def filtreleri_getir(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    filtreler = db.scalars(
        select(KisiselFiltre).where(
            KisiselFiltre.kullanici_id == kullanici.id
        ).order_by(KisiselFiltre.id)
    ).all()

    return [filtre_verisi(f) for f in filtreler]


@router.post("/filtreler", status_code=201)
def filtre_ekle(
    istek: FiltreIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    ad = " ".join(istek.icerik_adi.split()).lower()

    filtre = KisiselFiltre(
        kullanici_id=kullanici.id,
        icerik_adi=ad,
        aciklama=istek.aciklama
    )

    try:
        db.add(filtre)
        db.commit()
        db.refresh(filtre)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Bu filtre zaten kayitli."
        )

    return filtre_verisi(filtre)


@router.delete("/filtreler/{filtre_id}")
def filtre_sil(
    filtre_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    filtre = db.scalar(
        select(KisiselFiltre).where(
            KisiselFiltre.id == filtre_id,
            KisiselFiltre.kullanici_id == kullanici.id
        )
    )

    if filtre is None:
        raise HTTPException(
            status_code=404,
            detail="Filtre bulunamadi."
        )

    db.delete(filtre)
    db.commit()

    return {"mesaj": "Filtre silindi."}

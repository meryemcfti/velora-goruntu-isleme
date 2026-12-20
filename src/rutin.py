from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from src.database import get_db
from src.auth import aktif_kullanici
from src.models import Kullanici, BakimRutini, RutinAdimi, Hatirlatma

router = APIRouter(prefix="/rutinler", tags=["Bakim Rutinleri"])


class AdimIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    adim_adi: str = Field(min_length=1, max_length=150)
    aciklama: str | None = Field(default=None, max_length=1000)


class RutinIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    rutin_adi: str = Field(min_length=1, max_length=100)
    rutin_tipi: Literal["sabah", "aksam"]
    aktif: bool = True
    adimlar: list[AdimIstegi] = Field(
        default_factory=list, max_length=30
    )


def rutin_bul(db, kullanici_id, rutin_id):
    rutin = db.scalar(
        select(BakimRutini).where(
            BakimRutini.id == rutin_id,
            BakimRutini.kullanici_id == kullanici_id
        )
    )

    if rutin is None:
        raise HTTPException(404, "Rutin bulunamadi.")

    return rutin


def rutin_verisi(db, rutin):
    adimlar = db.scalars(
        select(RutinAdimi)
        .where(RutinAdimi.rutin_id == rutin.id)
        .order_by(RutinAdimi.sira)
    ).all()

    return {
        "id": rutin.id,
        "rutin_adi": rutin.rutin_adi,
        "rutin_tipi": rutin.rutin_tipi,
        "aktif": rutin.aktif,
        "adimlar": [
            {
                "id": a.id,
                "adim_adi": a.adim_adi,
                "sira": a.sira,
                "aciklama": a.aciklama
            }
            for a in adimlar
        ]
    }


def adimlari_kaydet(db, rutin_id, adimlar):
    for sira, adim in enumerate(adimlar, start=1):
        db.add(RutinAdimi(
            rutin_id=rutin_id,
            adim_adi=adim.adim_adi,
            sira=sira,
            aciklama=adim.aciklama
        ))


@router.get("")
def rutinleri_getir(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutinler = db.scalars(
        select(BakimRutini)
        .where(BakimRutini.kullanici_id == kullanici.id)
        .order_by(BakimRutini.id)
    ).all()

    return {
        "rutinler": [rutin_verisi(db, r) for r in rutinler]
    }


@router.post("", status_code=201)
def rutin_olustur(
    istek: RutinIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin = BakimRutini(
        kullanici_id=kullanici.id,
        rutin_adi=istek.rutin_adi,
        rutin_tipi=istek.rutin_tipi,
        aktif=istek.aktif
    )

    db.add(rutin)
    db.flush()

    adimlari_kaydet(db, rutin.id, istek.adimlar)

    db.commit()

    return rutin_verisi(db, rutin)


@router.get("/{rutin_id}")
def rutin_getir(
    rutin_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin = rutin_bul(db, kullanici.id, rutin_id)
    return rutin_verisi(db, rutin)


@router.put("/{rutin_id}")
def rutin_guncelle(
    rutin_id: int,
    istek: RutinIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin = rutin_bul(db, kullanici.id, rutin_id)

    rutin.rutin_adi = istek.rutin_adi
    rutin.rutin_tipi = istek.rutin_tipi
    rutin.aktif = istek.aktif

    db.execute(
        delete(RutinAdimi).where(
            RutinAdimi.rutin_id == rutin.id
        )
    )

    adimlari_kaydet(db, rutin.id, istek.adimlar)

    db.commit()

    return rutin_verisi(db, rutin)


@router.delete("/{rutin_id}")
def rutin_sil(
    rutin_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin = rutin_bul(db, kullanici.id, rutin_id)

    db.delete(rutin)
    db.commit()

    return {"basarili": True, "mesaj": "Rutin silindi."}


@router.post("/oneriden/olustur", status_code=201)
def oneriden_rutin_olustur(
    rutin_tipi: Literal["sabah", "aksam"],
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    from src.bakim_asistani import bakim_onerilerini_getir

    oneriler = bakim_onerilerini_getir(
        kullanici=kullanici,
        db=db
    )

    rutin_adi = (
        "Kişisel Sabah Rutinim"
        if rutin_tipi == "sabah"
        else "Kişisel Akşam Rutinim"
    )

    istek = RutinIstegi(
        rutin_adi=rutin_adi,
        rutin_tipi=rutin_tipi,
        adimlar=[
            AdimIstegi(adim_adi=adim)
            for adim in oneriler[rutin_tipi]
        ]
    )

    return rutin_olustur(
        istek=istek,
        kullanici=kullanici,
        db=db
    )


class HatirlatmaIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    baslik: str = Field(min_length=1, max_length=150)
    saat: int = Field(ge=0, le=23)
    dakika: int = Field(ge=0, le=59)
    aktif: bool = True


def hatirlatma_verisi(h):
    return {
        "id": h.id,
        "rutin_id": h.rutin_id,
        "baslik": h.baslik,
        "saat": h.saat,
        "dakika": h.dakika,
        "aktif": h.aktif
    }


def hatirlatma_bul(db, rutin_id, hatirlatma_id):
    h = db.scalar(
        select(Hatirlatma).where(
            Hatirlatma.id == hatirlatma_id,
            Hatirlatma.rutin_id == rutin_id
        )
    )

    if h is None:
        raise HTTPException(404, "Hatirlatma bulunamadi.")

    return h


@router.get("/{rutin_id}/hatirlatmalar")
def hatirlatmalari_getir(
    rutin_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin_bul(db, kullanici.id, rutin_id)

    kayitlar = db.scalars(
        select(Hatirlatma)
        .where(Hatirlatma.rutin_id == rutin_id)
        .order_by(Hatirlatma.saat, Hatirlatma.dakika)
    ).all()

    return {
        "hatirlatmalar": [
            hatirlatma_verisi(h) for h in kayitlar
        ]
    }


@router.post("/{rutin_id}/hatirlatmalar", status_code=201)
def hatirlatma_ekle(
    rutin_id: int,
    istek: HatirlatmaIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin_bul(db, kullanici.id, rutin_id)

    h = Hatirlatma(
        rutin_id=rutin_id,
        **istek.model_dump()
    )

    db.add(h)
    db.commit()

    return hatirlatma_verisi(h)


@router.put("/{rutin_id}/hatirlatmalar/{hatirlatma_id}")
def hatirlatma_guncelle(
    rutin_id: int,
    hatirlatma_id: int,
    istek: HatirlatmaIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin_bul(db, kullanici.id, rutin_id)
    h = hatirlatma_bul(db, rutin_id, hatirlatma_id)

    for alan, deger in istek.model_dump().items():
        setattr(h, alan, deger)

    db.commit()

    return hatirlatma_verisi(h)


@router.delete("/{rutin_id}/hatirlatmalar/{hatirlatma_id}")
def hatirlatma_sil(
    rutin_id: int,
    hatirlatma_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    rutin_bul(db, kullanici.id, rutin_id)
    h = hatirlatma_bul(db, rutin_id, hatirlatma_id)

    db.delete(h)
    db.commit()

    return {"basarili": True}

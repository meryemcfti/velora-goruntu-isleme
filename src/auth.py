from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from src.database import get_db
from src.models import Kullanici, Uyelik
from src.security import (
    sifre_hashle,
    sifre_dogrula,
    token_olustur,
    token_dogrula
)

router = APIRouter(
    prefix="/auth",
    tags=["Kimlik Dogrulama"]
)

bearer = HTTPBearer(auto_error=False)


class KayitIstegi(BaseModel):
    ad: str = Field(min_length=2, max_length=100)
    email: EmailStr = Field(max_length=255)
    sifre: str = Field(min_length=8, max_length=128)


class GirisIstegi(BaseModel):
    email: EmailStr = Field(max_length=255)
    sifre: str = Field(min_length=1, max_length=128)


def aktif_kullanici(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db)
):
    hata = HTTPException(
        status_code=401,
        detail="Gecersiz veya suresi dolmus oturum.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise hata

    kullanici_id = token_dogrula(credentials.credentials)

    if kullanici_id is None:
        raise hata

    kullanici = db.get(Kullanici, kullanici_id)

    if kullanici is None or not kullanici.aktif:
        raise hata

    return kullanici


@router.post("/kayit", status_code=201)
def kayit(
    istek: KayitIstegi,
    db: Session = Depends(get_db)
):
    email = str(istek.email).strip().lower()
    ad = istek.ad.strip()

    if len(ad) < 2:
        raise HTTPException(
            status_code=422,
            detail="Gecerli bir ad giriniz."
        )

    mevcut = db.scalar(
        select(Kullanici).where(Kullanici.email == email)
    )

    if mevcut:
        raise HTTPException(
            status_code=409,
            detail="Bu e-posta zaten kayitli."
        )

    kullanici = Kullanici(
        ad=ad,
        email=email,
        sifre_hash=sifre_hashle(istek.sifre),
        aktif=True
    )

    try:
        db.add(kullanici)
        db.flush()

        uyelik = Uyelik(
            kullanici_id=kullanici.id,
            paket="free",
            durum="aktif"
        )

        db.add(uyelik)
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Kullanici kaydi olusturulamadi."
        )

    return {
        "mesaj": "Kayit basarili.",
        "id": kullanici.id,
        "ad": kullanici.ad,
        "email": kullanici.email,
        "paket": "free"
    }


@router.post("/giris")
def giris(
    istek: GirisIstegi,
    db: Session = Depends(get_db)
):
    email = str(istek.email).strip().lower()

    kullanici = db.scalar(
        select(Kullanici).where(Kullanici.email == email)
    )

    if (
        kullanici is None
        or not kullanici.aktif
        or not sifre_dogrula(
            istek.sifre,
            kullanici.sifre_hash
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="E-posta veya sifre hatali."
        )

    return {
        "access_token": token_olustur(kullanici.id),
        "token_type": "bearer",
        "kullanici_id": kullanici.id,
        "ad": kullanici.ad
    }


@router.get("/ben")
def profil(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    uyelik = db.scalar(
        select(Uyelik).where(
            Uyelik.kullanici_id == kullanici.id
        )
    )

    return {
        "id": kullanici.id,
        "ad": kullanici.ad,
        "email": kullanici.email,
        "aktif": kullanici.aktif,
        "paket": uyelik.paket if uyelik else "free"
    }

from datetime import datetime, timezone, timedelta
from decimal import Decimal
from uuid import uuid4
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database import get_db
from src.auth import aktif_kullanici
from src.models import Kullanici, Uyelik, DemoOdeme
from src.urun_koleksiyonu import (
    premium_mu, urun_sayisi, FREE_URUN_LIMITI
)

router = APIRouter(
    prefix="/uyelik",
    tags=["Uyelik ve Demo Odeme"]
)

DEMO_TUTAR = Decimal("99.90")
PREMIUM_GUN = 30

PREMIUM_PAKETLER = {
    "aylik": {
        "tutar": DEMO_TUTAR,
        "gun": PREMIUM_GUN
    },
    "yillik": {
        "tutar": Decimal("1000.00"),
        "gun": 365
    }
}


class DemoOdemeIstegi(BaseModel):
    sonuc: Literal["basarili", "basarisiz"]
    plan: Literal["aylik", "yillik"] = "aylik"


def uyelik_bul(db, kullanici_id):
    return db.scalar(
        select(Uyelik).where(
            Uyelik.kullanici_id == kullanici_id
        )
    )


def kullaniciyi_kilitle(db, kullanici_id):
    db.execute(
        select(Kullanici.id)
        .where(Kullanici.id == kullanici_id)
        .with_for_update()
    )


def uyelik_verisi(db, kullanici_id):
    uyelik = uyelik_bul(db, kullanici_id)
    premium = premium_mu(db, kullanici_id)
    toplam = urun_sayisi(db, kullanici_id)

    return {
        "paket": "premium" if premium else "free",
        "premium_aktif": premium,
        "bitis_tarihi": (
            uyelik.bitis_tarihi if premium else None
        ),
        "urun_sayisi": toplam,
        "urun_limiti": None if premium else FREE_URUN_LIMITI,
        "urun_kalan": (
            None if premium else max(0, FREE_URUN_LIMITI - toplam)
        ),
        "demo_tutar": str(DEMO_TUTAR),
        "para_birimi": "TRY",
        "premium_gun": PREMIUM_GUN,
        "premium_paketler": {
            ad: {
                "tutar": str(paket["tutar"]),
                "gun": paket["gun"]
            }
            for ad, paket in PREMIUM_PAKETLER.items()
        },
        "demo": True
    }


@router.get("")
def uyelik_getir(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    return uyelik_verisi(db, kullanici.id)


@router.post("/demo-odeme")
def demo_odeme(
    istek: DemoOdemeIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    kullaniciyi_kilitle(db, kullanici.id)

    if premium_mu(db, kullanici.id):
        raise HTTPException(409, "Premium uyeliginiz zaten aktif.")

    secilen_paket = PREMIUM_PAKETLER[istek.plan]

    odeme = DemoOdeme(
        kullanici_id=kullanici.id,
        islem_no="DEMO-" + uuid4().hex,
        tutar=secilen_paket["tutar"],
        para_birimi="TRY",
        durum=istek.sonuc
    )
    db.add(odeme)

    if istek.sonuc == "basarili":
        uyelik = uyelik_bul(db, kullanici.id)

        if uyelik is None:
            uyelik = Uyelik(kullanici_id=kullanici.id)
            db.add(uyelik)

        simdi = datetime.now(timezone.utc)

        uyelik.paket = "premium"
        uyelik.durum = "aktif"
        uyelik.baslangic_tarihi = simdi
        uyelik.bitis_tarihi = simdi + timedelta(days=secilen_paket["gun"])

    db.commit()
    db.refresh(odeme)

    return {
        "basarili": istek.sonuc == "basarili",
        "islem_no": odeme.islem_no,
        "odeme_durumu": odeme.durum,
        "plan": istek.plan,
        "tutar": str(odeme.tutar),
        "demo": True,
        "mesaj": (
            "Demo odeme basarili. Premium uyelik aktif."
            if istek.sonuc == "basarili"
            else "Demo odeme basarisiz. Uyelik degismedi."
        ),
        "uyelik": uyelik_verisi(db, kullanici.id)
    }


@router.delete("/premium")
def premium_iptal(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    kullaniciyi_kilitle(db, kullanici.id)

    if not premium_mu(db, kullanici.id):
        raise HTTPException(409, "Aktif Premium uyeliginiz yok.")

    uyelik = uyelik_bul(db, kullanici.id)
    uyelik.durum = "iptal"

    db.commit()

    return uyelik_verisi(db, kullanici.id)


@router.get("/odemeler")
def odeme_gecmisi(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    kayitlar = db.scalars(
        select(DemoOdeme)
        .where(DemoOdeme.kullanici_id == kullanici.id)
        .order_by(DemoOdeme.id.desc())
        .limit(20)
    ).all()

    return [
        {
            "islem_no": k.islem_no,
            "tutar": str(k.tutar),
            "para_birimi": k.para_birimi,
            "durum": k.durum,
            "odeme_tarihi": k.odeme_tarihi,
            "demo": True
        }
        for k in kayitlar
    ]

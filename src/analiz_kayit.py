from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database import get_db
from src.auth import aktif_kullanici
from src.models import (
    Kullanici,
    CiltAnalizi,
    KozmetikAnalizi,
    KisiselFiltre,
    KullanimKaydi
)

router = APIRouter(
    prefix="/gecmis",
    tags=["Analiz Gecmisi"]
)


def kullanici_filtreleri(db, kullanici_id):
    return list(db.scalars(
        select(KisiselFiltre.icerik_adi).where(
            KisiselFiltre.kullanici_id == kullanici_id
        )
    ).all())


def cilt_kaydet(db, kullanici_id, sonuc):
    if not sonuc.get("basarili"):
        return None

    kayit = CiltAnalizi(
        kullanici_id=kullanici_id,
        basarili=True,
        kalite_sonucu=jsonable_encoder(sonuc.get("kalite")),
        gorunum_sonucu=jsonable_encoder(sonuc.get("gorunum")),
        model_surumu="V3"
    )

    db.add(kayit)

    db.add(KullanimKaydi(
        kullanici_id=kullanici_id,
        islem_tipi="cilt_analizi"
    ))

    db.commit()
    db.refresh(kayit)

    return kayit.id


def kozmetik_kaydet(
    db, kullanici_id, metin, sonuc, filtreler, onaylandi
):
    if not onaylandi or not sonuc.get("basarili"):
        return None

    kayit = KozmetikAnalizi(
        kullanici_id=kullanici_id,
        icerik_metni=metin,
        analiz_sonucu=jsonable_encoder(sonuc),
        uygulanan_filtreler=filtreler,
        kullanici_onayi=True
    )

    db.add(kayit)

    db.add(KullanimKaydi(
        kullanici_id=kullanici_id,
        islem_tipi="kozmetik_analizi"
    ))

    db.commit()
    db.refresh(kayit)

    return kayit.id


@router.get("/cilt")
def cilt_gecmisi(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    kayitlar = db.scalars(
        select(CiltAnalizi)
        .where(CiltAnalizi.kullanici_id == kullanici.id)
        .order_by(CiltAnalizi.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return [
        {
            "id": k.id,
            "basarili": k.basarili,
            "kalite": k.kalite_sonucu,
            "gorunum": k.gorunum_sonucu,
            "model_surumu": k.model_surumu,
            "analiz_tarihi": k.analiz_tarihi
        }
        for k in kayitlar
    ]


@router.get("/kozmetik")
def kozmetik_gecmisi(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    kayitlar = db.scalars(
        select(KozmetikAnalizi)
        .where(KozmetikAnalizi.kullanici_id == kullanici.id)
        .order_by(KozmetikAnalizi.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return [
        {
            "id": k.id,
            "icerik_metni": k.icerik_metni,
            "analiz_sonucu": k.analiz_sonucu,
            "uygulanan_filtreler": k.uygulanan_filtreler,
            "kullanici_onayi": k.kullanici_onayi,
            "analiz_tarihi": k.analiz_tarihi
        }
        for k in kayitlar
    ]

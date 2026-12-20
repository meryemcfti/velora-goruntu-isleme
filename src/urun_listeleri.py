import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.auth import aktif_kullanici
from src.database import get_db
from src.models import (
    Kullanici,
    Urun,
    KullaniciUrunu,
    UrunListesi,
    UrunListeAdimi
)

router = APIRouter(
    prefix="/listeler",
    tags=["Urun Listeleri ve QR Paylasimi"]
)


class ListeIstegi(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    liste_adi: str = Field(min_length=1, max_length=150)
    aciklama: str | None = Field(default=None, max_length=1000)


class ListeUrunIstegi(BaseModel):
    urun_id: int = Field(gt=0)




class TopluListeUrunIstegi(BaseModel):
    urun_idleri: list[int] = Field(min_length=1, max_length=100)


def liste_bul(db, kullanici_id, liste_id):
    liste = db.scalar(
        select(UrunListesi).where(
            UrunListesi.id == liste_id,
            UrunListesi.kullanici_id == kullanici_id
        ).with_for_update()
    )

    if liste is None:
        raise HTTPException(404, "Liste bulunamadi.")

    return liste


def liste_verisi(db, liste, sahibi=False):
    urunler = db.scalars(
        select(Urun)
        .join(
            UrunListeAdimi,
            UrunListeAdimi.urun_id == Urun.id
        )
        .where(UrunListeAdimi.liste_id == liste.id)
        .order_by(UrunListeAdimi.id)
    ).all()

    sonuc = {
        "liste_adi": liste.liste_adi,
        "aciklama": liste.aciklama,
        "urun_sayisi": len(urunler),
        "urunler": [
            {
                "urun_id": u.id,
                "urun_adi": u.urun_adi,
                "marka": u.marka,
                "kategori": u.kategori,
                "barkod": u.barkod,
                "icerikler": u.icerikler
            }
            for u in urunler
        ]
    }

    if sahibi:
        sonuc.update({
            "id": liste.id,
            "paylasim_aktif": liste.paylasim_aktif,
            "olusturulma_tarihi": liste.olusturulma_tarihi,
            "qr_verisi": (
                "velora://liste/" + liste.paylasim_anahtari
                if liste.paylasim_aktif
                and liste.paylasim_anahtari
                else None
            )
        })

    return sonuc


@router.get("")
def listeleri_getir(
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    listeler = db.scalars(
        select(UrunListesi)
        .where(UrunListesi.kullanici_id == kullanici.id)
        .order_by(UrunListesi.id.desc())
    ).all()

    return {
        "listeler": [
            liste_verisi(db, l, sahibi=True)
            for l in listeler
        ]
    }


@router.post("", status_code=201)
def liste_olustur(
    istek: ListeIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = UrunListesi(
        kullanici_id=kullanici.id,
        liste_adi=istek.liste_adi,
        aciklama=istek.aciklama,
        paylasim_aktif=False
    )

    db.add(liste)
    db.commit()
    db.refresh(liste)

    return liste_verisi(db, liste, sahibi=True)


@router.get("/paylasilan/{anahtar}")
def paylasilan_listeyi_getir(
    anahtar: str,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = db.scalar(
        select(UrunListesi).where(
            UrunListesi.paylasim_anahtari == anahtar,
            UrunListesi.paylasim_aktif.is_(True)
        )
    )

    if liste is None:
        raise HTTPException(
            404, "Paylasim bulunamadi veya iptal edildi."
        )

    return liste_verisi(db, liste)


@router.get("/{liste_id}")
def liste_getir(
    liste_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = liste_bul(db, kullanici.id, liste_id)
    return liste_verisi(db, liste, sahibi=True)


@router.put("/{liste_id}")
def liste_guncelle(
    liste_id: int,
    istek: ListeIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = liste_bul(db, kullanici.id, liste_id)

    liste.liste_adi = istek.liste_adi
    liste.aciklama = istek.aciklama

    db.commit()

    return liste_verisi(db, liste, sahibi=True)


@router.delete("/{liste_id}")
def liste_sil(
    liste_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = liste_bul(db, kullanici.id, liste_id)

    db.delete(liste)
    db.commit()

    return {"basarili": True}


@router.post("/{liste_id}/urunler", status_code=201)
def listeye_urun_ekle(
    liste_id: int,
    istek: ListeUrunIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    # Ayni kullanicinin koleksiyon islemlerini sirala.
    db.execute(
        select(Kullanici.id)
        .where(Kullanici.id == kullanici.id)
        .with_for_update()
    )

    liste = liste_bul(db, kullanici.id, liste_id)

    koleksiyon = db.scalar(
        select(KullaniciUrunu).where(
            KullaniciUrunu.kullanici_id == kullanici.id,
            KullaniciUrunu.urun_id == istek.urun_id
        )
    )

    if koleksiyon is None:
        raise HTTPException(
            404, "Urun koleksiyonunuzda bulunmuyor."
        )

    mevcut = db.scalar(
        select(UrunListeAdimi).where(
            UrunListeAdimi.liste_id == liste.id,
            UrunListeAdimi.urun_id == istek.urun_id
        )
    )

    if mevcut is not None:
        raise HTTPException(
            409, "Urun zaten bu listede."
        )

    db.add(UrunListeAdimi(
        liste_id=liste.id,
        urun_id=istek.urun_id
    ))

    db.commit()

    return liste_verisi(db, liste, sahibi=True)


@router.delete("/{liste_id}/urunler/{urun_id}")
def listeden_urun_sil(
    liste_id: int,
    urun_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = liste_bul(db, kullanici.id, liste_id)

    adim = db.scalar(
        select(UrunListeAdimi).where(
            UrunListeAdimi.liste_id == liste.id,
            UrunListeAdimi.urun_id == urun_id
        )
    )

    if adim is None:
        raise HTTPException(404, "Urun listede bulunamadi.")

    db.delete(adim)
    db.commit()

    return liste_verisi(db, liste, sahibi=True)


@router.post("/{liste_id}/paylas")
def liste_paylas(
    liste_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = liste_bul(db, kullanici.id, liste_id)

    if not liste.paylasim_aktif or not liste.paylasim_anahtari:
        liste.paylasim_anahtari = secrets.token_urlsafe(32)

    liste.paylasim_aktif = True

    db.commit()

    return liste_verisi(db, liste, sahibi=True)


@router.delete("/{liste_id}/paylas")
def paylasimi_kapat(
    liste_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    liste = liste_bul(db, kullanici.id, liste_id)

    liste.paylasim_aktif = False
    liste.paylasim_anahtari = None

    db.commit()

    return liste_verisi(db, liste, sahibi=True)


@router.post(
    "/paylasilan/{anahtar}/urunler/{urun_id}/kaydet",
    status_code=201
)
def paylasilan_urunu_kaydet(
    anahtar: str,
    urun_id: int,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    from src.urun_koleksiyonu import (
        premium_mu,
        urun_sayisi,
        urun_verisi,
        FREE_URUN_LIMITI
    )

    db.execute(
        select(Kullanici.id)
        .where(Kullanici.id == kullanici.id)
        .with_for_update()
    )

    liste = db.scalar(
        select(UrunListesi).where(
            UrunListesi.paylasim_anahtari == anahtar,
            UrunListesi.paylasim_aktif.is_(True)
        ).with_for_update()
    )

    if liste is None:
        raise HTTPException(
            404, "Paylasim bulunamadi veya iptal edildi."
        )

    adim = db.scalar(
        select(UrunListeAdimi).where(
            UrunListeAdimi.liste_id == liste.id,
            UrunListeAdimi.urun_id == urun_id
        )
    )

    if adim is None:
        raise HTTPException(
            404, "Urun paylasilan listede bulunamadi."
        )

    mevcut = db.scalar(
        select(KullaniciUrunu).where(
            KullaniciUrunu.kullanici_id == kullanici.id,
            KullaniciUrunu.urun_id == urun_id
        )
    )

    if mevcut is not None:
        raise HTTPException(
            409, "Bu urun zaten koleksiyonunuzda."
        )

    if not premium_mu(db, kullanici.id):
        if urun_sayisi(db, kullanici.id) >= FREE_URUN_LIMITI:
            raise HTTPException(
                403, "Ucretsiz urun limitiniz doldu."
            )

    kayit = KullaniciUrunu(
        kullanici_id=kullanici.id,
        urun_id=urun_id,
        favori=False,
        notlar=None
    )

    db.add(kayit)
    db.commit()
    db.refresh(kayit)

    return urun_verisi(
        kayit, db.get(Urun, urun_id)
    )


@router.post("/{liste_id}/urunler/toplu", status_code=201)
def listeye_toplu_urun_ekle(
    liste_id: int,
    istek: TopluListeUrunIstegi,
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    urun_idleri = istek.urun_idleri

    if any(i <= 0 for i in urun_idleri):
        raise HTTPException(400, "Gecersiz urun kimligi.")

    if len(set(urun_idleri)) != len(urun_idleri):
        raise HTTPException(400, "Tekrarlanan urun kimligi.")

    # Koleksiyon islemleriyle ayni kilit sirasi.
    db.execute(
        select(Kullanici.id)
        .where(Kullanici.id == kullanici.id)
        .with_for_update()
    )

    liste = liste_bul(db, kullanici.id, liste_id)

    sahip_olunanlar = set(db.scalars(
        select(KullaniciUrunu.urun_id).where(
            KullaniciUrunu.kullanici_id == kullanici.id,
            KullaniciUrunu.urun_id.in_(urun_idleri)
        )
    ).all())

    if sahip_olunanlar != set(urun_idleri):
        raise HTTPException(
            404,
            "Secilen urunlerden bazilari koleksiyonunuzda bulunmuyor."
        )

    mevcutlar = db.scalars(
        select(UrunListeAdimi.urun_id).where(
            UrunListeAdimi.liste_id == liste.id,
            UrunListeAdimi.urun_id.in_(urun_idleri)
        )
    ).all()

    if mevcutlar:
        raise HTTPException(
            409, "Secilen urunlerden bazilari zaten listede."
        )

    db.add_all([
        UrunListeAdimi(
            liste_id=liste.id,
            urun_id=urun_id
        )
        for urun_id in urun_idleri
    ])

    db.commit()

    return liste_verisi(db, liste, sahibi=True)

from math import isfinite

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.auth import aktif_kullanici
from src.database import get_db
from src.models import Kullanici, CiltAnalizi

router = APIRouter(
    prefix="/cilt-gelisimi",
    tags=["Cilt Gelisimi"]
)

BOLGELER = (
    "alin", "burun", "sol_yanak",
    "sag_yanak", "cene",
    "sol_goz_alti", "sag_goz_alti"
)

OLCUMLER = {
    "kizariklik": ("kizariklik_aday_orani", "%"),
    "sivilce": ("aday_sayisi", "aday"),
    "gozenek": ("aday_yogunlugu", "aday/10000 piksel"),
    "leke": ("leke_aday_orani", "%"),
    "doku": ("doku_puani", "puan"),
    "ince_cizgi": ("cizgi_aday_sayisi", "aday"),
    "morluk_gorunumu": ("renk_puani", "puan"),
    "golgelenme_gorunumu": ("golge_puani", "puan")
}

UYARI = (
    "Olcumler deneysel goruntu isleme sonuclaridir. "
    "Isik, kamera, mesafe ve yuz acisi sonuclari etkiler. "
    "Degisim tibbi iyilesme veya kotulesme anlamina gelmez."
)


def olcumleri_cikar(gorunum):
    sonuc = {}

    if not isinstance(gorunum, dict):
        return sonuc

    for bolge in BOLGELER:
        veri = gorunum.get(bolge)

        if not isinstance(veri, dict):
            continue

        goz_alti = bolge in (
            "sol_goz_alti", "sag_goz_alti"
        )

        for olcum, (alan, birim) in OLCUMLER.items():
            goz_olcumu = olcum in (
                "morluk_gorunumu",
                "golgelenme_gorunumu"
            )

            if goz_alti != goz_olcumu:
                continue

            detay = veri.get(olcum)

            if not isinstance(detay, dict):
                continue

            kaynak = veri if goz_alti else detay

            if kaynak.get("durum") != "tamamlandi":
                continue

            deger = detay.get(alan)
            yontem = kaynak.get("yontem")

            if (
                type(deger) not in (int, float)
                or not isfinite(deger)
                or deger < 0
                or not isinstance(yontem, str)
                or not yontem
            ):
                continue

            sonuc[(bolge, olcum)] = {
                "deger": deger,
                "birim": birim,
                "seviye": detay.get("seviye"),
                "yontem": yontem
            }

    return sonuc


def karsilastir(once, sonra):
    ilk = olcumleri_cikar(once)
    son = olcumleri_cikar(sonra)

    sonuc = []

    for bolge, olcum in sorted(ilk.keys() & son.keys()):
        a = ilk[(bolge, olcum)]
        b = son[(bolge, olcum)]

        if a["yontem"] != b["yontem"]:
            continue

        fark = round(b["deger"] - a["deger"], 2)

        sonuc.append({
            "bolge": bolge,
            "olcum": olcum,
            "birim": a["birim"],
            "once": a["deger"],
            "sonra": b["deger"],
            "once_seviye": a["seviye"],
            "sonra_seviye": b["seviye"],
            "fark": fark,
            "degisim": (
                "artis" if fark > 0
                else "azalis" if fark < 0
                else "degismedi"
            ),
            "yontem": a["yontem"]
        })

    return sonuc


@router.get("/karsilastir")
def analiz_karsilastir(
    ilk_id: int = Query(..., gt=0),
    son_id: int = Query(..., gt=0),
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    if ilk_id == son_id:
        raise HTTPException(
            400, "Iki farkli analiz seciniz."
        )

    kayitlar = db.scalars(
        select(CiltAnalizi).where(
            CiltAnalizi.kullanici_id == kullanici.id,
            CiltAnalizi.basarili.is_(True),
            CiltAnalizi.id.in_([ilk_id, son_id])
        )
    ).all()

    if len(kayitlar) != 2:
        raise HTTPException(
            404, "Analiz kayitlari bulunamadi."
        )

    ilk, son = sorted(
        kayitlar,
        key=lambda k: (k.analiz_tarihi, k.id)
    )

    if (
        not ilk.model_surumu
        or ilk.model_surumu != son.model_surumu
    ):
        raise HTTPException(
            409, "Model surumleri uyumlu degil."
        )

    olcumler = karsilastir(
        ilk.gorunum_sonucu,
        son.gorunum_sonucu
    )

    return {
        "ilk_id": ilk.id,
        "son_id": son.id,
        "ilk_tarih": ilk.analiz_tarihi,
        "son_tarih": son.analiz_tarihi,
        "model_surumu": ilk.model_surumu,
        "olcum_sayisi": len(olcumler),
        "olcumler": olcumler,
        "uyari": UYARI
    }


@router.get("/grafik")
def gelisim_grafigi(
    bolge: str,
    olcum: str,
    limit: int = Query(50, ge=1, le=100),
    kullanici: Kullanici = Depends(aktif_kullanici),
    db: Session = Depends(get_db)
):
    if bolge not in BOLGELER or olcum not in OLCUMLER:
        raise HTTPException(
            400, "Gecersiz bolge veya olcum."
        )

    kayitlar = db.scalars(
        select(CiltAnalizi)
        .where(
            CiltAnalizi.kullanici_id == kullanici.id,
            CiltAnalizi.basarili.is_(True)
        )
        .order_by(
            CiltAnalizi.analiz_tarihi.desc(),
            CiltAnalizi.id.desc()
        )
        .limit(limit)
    ).all()

    noktalar = []
    referans = None

    for kayit in kayitlar:
        veri = olcumleri_cikar(
            kayit.gorunum_sonucu
        ).get((bolge, olcum))

        if veri is None or not kayit.model_surumu:
            continue

        imza = (
            kayit.model_surumu,
            veri["yontem"]
        )

        if referans is None:
            referans = imza

        if imza != referans:
            continue

        noktalar.append({
            "id": kayit.id,
            "tarih": kayit.analiz_tarihi,
            "deger": veri["deger"],
            "seviye": veri["seviye"]
        })

    return {
        "bolge": bolge,
        "olcum": olcum,
        "birim": OLCUMLER[olcum][1],
        "model_surumu": referans[0] if referans else None,
        "yontem": referans[1] if referans else None,
        "noktalar": list(reversed(noktalar)),
        "uyari": UYARI
    }

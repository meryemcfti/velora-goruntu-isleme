import json

from pathlib import Path
from difflib import SequenceMatcher
from fastapi import APIRouter, Depends, Query

from src.auth import aktif_kullanici
from src.icerik_analizi import normalize

router = APIRouter(
    prefix="/inci",
    tags=["INCI Sozlugu"]
)

SOZLUK_YOLU = (
    Path(__file__).resolve().parents[1]
    / "data" / "icerikler.json"
)


def sozluk_yukle():
    return json.loads(
        SOZLUK_YOLU.read_text(encoding="utf-8")
    )


def icerik_ara(sorgu, limit=15):
    sorgu = normalize(sorgu)
    if not sorgu:
        return []

    sonuclar = []

    for inci, bilgi in sozluk_yukle().items():
        adlar = [
            normalize(inci),
            *[
                normalize(ad)
                for ad in bilgi.get("alternatif_adlar", [])
            ]
        ]

        skor = 0

        for ad in adlar:
            if sorgu == ad:
                puan = 100
            elif ad.startswith(sorgu):
                puan = 90
            elif sorgu in ad:
                puan = 80
            elif len(sorgu) >= 3:
                benzerlik = SequenceMatcher(
                    None, sorgu, ad
                ).ratio()

                puan = (
                    benzerlik * 70
                    if benzerlik >= 0.70 else 0
                )
            else:
                puan = 0

            skor = max(skor, puan)

        if skor > 0:
            sonuclar.append({
                "inci": inci,
                "skor": round(skor, 2)
            })

    sonuclar.sort(
        key=lambda x: (-x["skor"], x["inci"])
    )

    return sonuclar[:limit]


@router.get("/ara")
def inci_ara(
    q: str = Query(min_length=1, max_length=255),
    limit: int = Query(default=15, ge=1, le=50),
    kullanici=Depends(aktif_kullanici)
):
    sonuclar = icerik_ara(q, limit)

    return {
        "sorgu": q,
        "toplam": len(sonuclar),
        "sonuclar": sonuclar
    }


@router.get("/liste")
def inci_liste(
    kullanici=Depends(aktif_kullanici)
):
    adlar = sorted(sozluk_yukle().keys())

    return {
        "toplam": len(adlar),
        "icerikler": adlar
    }

from src.inci_havuzu import havuz_yukle, hizli_ara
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
    return havuz_yukle()


def icerik_ara(sorgu, limit=15):
    return hizli_ara(sorgu, limit)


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

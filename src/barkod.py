import re
import requests

from fastapi import APIRouter, Depends, HTTPException
from src.auth import aktif_kullanici

router = APIRouter(
    prefix="/urun",
    tags=["Barkod ve Urun Sorgulama"],
    dependencies=[Depends(aktif_kullanici)]
)

BASE_URL = "https://world.openbeautyfacts.org/api/v2/product"


def barkod_gecerli_mi(barkod: str) -> bool:
    if not re.fullmatch(r"[0-9]{8}|[0-9]{12,14}", barkod):
        return False

    if len(barkod) not in (8, 12, 13, 14):
        return False

    toplam = sum(
        int(rakam) * (3 if i % 2 == 0 else 1)
        for i, rakam in enumerate(reversed(barkod[:-1]))
    )

    return (10 - toplam % 10) % 10 == int(barkod[-1])


def kozmetik_kategorisi(kategoriler: list) -> str:
    etiketler = {
        str(k).lower().split(":")[-1]
        for k in kategoriler
    }

    gida = {
        "dairies", "fermented-foods", "desserts",
        "snacks", "beverages", "foods",
        "dairy-desserts", "fermented-milk-products"
    }

    kozmetik = {
        "cosmetics", "beauty-products",
        "skin-care", "skincare", "face-care",
        "body-care", "hair-care", "shampoos",
        "face-creams", "moisturizers", "make-up",
        "makeup", "sunscreens", "cleansers",
        "soaps", "deodorants", "perfumes",
        "personal-care", "toothpastes"
    }

    if etiketler & gida:
        return "kozmetik_degil"

    if etiketler & kozmetik:
        return "kozmetik"

    return "belirsiz"


def urun_sorgula(barkod: str) -> dict:
    barkod = barkod.strip()

    if not barkod_gecerli_mi(barkod):
        raise HTTPException(
            status_code=400,
            detail="Gecersiz urun barkodu."
        )

    try:
        yanit = requests.get(
            f"{BASE_URL}/{barkod}.json",
            params={
                "fields": (
                    "code,product_name,brands,"
                    "ingredients_text,ingredients_text_en,"
                    "ingredients_text_tr,categories,categories_tags"
                )
            },
            headers={
                "User-Agent": "Velora/1.0 (University Student Project)"
            },
            timeout=(5, 10)
        )

        if yanit.status_code == 404:
            veri = {"status": 0}
        else:
            yanit.raise_for_status()
            veri = yanit.json()

    except (requests.RequestException, ValueError):
        raise HTTPException(
            status_code=503,
            detail="Urun servisine su anda ulasilamiyor."
        )

    urun = veri.get("product") or {}

    bulundu = veri.get("status") == 1 and bool(urun)

    icerikler = (
        urun.get("ingredients_text_tr")
        or urun.get("ingredients_text_en")
        or urun.get("ingredients_text")
        or ""
    ).strip()

    kategoriler = urun.get("categories_tags") or []
    kategori_durumu = kozmetik_kategorisi(kategoriler)

    if kategori_durumu != "kozmetik":
        icerikler = ""

    return {
        "kategori_durumu": kategori_durumu,
        "kategoriler": kategoriler,
        "barkod": barkod,
        "bulundu": bulundu,
        "urun_adi": urun.get("product_name") or "",
        "marka": urun.get("brands") or "",
        "icerikler": icerikler,
        "icerik_var": bool(icerikler),
        "ocr_gerekli": not bool(icerikler),
        "kaynak": "Open Beauty Facts",
        "kaynak_url": (
            f"https://world.openbeautyfacts.org/product/{barkod}"
            if bulundu else ""
        ),
        "uyari": (
            "Icerik listesini urun ambalajindan dogrulayiniz."
            if icerikler else
            "Icerik etiketi fotografini kullanarak OCR yapabilirsiniz."
        )
    }


@router.get("/barkod/{barkod}")
def barkod_endpoint(barkod: str):
    return urun_sorgula(barkod)


from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from src.database import SessionLocal
from src.models import KozmetikKatalogu, Urun, KullaniciUrunu, Kullanici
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
        .strip().replace(" ", "-").replace("_", "-")
        for k in kategoriler
    }

    gida = {
        "dairies", "fermented-foods", "desserts",
        "snacks", "beverages", "foods",
        "dairy-desserts", "fermented-milk-products",
        "plant-based-foods-and-beverages",
        "plant-based-foods", "fats",
        "dietary-supplements", "food-supplements",
        "medicine", "medicines", "drugs"
    }

    kozmetik = {
        "serums", "face-serums", "facial-serums",
        "eye-creams", "eye-care", "lipsticks",
        "mascaras", "foundations", "concealers",
        "eyeliners", "nail-polishes", "nail-care",
        "micellar-waters", "make-up-removers",
        "face-cleansers", "facial-cleansers",
        "hair-masks", "hair-oils", "hair-serums",
        "face-toners", "toners", "foot-creams",
        "cleansing-milks", "cleansing-gels",
        "exfoliants", "body-lotions", "body-butters",
        "hand-soaps", "liquid-soaps",

        "serums", "face-serums", "facial-serums",
        "eye-creams", "eye-care", "lipsticks",
        "mascaras", "foundations", "concealers",
        "eyeliners", "nail-polishes", "nail-care",
        "micellar-waters", "make-up-removers",
        "face-cleansers", "facial-cleansers",
        "hair-masks", "hair-oils", "hair-serums",
        "face-toners", "toners", "foot-creams",
        "cleansing-milks", "cleansing-gels",
        "exfoliants", "body-lotions", "body-butters",
        "hand-soaps", "liquid-soaps",

        "cosmetics", "cosmetic-products",
        "beauty-products", "skin-care", "skincare",
        "face-care", "body-care", "hair-care",
        "shampoos", "shampoo", "face-creams",
        "moisturizers", "make-up", "makeup",
        "sunscreens", "sunscreen", "cleansers",
        "soaps", "deodorants", "perfumes",
        "personal-care", "toothpastes", "toothpaste",
        "shower-gels", "showers-and-baths",
        "suncare", "in-sun-protections",
        "facial-creams", "body-creams",
        "hand-creams", "hair-conditioners",
        "lip-balms", "mouthwash", "body-milks",
        "face-masks", "anti-aging-face-care-products",
        "body-oils", "hair-dyes", "hair-gel",
        "aftershaves", "anti-wrinkles-creams",
        "day-creams", "body-wash", "lip-cosmetics",
        "bubble-baths", "hair-sprays", "face-lotions",
        "body-scrubs", "hair-removal",
        "coiffants", "cremes-douche",
        "cremes-hydratantes", "dentifrices",
        "cuidados-com-a-pele",
        "cuidados-com-os-cabelos",
        "geles-de-ducha-normales",
        "كريمات-مرطبة"
    }

    if etiketler & gida:
        return "kozmetik_degil"

    if etiketler & kozmetik:
        return "kozmetik"

    return "belirsiz"


def harici_urun_sorgula(barkod: str) -> dict:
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


def yerel_urun_sorgula(barkod: str):
    with SessionLocal() as db:
        p = db.scalar(
            select(KozmetikKatalogu).where(
                KozmetikKatalogu.barkod == barkod
            )
        )

        if p is None:
            return None

        etiketli = (
            kozmetik_kategorisi(p.kategoriler or [])
            == "kozmetik"
        )

        icerikler = (p.icerikler or "").strip()

        return {
            "kategori_durumu": (
                "kozmetik" if etiketli else "belirsiz"
            ),
            "kategoriler": p.kategoriler or [],
            "barkod": barkod,
            "bulundu": True,
            "urun_adi": p.urun_adi,
            "marka": p.marka or "",
            "icerikler": icerikler if etiketli else "",
            "icerik_var": bool(icerikler) and etiketli,
            "ocr_gerekli": not etiketli or not icerikler,
            "kaynak": p.kaynak,
            "kaynak_url": p.kaynak_url or "",
            "yerel_katalog": True,
            "dogrulama_gerekli": True,
            "uyari": (
                "Icerik listesini urun ambalajindan dogrulayiniz."
                if etiketli else
                "Urun isimden siniflandirildi. Ambalajdan OCR yapiniz."
            )
        }


def kisisel_urun_sorgula(barkod: str, kullanici_id: int):
    with SessionLocal() as db:
        p = db.scalar(
            select(Urun)
            .join(
                KullaniciUrunu,
                KullaniciUrunu.urun_id == Urun.id
            )
            .where(
                Urun.barkod == barkod,
                KullaniciUrunu.kullanici_id == kullanici_id
            )
        )

        if p is None:
            return None

        icerikler = (p.icerikler or "").strip()

        return {
            "kategori_durumu": "kozmetik",
            "kategoriler": [],
            "barkod": barkod,
            "bulundu": True,
            "urun_adi": p.urun_adi,
            "marka": p.marka or "",
            "icerikler": icerikler,
            "icerik_var": bool(icerikler),
            "ocr_gerekli": not bool(icerikler),
            "kaynak": "Kisisel urun koleksiyonu",
            "kaynak_url": "",
            "yerel_katalog": False,
            "kisisel_kayit": True,
            "dogrulama_gerekli": True,
            "uyari": (
                "Daha once kaydettiginiz urun. "
                "Icerikleri ambalajdan dogrulayiniz."
            )
        }


def urun_sorgula(barkod: str, kullanici_id: int | None = None) -> dict:
    barkod = barkod.strip()

    if not barkod_gecerli_mi(barkod):
        raise HTTPException(
            status_code=400,
            detail="Gecersiz urun barkodu."
        )

    kisisel = (
        kisisel_urun_sorgula(barkod, kullanici_id)
        if kullanici_id is not None else None
    )

    if kisisel and kisisel["icerik_var"]:
        return kisisel

    yerel = yerel_urun_sorgula(barkod) or kisisel

    if yerel and yerel["icerik_var"]:
        return yerel

    try:
        sonuc = harici_urun_sorgula(barkod)
    except HTTPException as e:
        if e.status_code == 503 and yerel:
            return yerel
        raise

    sonuc["yerel_katalog"] = False
    sonuc["dogrulama_gerekli"] = True

    if (
        sonuc.get("bulundu")
        and sonuc.get("icerik_var")
        and sonuc.get("kategori_durumu") == "kozmetik"
        and sonuc.get("urun_adi")
    ):
        with SessionLocal() as db:
            degerler = {
                "barkod": barkod,
                "urun_adi": sonuc["urun_adi"][:255],
                "marka": sonuc["marka"][:150] or None,
                "kategori": "Diger kozmetik",
                "kategoriler": sonuc["kategoriler"],
                "icerikler": sonuc["icerikler"],
                "kaynak": "Open Beauty Facts",
                "kaynak_url": sonuc["kaynak_url"]
            }

            sorgu = insert(KozmetikKatalogu).values(
                **degerler
            )

            sorgu = sorgu.on_conflict_do_update(
                index_elements=["barkod"],
                set_={
                    k: v for k, v in degerler.items()
                    if k != "barkod"
                }
            )

            db.execute(sorgu)
            db.commit()

    elif yerel and not sonuc.get("bulundu"):
        return yerel

    return sonuc


@router.get("/barkod/{barkod}")
def barkod_endpoint(
    barkod: str,
    kullanici: Kullanici = Depends(aktif_kullanici)
):
    return urun_sorgula(barkod, kullanici.id)

import csv
import gzip
import re
import unicodedata
from collections import Counter
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from src.database import SessionLocal
from src.models import KozmetikKatalogu
from src.barkod import barkod_gecerli_mi, kozmetik_kategorisi

csv.field_size_limit(10_000_000)

MARKALAR = """
Beaulis|Bee Beauty|Benri|Eklips|Life in|Wet n Wild|Gratis|
Isana|Alterra|Sun Ozon|Rival de Loop|Babydream|Rossmann|
Watsons|Pure Beauty|Naturals by Watsons|Superdrug|
Golden Rose|Flormar|Pastel|Note|Maybelline|Essence|Catrice|
L'Oreal|The Purest Solutions|Sinoz|Maruderm|Garnier|Nivea|
Neutrogena|Simple|Urban Care|Elidor|Elseve|Pantene|Dove|
Gliss|Dalan|Arko|Rexona|Emotion|Privacy|Fa|COSRX|
Beauty of Joseon|Missha|Anua|SKIN1004|Some By Mi|
Revolution|Bepanthol|Solante|La Roche-Posay|CeraVe|
Bioderma|Vichy|Avene|The Ordinary|Eucerin
"""

def norm(s):
    s = unicodedata.normalize("NFKD", s.casefold())
    return re.sub(r"[^a-z0-9]+", "", s)

hedefler = {
    norm(m.strip()): m.strip()
    for m in MARKALAR.split("|") if m.strip()
}

EK_KATEGORILER = {
    "serums": "Cilt bakimi",
    "face-serums": "Yuz bakimi",
    "facial-serums": "Yuz bakimi",
    "eye-creams": "Goz cevresi bakimi",
    "eye-care": "Goz cevresi bakimi",
    "lipsticks": "Makyaj",
    "mascaras": "Makyaj",
    "foundations": "Makyaj",
    "concealers": "Makyaj",
    "eyeliners": "Makyaj",
    "nail-polishes": "Tirnak bakimi",
    "nail-care": "Tirnak bakimi",
    "micellar-waters": "Temizleyici",
    "make-up-removers": "Temizleyici",
    "face-cleansers": "Temizleyici",
    "facial-cleansers": "Temizleyici",
    "hair-masks": "Sac bakimi",
    "hair-oils": "Sac bakimi",
    "hair-serums": "Sac bakimi",
    "face-toners": "Yuz bakimi",
    "toners": "Yuz bakimi",
    "foot-creams": "Ayak bakimi",
    "cleansing-milks": "Temizleyici",
    "cleansing-gels": "Temizleyici",
    "exfoliants": "Cilt bakimi",
    "body-lotions": "Vucut bakimi",
    "body-butters": "Vucut bakimi",
    "hand-soaps": "Sabun",
    "liquid-soaps": "Sabun"
}

sayac = Counter()
marka_sayaci = Counter()

with SessionLocal() as db:
    mevcut = set(
        db.scalars(select(KozmetikKatalogu.barkod)).all()
    )

    with gzip.open(
        "/tmp/velora_veri/kozmetik.csv.gz",
        "rt", encoding="utf-8-sig"
    ) as f:
        for r in csv.DictReader(f, delimiter="\t"):
            barkod = (r.get("code") or "").strip()

            if barkod in mevcut:
                continue

            if not barkod_gecerli_mi(barkod):
                continue

            marka = (
                r.get("brands_en")
                or r.get("brands_tags")
                or r.get("brand_owner")
                or ""
            )

            eslesen = {
                hedefler[norm(m)]
                for m in re.split(r"[,;]", marka)
                if norm(m) in hedefler
            }

            if not eslesen:
                continue

            ad = (r.get("product_name") or "").strip()
            icerik = (r.get("ingredients_text") or "").strip()

            if not ad or not icerik:
                sayac["eksik_bilgi"] += 1
                continue

            kategoriler = [
                k.strip()
                for k in (r.get("categories_tags") or "").split(",")
                if k.strip()
            ]

            durum = kozmetik_kategorisi(kategoriler)

            if durum == "kozmetik_degil":
                sayac["kozmetik_degil"] += 1
                continue

            etiketler = {
                k.lower().split(":")[-1]
                .strip().replace(" ", "-")
                for k in kategoriler
            }

            kategori = next(
                (
                    v for k, v in EK_KATEGORILER.items()
                    if k in etiketler
                ),
                None
            )

            if not kategori:
                sayac["belirsiz"] += 1
                continue

            sorgu = insert(KozmetikKatalogu).values(
                barkod=barkod,
                urun_adi=ad[:255],
                marka=marka[:150],
                kategori=kategori,
                kategoriler=kategoriler,
                icerikler=icerik,
                kaynak="Open Beauty Facts",
                kaynak_url=(
                    "https://world.openbeautyfacts.org/product/"
                    + barkod
                )
            ).on_conflict_do_nothing(
                index_elements=["barkod"]
            ).returning(KozmetikKatalogu.id)

            if db.execute(sorgu).scalar_one_or_none() is not None:
                mevcut.add(barkod)
                sayac["eklenen"] += 1

                for m in eslesen:
                    marka_sayaci[m] += 1

    db.commit()

    toplam = db.scalar(
        select(func.count()).select_from(KozmetikKatalogu)
    )

print("\n===== AKTARIM RAPORU =====")
for k, v in sayac.items():
    print(k, ":", v)

print("\n===== MARKA KAZANIMLARI =====")
for k, v in marka_sayaci.most_common():
    print(k, ":", v)

print("\nTOPLAM KATALOG:", toplam)

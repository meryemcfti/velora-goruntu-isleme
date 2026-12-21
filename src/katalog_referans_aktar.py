import csv
import gzip
import re
import unicodedata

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
    norm(m.strip())
    for m in MARKALAR.split("|")
    if m.strip()
}

eklenen = 0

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
            ad = (r.get("product_name") or "").strip()
            icerik = (r.get("ingredients_text") or "").strip()

            if barkod in mevcut:
                continue

            if not barkod_gecerli_mi(barkod):
                continue

            if not ad or icerik:
                continue

            marka = (
                r.get("brands_en")
                or r.get("brands_tags")
                or r.get("brand_owner")
                or ""
            ).strip()

            if not hedefler.intersection(
                norm(m) for m in re.split(r"[,;]", marka)
            ):
                continue

            kategoriler = [
                k.strip()
                for k in (r.get("categories_tags") or "").split(",")
                if k.strip()
            ]

            if kozmetik_kategorisi(kategoriler) != "kozmetik":
                continue

            sorgu = insert(KozmetikKatalogu).values(
                barkod=barkod,
                urun_adi=ad[:255],
                marka=marka[:150],
                kategori="Diger kozmetik",
                kategoriler=kategoriler,
                icerikler="",
                kaynak="Open Beauty Facts - barkod referansi",
                kaynak_url=(
                    "https://world.openbeautyfacts.org/product/"
                    + barkod
                )
            ).on_conflict_do_nothing(
                index_elements=["barkod"]
            ).returning(KozmetikKatalogu.id)

            if db.execute(sorgu).scalar_one_or_none() is not None:
                mevcut.add(barkod)
                eklenen += 1

    db.commit()

    toplam = db.scalar(
        select(func.count()).select_from(KozmetikKatalogu)
    )

    referans = db.scalar(
        select(func.count()).select_from(
            KozmetikKatalogu
        ).where(KozmetikKatalogu.icerikler == "")
    )

print("\n===== SONUC =====")
print("Yeni barkod referansi:", eklenen)
print("Iceriksiz referans:", referans)
print("Icerik bilgisi bulunan:", toplam - referans)
print("TOPLAM KATALOG:", toplam)

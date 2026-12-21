import csv
import gzip
import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from src.database import SessionLocal
from src.models import KozmetikKatalogu
from src.barkod import barkod_gecerli_mi, kozmetik_kategorisi

csv.field_size_limit(10_000_000)

dosya = Path(
    sys.argv[1] if len(sys.argv) > 1
    else "/tmp/velora_veri/kozmetik.csv.gz"
)

KATEGORILER = {
    "deodorants": "Deodorant",
    "sunscreens": "Gunes koruyucu",
    "moisturizers": "Nemlendirici",
    "face-creams": "Yuz kremi",
    "cleansers": "Temizleyici",
    "make-up": "Makyaj",
    "makeup": "Makyaj",
    "shampoos": "Sampuan",
    "hair-care": "Sac bakimi",
    "body-care": "Vucut bakimi",
    "face-care": "Yuz bakimi",
    "perfumes": "Parfum",
    "soaps": "Sabun",
    "toothpastes": "Agiz bakimi",
    "skin-care": "Cilt bakimi",
    "skincare": "Cilt bakimi"
}

sayac = Counter()
paket = []


def paket_kaydet(db, kayitlar):
    if not kayitlar:
        return

    sorgu = insert(KozmetikKatalogu).values(
        kayitlar
    ).on_conflict_do_nothing(
        index_elements=["barkod"]
    ).returning(KozmetikKatalogu.id)

    eklenen = len(db.execute(sorgu).scalars().all())
    db.commit()

    sayac["eklenen"] += eklenen
    sayac["tekrar"] += len(kayitlar) - eklenen


with SessionLocal() as db:
    onceki = db.scalar(
        select(func.count()).select_from(KozmetikKatalogu)
    )

    print("Aktarim oncesi:", onceki)

    with gzip.open(
        dosya, "rt", encoding="utf-8-sig"
    ) as f:
        okuyucu = csv.DictReader(f, delimiter="\t")

        for row in okuyucu:
            sayac["incelenen"] += 1

            barkod = (row.get("code") or "").strip()
            ad = (row.get("product_name") or "").strip()
            icerik = (row.get("ingredients_text") or "").strip()

            if not ad or not icerik:
                sayac["eksik_bilgi"] += 1
                continue

            if not barkod_gecerli_mi(barkod):
                sayac["gecersiz_barkod"] += 1
                continue

            kategoriler = [
                k.strip()
                for k in (row.get("categories_tags") or "").split(",")
                if k.strip()
            ]

            durum = kozmetik_kategorisi(kategoriler)

            if durum != "kozmetik":
                sayac[durum] += 1
                continue

            etiketler = {
                k.lower().split(":")[-1]
                for k in kategoriler
            }

            kategori = next(
                (
                    deger
                    for anahtar, deger in KATEGORILER.items()
                    if anahtar in etiketler
                ),
                "Diger kozmetik"
            )

            marka = (
                row.get("brands_en")
                or row.get("brands_tags")
                or row.get("brand_owner")
                or ""
            ).strip()

            paket.append({
                "barkod": barkod,
                "urun_adi": ad[:255],
                "marka": marka[:150] or None,
                "kategori": kategori,
                "kategoriler": kategoriler,
                "icerikler": icerik,
                "kaynak": "Open Beauty Facts",
                "kaynak_url": (
                    "https://world.openbeautyfacts.org/product/"
                    + barkod
                )
            })

            if len(paket) >= 500:
                paket_kaydet(db, paket)
                paket.clear()

                print(
                    "Incelenen:", sayac["incelenen"],
                    "| Eklenen:", sayac["eklenen"],
                    flush=True
                )

        paket_kaydet(db, paket)

    sonraki = db.scalar(
        select(func.count()).select_from(KozmetikKatalogu)
    )

    print("\n===== AKTARIM RAPORU =====")

    for k, v in sayac.items():
        print(k, ":", v)

    print("Onceki katalog:", onceki)
    print("Guncel katalog:", sonraki)
    print("Net artis:", sonraki - onceki)

    print("\n===== KATEGORI DAGILIMI =====")

    for kategori, sayi in db.execute(
        select(
            KozmetikKatalogu.kategori,
            func.count()
        ).group_by(
            KozmetikKatalogu.kategori
        ).order_by(func.count().desc())
    ):
        print(kategori, ":", sayi)

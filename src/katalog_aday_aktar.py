import csv
import gzip
import re

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from src.database import SessionLocal
from src.models import KozmetikKatalogu
from src.barkod import barkod_gecerli_mi

csv.field_size_limit(10_000_000)

KURALLAR = {
    "Gunes koruyucu": r"\b(sunscreen|sunblock|spf\s*\d+|sun cream|güneş kremi|creme solaire)\b",
    "Deodorant": r"\b(deodorant|antiperspirant|déodorant|desodorante)\b",
    "Sampuan": r"\b(shampoo|shampooing|şampuan|champú)\b",
    "Nemlendirici": r"\b(moisturizer|moisturiser|moisturizing cream|nemlendirici|crème hydratante)\b",
    "Yuz bakimi": r"\b(face cream|facial cream|face serum|facial serum|eye cream|face mask|yüz kremi)\b",
    "Makyaj": r"\b(foundation|mascara|lipstick|concealer|eyeliner|fondöten|ruj|blush)\b",
    "Vucut bakimi": r"\b(body butter|body lotion|body cream|body scrub|body oil)\b",
    "Sac bakimi": r"\b(hair conditioner|conditioner|hair mask|hair serum|hair spray)\b",
    "Temizleyici": r"\b(facial cleanser|face wash|micellar water|cleansing balm|cleansing oil)\b",
    "Agiz bakimi": r"\b(toothpaste|toothpowder|mouthwash|diş macunu)\b",
    "Dus ve banyo": r"\b(shower gel|body wash|bubble bath)\b",
    "El bakimi": r"\b(hand cream|hand lotion|el kremi)\b",
    "Dudak bakimi": r"\b(lip balm|lip care)\b",
    "Sabun": r"\b(soap|savon|sabun)\b"
}

ENGEL = re.compile(
    r"\b(detergent|dishwashing|laundry|supplement|"
    r"medicine|tablet|capsules?|food|candle|"
    r"brush|accessory|empty|refill bottle|"
    r"pet|dog|cat|veterinary|disinfectant)\b",
    re.I
)

eklenen = 0
paket = []

def kaydet(db, paket):
    if not paket:
        return 0

    sorgu = insert(KozmetikKatalogu).values(
        paket
    ).on_conflict_do_nothing(
        index_elements=["barkod"]
    ).returning(KozmetikKatalogu.id)

    sayi = len(db.execute(sorgu).scalars().all())
    db.commit()
    return sayi


with SessionLocal() as db:
    with gzip.open(
        "/tmp/velora_veri/kozmetik.csv.gz",
        "rt", encoding="utf-8-sig"
    ) as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if (r.get("categories_tags") or "").strip():
                continue

            barkod = (r.get("code") or "").strip()
            ad = (r.get("product_name") or "").strip()
            icerik = (r.get("ingredients_text") or "").strip()

            if not barkod_gecerli_mi(barkod):
                continue

            if not ad or len(icerik) < 15 or ENGEL.search(ad):
                continue

            kategori = next(
                (
                    k for k, regex in KURALLAR.items()
                    if re.search(regex, ad, re.I)
                ),
                None
            )

            if not kategori:
                continue

            marka = (
                r.get("brands_en")
                or r.get("brands_tags")
                or r.get("brand_owner")
                or ""
            ).strip()

            paket.append({
                "barkod": barkod,
                "urun_adi": ad[:255],
                "marka": marka[:150] or None,
                "kategori": kategori,
                "kategoriler": [],
                "icerikler": icerik,
                "kaynak": "Open Beauty Facts - isimden siniflandirma",
                "kaynak_url": (
                    "https://world.openbeautyfacts.org/product/"
                    + barkod
                )
            })

            if len(paket) >= 500:
                eklenen += kaydet(db, paket)
                paket.clear()
                print("Eklenen:", eklenen, flush=True)

        eklenen += kaydet(db, paket)

    toplam = db.scalar(
        select(func.count()).select_from(KozmetikKatalogu)
    )

    aday = db.scalar(
        select(func.count()).select_from(
            KozmetikKatalogu
        ).where(
            KozmetikKatalogu.kaynak ==
            "Open Beauty Facts - isimden siniflandirma"
        )
    )

    print("\n===== SONUC =====")
    print("Yeni eklenen:", eklenen)
    print("Isimden siniflandirilan:", aday)
    print("Kategori etiketli:", toplam - aday)
    print("TOPLAM KATALOG:", toplam)

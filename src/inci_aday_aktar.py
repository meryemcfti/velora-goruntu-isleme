import csv
import gzip
import json
import re
import unicodedata
from pathlib import Path
from collections import Counter

from sqlalchemy import select
from src.database import SessionLocal
from src.models import KozmetikKatalogu

csv.field_size_limit(10_000_000)

def norm(s):
    s = unicodedata.normalize("NFKC", s)
    return " ".join(s.upper().split())

with open("data/icerikler.json", encoding="utf-8") as f:
    mevcut = json.load(f)

bilinen = set()

for ad, bilgi in mevcut.items():
    bilinen.add(norm(ad))

    for alternatif in bilgi.get("alternatif_adlar", []):
        bilinen.add(norm(alternatif))

ENGELLER = {
    "ALLERGENIC FRAGRANCES",
    "FRAGRANCES",
    "SILICONES",
    "MINERALS",
    "COLORANTS",
    "NATURAL EXTRACTS",
    "EXTRACTS",
    "PRESERVATIVES",
    "SURFACTANTS",
    "VITAMINS",
    "OILS",
    "ALCOHOLS",
    "PROTEINS",
    "ACIDS",
    "SODIUM",
    "POTASSIUM",
    "UNKNOWN",
    "INGREDIENTS",
    "OTHER INGREDIENTS",
    "AND",
    "OR",
    "MAY CONTAIN",
    "ACTIVE INGREDIENTS",
    "INACTIVE INGREDIENTS"
}

with SessionLocal() as db:
    barkodlar = set(
        db.scalars(
            select(KozmetikKatalogu.barkod).where(
                KozmetikKatalogu.icerikler != ""
            )
        ).all()
    )

sayac = Counter()
kaynak_etiketleri = {}

with gzip.open(
    "/tmp/velora_veri/kozmetik.csv.gz",
    "rt", encoding="utf-8-sig"
) as f:
    for r in csv.DictReader(f, delimiter="\t"):
        if (r.get("code") or "").strip() not in barkodlar:
            continue

        urun_etiketleri = set()

        for etiket in (
            r.get("ingredients_tags") or ""
        ).split(","):
            etiket = etiket.strip()

            if not etiket.startswith("en:"):
                continue

            ad = norm(
                etiket[3:].replace("-", " ")
            )

            if ad in ENGELLER or ad in bilinen:
                continue

            if not 3 <= len(ad) <= 100:
                continue

            if re.fullmatch(r"E\s*\d+[A-Z]?", ad):
                continue

            if not re.fullmatch(
                r"[A-Z0-9 /().,+]+", ad
            ):
                continue

            if not re.search(r"[A-Z]", ad):
                continue

            if len(ad.split()) > 12:
                continue

            urun_etiketleri.add(ad)
            kaynak_etiketleri.setdefault(ad, etiket)

        sayac.update(urun_etiketleri)

adaylar = {}

for ad, adet in sayac.most_common():
    if adet < 3:
        continue

    adaylar[ad] = {
        "durum": "kaynakta_gozlemlendi",
        "inci_dogrulandi": False,
        "islev": None,
        "kaynak": "Open Beauty Facts",
        "kaynak_etiketi": kaynak_etiketleri[ad],
        "urun_sayisi": adet,
        "alternatif_adlar": []
    }

p = Path("data/inci_adaylari.json")

p.write_text(
    json.dumps(
        adaylar,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

print("===== INCI RAPORU =====")
print("Korunan mevcut sozluk:", len(mevcut))
print("Incelenen katalog barkodu:", len(barkodlar))
print("Yeni icerik adayi:", len(adaylar))
print("Toplam sozluk havuzu:", len(mevcut) + len(adaylar))
print("Dosya:", p)
print("Dosya boyutu:", p.stat().st_size, "bayt")

print("\n===== ILK 30 ADAY =====")
for ad, bilgi in list(adaylar.items())[:30]:
    print(ad, ":", bilgi["urun_sayisi"])

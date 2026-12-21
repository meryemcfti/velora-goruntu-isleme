import json
import unicodedata

from pathlib import Path
from functools import lru_cache
from rapidfuzz import process, fuzz

DATA = Path(__file__).resolve().parents[1] / "data"

def normalize(ad):
    return " ".join(
        unicodedata.normalize(
            "NFKC", str(ad)
        ).upper().split()
    )

@lru_cache(maxsize=1)
def havuz_yukle():
    mevcut = json.loads(
        (DATA / "icerikler.json").read_text(
            encoding="utf-8"
        )
    )

    aday_yolu = DATA / "inci_adaylari.json"
    adaylar = (
        json.loads(aday_yolu.read_text(encoding="utf-8"))
        if aday_yolu.is_file() else {}
    )

    sonuc = {
        ad: {
            **bilgi,
            "sozluk_turu": "mevcut_kaynakli"
        }
        for ad, bilgi in mevcut.items()
    }

    for ad, bilgi in adaylar.items():
        if ad not in sonuc:
            sonuc[ad] = {
                **bilgi,
                "sozluk_turu": "icerik_adayi"
            }

    return sonuc

@lru_cache(maxsize=1)
def ad_indeksi():
    indeks = {}

    for inci, bilgi in havuz_yukle().items():
        indeks[normalize(inci)] = inci

        for ad in bilgi.get("alternatif_adlar", []):
            indeks.setdefault(normalize(ad), inci)

    return indeks

def hizli_ara(sorgu, limit=15):
    sorgu = normalize(sorgu)

    if not sorgu:
        return []

    indeks = ad_indeksi()
    havuz = havuz_yukle()
    puanlar = {}

    for ad, inci in indeks.items():
        if ad == sorgu:
            puan = 100
        elif ad.startswith(sorgu):
            puan = 90
        elif sorgu in ad:
            puan = 80
        else:
            continue

        puanlar[inci] = max(
            puanlar.get(inci, 0), puan
        )

    if len(sorgu) >= 3 and len(puanlar) < limit:
        eslesmeler = process.extract(
            sorgu,
            list(indeks),
            scorer=fuzz.ratio,
            score_cutoff=75,
            limit=limit * 3
        )

        for ad, puan, _ in eslesmeler:
            inci = indeks[ad]

            puanlar[inci] = max(
                puanlar.get(inci, 0),
                puan * 0.70
            )

    sirali = sorted(
        puanlar.items(),
        key=lambda x: (
            -x[1],
            havuz[x[0]]["sozluk_turu"] == "icerik_adayi",
            x[0]
        )
    )

    return [
        {
            "inci": inci,
            "skor": round(puan, 2),
            "sozluk_turu": havuz[inci]["sozluk_turu"],
            "dogrulama_gerekli": (
                havuz[inci]["sozluk_turu"] == "icerik_adayi"
            )
        }
        for inci, puan in sirali[:limit]
    ]

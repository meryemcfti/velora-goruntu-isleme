from rapidfuzz import process, fuzz
from src.inci_havuzu import havuz_yukle
import re
import json
import unicodedata
from pathlib import Path
from difflib import SequenceMatcher
from functools import lru_cache


def norm(metin):
    metin = unicodedata.normalize("NFKD", metin.casefold())
    metin = "".join(
        c for c in metin
        if not unicodedata.combining(c)
    ).replace("ı", "i")
    return " ".join(re.findall(r"[a-z0-9]+", metin))


BASLIK = re.compile(
    r"\b(?:ingredients?|ingredientes|ingredienti|"
    r"i[cç][iıİ]ndek[iıİ]ler|i[cç]er[iıİ]kler|"
    r"[iıİ][gğ][iıİ]ndek[iıİ]ler|"
    r"keindekiler|kindekiler)\b\s*[:,.]?",
    re.IGNORECASE
)

BITIS = re.compile(
    r"\b(?:directions(?: for use)?|how to use|"
    r"warnings?|caution|precautions?|"
    r"kullan[ıi]m(?: talimat[ıi])?|uyar[ıi]lar|"
    r"sorumlu\s+ki[sş][iıİ]|responsible\s+person|"
    r"manufactured by|distributed by|"
    r"made in|[uü]retici|ithalat[cç][ıi]|"
    r"www\.|https?://|"
    r"tel\s*:|telefon\s*:|"
    r"batch no|lot no|"
    r"nas[ıi]l\s+kullan[ıi]l[ıi]r|"
    r"di[sş]lerinizi|"
    r"agda\s+bantlari\s+kullanimi|"
    r"(?:re|7r\s+)?sponsible\s+person|"
    r"daha\s+fazla\s+bilgi\s+i[cç]in|"
    r"son kullanma tarihi)\b",
    re.IGNORECASE
)


@lru_cache(maxsize=1)
def sozluk():
    yol = Path(__file__).resolve().parents[1] / "data/icerikler.json"
    veri = json.loads(yol.read_text(encoding="utf-8"))
    adlar = {}

    for inci, bilgi in veri.items():
        adlar[norm(inci)] = inci
        for alternatif in bilgi.get("alternatif_adlar", []):
            adlar[norm(alternatif)] = inci

    return adlar


@lru_cache(maxsize=1)
def genis_sozluk():
    adlar = dict(sozluk())

    for inci, bilgi in havuz_yukle().items():
        adlar.setdefault(norm(inci), inci)

        for alternatif in bilgi.get("alternatif_adlar", []):
            adlar.setdefault(norm(alternatif), inci)

    return adlar


def icerik_parcalari(metin):
    sonuc = []
    parca = []
    derinlik = 0

    for c in metin:
        if c == "(":
            derinlik += 1
        elif c == ")":
            derinlik = max(0, derinlik - 1)

        if c in ",;•·" and derinlik == 0:
            sonuc.append("".join(parca))
            parca = []
        else:
            parca.append(c)

    sonuc.append("".join(parca))
    return sonuc


def temizle(metin):
    ham = metin
    baslik = BASLIK.search(metin)

    if baslik:
        metin = metin[baslik.end():]
        metin = metin.lstrip(" /:.-")
        while True:
            ikinci = BASLIK.match(metin)
            if not ikinci:
                break
            metin = metin[ikinci.end():].lstrip(" /:.-")


    bitis = BITIS.search(metin)

    if bitis:
        metin = metin[:bitis.start()]

    satirlar = []

    for satir in metin.splitlines():
        satir = satir.strip()

        if not satir:
            continue

        if re.search(r"\S+@\S+\.\S+", satir):
            continue

        if re.fullmatch(r"[\d\s+\-().]{8,}", satir):
            continue

        if re.fullmatch(
            r"\d+(?:[.,]\d+)?\s*(ml|g|gr|oz)",
            satir, re.IGNORECASE
        ):
            continue

        satirlar.append(satir)

    metin = " ".join(satirlar)

    metin = re.sub(
        r"\bC[I1l]\s*[-:]?\s*(\d{5})\b",
        r"CI \1", metin, flags=re.IGNORECASE
    )

    adlar = sozluk()
    genis_adlar = genis_sozluk()
    icerikler = []
    oneriler = []
    taninan = 0

    for parca in icerik_parcalari(metin):
        parca = parca.strip(" \t.:;•*†‡")

        if not parca or not re.search(r"[A-Za-z]", parca):
            continue

        anahtar = norm(parca)
        if anahtar in adlar:
            taninan += 1

        elif anahtar in genis_adlar:
            oneriler.append({
                "okunan": parca,
                "oneri": genis_adlar[anahtar],
                "benzerlik": 1.0,
                "dogrulama_gerekli": True
            })

        elif len(anahtar) >= 5:
            aday = process.extractOne(
                anahtar,
                [
                    k for k in genis_adlar
                    if abs(len(k) - len(anahtar)) <= 4
                ],
                scorer=fuzz.ratio,
                score_cutoff=84
            )

            if aday:
                eslesen, puan, _ = aday

                oneriler.append({
                    "okunan": parca,
                    "oneri": genis_adlar[eslesen],
                    "benzerlik": round(puan / 100, 3),
                    "dogrulama_gerekli": True
                })

        icerikler.append(parca)

    return {
        "ham_metin": ham,
        "metin": ", ".join(icerikler),
        "icerikler": icerikler,
        "taninan": taninan,
        "taninmayan": len(icerikler) - taninan,
        "baslik_bulundu": bool(baslik),
        "bitis_bulundu": bool(bitis),
        "duzeltme_onerileri": oneriler,
        "onay_gerekli": True
    }

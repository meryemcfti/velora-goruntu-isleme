from src.islev_cevirisi import islev_turkcelestir
from src.inci_havuzu import hizli_ara, havuz_yukle

import json
import re
import unicodedata

from pathlib import Path
from difflib import get_close_matches


def normalize(ad):
    ad = unicodedata.normalize("NFKC", ad)
    return " ".join(ad.upper().split())


def icerikleri_ayir(metin):

    metin = re.sub(
        r"^\s*(INGREDIENTS|ICINDEKILER|İÇİNDEKİLER|INCI)\s*:\s*",
        "", metin,
        flags=re.IGNORECASE
    )

    metin = " ".join(metin.split())

    icerikler = []
    parca = ""
    derinlik = 0

    for i, karakter in enumerate(metin):

        if karakter == "(":
            derinlik += 1

        elif karakter == ")":
            derinlik -= 1

            if derinlik < 0:
                raise ValueError("Parantezleri kontrol ediniz.")

        tire = (
            karakter in "-–—"
            and i > 0
            and i < len(metin) - 1
            and metin[i - 1].isspace()
            and metin[i + 1].isspace()
        )

        if derinlik == 0 and (
            karakter in ",;•·" or tire
        ):
            if parca.strip():
                icerikler.append(parca.strip())

            parca = ""

        else:
            parca += karakter

    if derinlik != 0:
        raise ValueError("Parantezleri kontrol ediniz.")

    if parca.strip():
        icerikler.append(parca.strip())

    return icerikler


def icerik_analiz(metin, onaylandi=False):

    if not onaylandi:
        return {
            "basarili": False,
            "mesaj": "Icerik listesini once dogrulayiniz."
        }

    if not isinstance(metin, str) or not metin.strip():
        return {
            "basarili": False,
            "mesaj": "Gecersiz icerik listesi."
        }

    yol = (
        Path(__file__).resolve().parents[1]
        / "data" / "icerikler.json"
    )

    veritabani = json.loads(
        yol.read_text(encoding="utf-8")
    )

    eslestirme = {}

    for inci, bilgi in veritabani.items():

        eslestirme[normalize(inci)] = inci

        for alternatif in bilgi["alternatif_adlar"]:
            eslestirme[normalize(alternatif)] = inci

    try:
        liste = icerikleri_ayir(metin)

    except ValueError as hata:
        return {
            "basarili": False,
            "mesaj": str(hata)
        }

    if not liste:
        return {
            "basarili": False,
            "mesaj": "Icerik bulunamadi."
        }

    sonuclar = []

    for ad in liste:

        anahtar = normalize(ad)

        if anahtar in eslestirme:

            inci = eslestirme[anahtar]

            sonuclar.append({
                "okunan_ad": ad,
                "inci": inci,
                "durum": "tanindi",
                "islev": islev_turkcelestir(veritabani[inci]["islev"]),
                "islev_orijinal": veritabani[inci]["islev"],
                "kaynak": veritabani[inci]["kaynak"]
            })

        else:

            eslesmeler = hizli_ara(anahtar, 3)

            oneriler = [
                x["inci"]
                for x in eslesmeler
                if x["skor"] >= 58.8
            ]

            aday_bilgi = havuz_yukle().get(anahtar, {})

            sonuclar.append({
                "okunan_ad": ad,
                "durum": "dogrulama_gerekli",
                "oneriler": oneriler,
                "kaynakta_gozlemlendi": (
                    aday_bilgi.get("sozluk_turu")
                    == "icerik_adayi"
                ),
                "inci_dogrulandi": False
            })

    taninan = sum(
        s["durum"] == "tanindi" for s in sonuclar
    )

    return {
        "basarili": True,
        "toplam_icerik": len(liste),
        "taninan": taninan,
        "taninmayan": len(liste) - taninan,
        "sonuclar": sonuclar,
        "uyari": "Bu analiz urun guvenligi degerlendirmesi degildir."
    }

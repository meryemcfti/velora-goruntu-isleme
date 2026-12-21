
import cv2
import numpy as np
import pytesseract
import json
import re
import unicodedata

from pathlib import Path
from difflib import SequenceMatcher


def normalize(metin):
    metin = metin.casefold().replace("ı", "i")
    metin = unicodedata.normalize("NFKD", metin)
    metin = "".join(
        c for c in metin
        if not unicodedata.combining(c)
    )
    return " ".join(re.findall(r"[a-z0-9]+", metin))


def icerik_bolgesi_tespit(goruntu):
    if goruntu is None or goruntu.size == 0:
        return None

    h, w = goruntu.shape[:2]

    oran = min(1.0, 3000 / max(h, w))

    kucuk = cv2.resize(
        goruntu,
        None,
        fx=oran,
        fy=oran,
        interpolation=cv2.INTER_AREA
    )

    gri = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    gri = clahe.apply(gri)

    veri = pytesseract.image_to_data(
        gri,
        lang="eng",
        config="--psm 11",
        output_type=pytesseract.Output.DICT,
        timeout=25
    )

    db_yolu = (
        Path(__file__).resolve().parents[1]
        / "data" / "icerikler.json"
    )

    db = json.loads(db_yolu.read_text(encoding="utf-8"))

    terimler = {
        normalize(ad) for ad in db
        if len(normalize(ad)) >= 4
    }

    satirlar = {}

    for i, kelime in enumerate(veri["text"]):

        if not kelime.strip():
            continue

        anahtar = (
            veri["block_num"][i],
            veri["par_num"][i],
            veri["line_num"][i]
        )

        x = veri["left"][i]
        y = veri["top"][i]
        ww = veri["width"][i]
        hh = veri["height"][i]

        satirlar.setdefault(anahtar, []).append(
            (kelime, x, y, x + ww, y + hh)
        )

    adaylar = []
    basliklar = ["ingredients", "icindekiler", "ingredientes", "ingredienti"]

    for kelimeler in satirlar.values():

        metin = normalize(
            " ".join(k[0] for k in kelimeler)
        )

        eslesen = {
            t for t in terimler
            if f" {t} " in f" {metin} "
        }

        baslik = any(
            SequenceMatcher(None, k, b).ratio() >= 0.78
            for k in metin.split()
            for b in basliklar
            if len(k) >= 7
        )

        adaylar.append({
            "kutu": (
                min(k[1] for k in kelimeler),
                min(k[2] for k in kelimeler),
                max(k[3] for k in kelimeler),
                max(k[4] for k in kelimeler)
            ),
            "eslesen": eslesen,
            "baslik": baslik
        })

    isaretler = [
        a for a in adaylar
        if a["eslesen"] or a["baslik"]
    ]

    if not isaretler:
        return None

    eslesmeler = set().union(
        *(a["eslesen"] for a in isaretler)
    )

    if len(eslesmeler) < 2 and not any(
        a["baslik"] for a in isaretler
    ):
        return None

    kutular = [a["kutu"] for a in isaretler]

    satir_h = np.median([
        k[3] - k[1] for k in kutular
    ])

    kh, kw = gri.shape[:2]

    pay_x = max(int(kw * 0.06), int(satir_h * 2))
    pay_y = int(satir_h * 3)

    x1 = max(0, min(k[0] for k in kutular) - pay_x)
    y1 = max(0, min(k[1] for k in kutular) - pay_y)
    x2 = min(kw, max(k[2] for k in kutular) + pay_x)
    y2 = min(kh, max(k[3] for k in kutular) + pay_y)

    return (
        int(x1 * w / kw),
        int(y1 * h / kh),
        int(x2 * w / kw),
        int(y2 * h / kh)
    )


def satirlari_oku_v2(gri):

    veri = pytesseract.image_to_data(
        gri,
        lang="eng",
        config="--psm 6",
        output_type=pytesseract.Output.DICT,
        timeout=20
    )

    gruplar = {}

    for i, kelime in enumerate(veri["text"]):

        if not kelime.strip():
            continue

        anahtar = (
            veri["block_num"][i],
            veri["par_num"][i],
            veri["line_num"][i]
        )

        x = veri["left"][i]
        y = veri["top"][i]
        w = veri["width"][i]
        h = veri["height"][i]

        gruplar.setdefault(anahtar, []).append(
            (kelime, x, y, x+w, y+h)
        )

    satirlar = []

    for grup in gruplar.values():

        satirlar.append({
            "metin": " ".join(k[0] for k in grup),
            "kutu": (
                min(k[1] for k in grup),
                min(k[2] for k in grup),
                max(k[3] for k in grup),
                max(k[4] for k in grup)
            )
        })

    return sorted(satirlar, key=lambda s: s["kutu"][1])


def icerik_bolgesi_tespit_v2(goruntu):

    ilk_roi = icerik_bolgesi_tespit(goruntu)

    if ilk_roi is None:
        return None

    h, w = goruntu.shape[:2]
    x1, y1, x2, y2 = ilk_roi

    genislik = x2 - x1
    yukseklik = y2 - y1

    sol = max(0, x1 - int(genislik * 0.15))
    sag = min(w, x2 + int(genislik * 0.08))
    ust = max(0, y1 - int(yukseklik * 0.15))
    alt = min(h, y2 + int(yukseklik * 0.75))

    kirpma = goruntu[ust:alt, sol:sag]

    gri = cv2.cvtColor(kirpma, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    ).apply(gri)

    yumusak = cv2.GaussianBlur(clahe, (0, 0), 1.2)
    keskin = cv2.addWeighted(clahe, 1.5, yumusak, -0.5, 0)

    db_yolu = (
        Path(__file__).resolve().parents[1]
        / "data" / "icerikler.json"
    )

    terimler = {
        normalize(k)
        for k in json.loads(
            db_yolu.read_text(encoding="utf-8")
        )
        if len(normalize(k)) >= 4
    }

    basliklar = [
        "icindekiler",
        "ingredients",
        "ingredientes",
        "ingredienti"
    ]

    adaylar = []

    for img in [clahe, keskin]:

        try:
            satirlar = satirlari_oku_v2(img)
        except RuntimeError:
            continue

        for i, satir in enumerate(satirlar):

            kelimeler = normalize(
                satir["metin"]
            ).split()[:4]

            baslik_skoru = max(
                (
                    SequenceMatcher(None, k, b).ratio()
                    for k in kelimeler
                    for b in basliklar
                    if len(k) >= 7
                ),
                default=0
            )

            if baslik_skoru < 0.72:
                continue

            devam = satirlar[i:i+5]

            satir_h = np.median([
                s["kutu"][3] - s["kutu"][1]
                for s in devam
            ])

            secilen = [satir]

            for sonraki in satirlar[i+1:]:

                onceki = secilen[-1]["kutu"]
                kutu = sonraki["kutu"]

                bosluk = kutu[1] - onceki[3]

                if bosluk > max(8, satir_h * 0.95):
                    break

                metin = normalize(sonraki["metin"])

                if not metin:
                    break

                if not re.search(r"[a-z]{3}", metin):
                    break

                if metin.startswith((
                    "kullanim", "warning", "directions",
                    "uyarilar", "tuketici", "batch"
                )):
                    break

                secilen.append(sonraki)

            birlesik = " ".join(
                normalize(s["metin"]) for s in secilen
            )

            eslesenler = {
                t for t in terimler
                if f" {t} " in f" {birlesik} "
            }

            if len(eslesenler) < 2:
                continue

            kutular = [s["kutu"] for s in secilen]

            pay = max(5, int(satir_h * 0.6))

            roi = (
                max(0, sol + min(k[0] for k in kutular) - pay),
                max(0, ust + min(k[1] for k in kutular) - pay),
                min(w, sol + max(k[2] for k in kutular) + pay),
                min(h, ust + max(k[3] for k in kutular) + pay)
            )

            skor = baslik_skoru + 0.05 * len(eslesenler)

            adaylar.append((skor, roi))

    if not adaylar:
        return None

    return max(adaylar, key=lambda a: a[0])[1]


def normalize_v3(metin):
    metin = metin.casefold().replace("ı", "i")
    metin = unicodedata.normalize("NFKD", metin)

    metin = "".join(
        k for k in metin
        if not unicodedata.combining(k)
    )

    return " ".join(re.findall(r"[a-z0-9]+", metin))


def icerik_bolgesi_tespit_v3(goruntu):

    ilk_roi = icerik_bolgesi_tespit(goruntu)

    if ilk_roi is None:
        return None

    h, w = goruntu.shape[:2]
    x1, y1, x2, y2 = ilk_roi

    gw = x2 - x1
    gh = y2 - y1

    sol = max(0, x1 - int(gw * 0.15))
    sag = min(w, x2 + int(gw * 0.08))
    ust = max(0, y1 - int(gh * 0.15))
    alt = min(h, y2 + int(gh * 0.75))

    kirpma = goruntu[ust:alt, sol:sag]

    gri = cv2.cvtColor(kirpma, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    ).apply(gri)

    keskin = cv2.addWeighted(
        clahe,
        1.5,
        cv2.GaussianBlur(clahe, (0, 0), 1.2),
        -0.5,
        0
    )

    db_yolu = (
        Path(__file__).resolve().parents[1]
        / "data" / "icerikler.json"
    )

    db = json.loads(db_yolu.read_text(encoding="utf-8"))

    terimler = {
        normalize_v3(k) for k in db
        if len(normalize_v3(k)) >= 4
    }

    diller = pytesseract.get_languages()
    dil = "tur+eng" if "tur" in diller else "eng"

    isaretler = []

    for dil_ayar, psm in [(dil, 11), ("eng", 6)]:

        try:
            veri = pytesseract.image_to_data(
                keskin,
                lang=dil_ayar,
                config=f"--psm {psm}",
                output_type=pytesseract.Output.DICT,
                timeout=20
            )
        except RuntimeError:
            continue

        satirlar = {}

        for i, kelime in enumerate(veri["text"]):

            if not kelime.strip():
                continue

            anahtar = (
                veri["block_num"][i],
                veri["par_num"][i],
                veri["line_num"][i]
            )

            x = veri["left"][i]
            y = veri["top"][i]
            ww = veri["width"][i]
            hh = veri["height"][i]

            satirlar.setdefault(anahtar, []).append(
                (kelime, x, y, x+ww, y+hh)
            )

        for grup in satirlar.values():

            metin = normalize_v3(
                " ".join(k[0] for k in grup)
            )

            eslesen = {
                t for t in terimler
                if f" {t} " in f" {metin} "
            }

            baslik = any(
                SequenceMatcher(None, k, b).ratio() >= 0.80
                for k in metin.split()[:4]
                for b in ["icindekiler", "ingredients"]
                if len(k) >= 7
            )

            if eslesen or baslik:

                isaretler.append({
                    "kutu": (
                        min(k[1] for k in grup),
                        min(k[2] for k in grup),
                        max(k[3] for k in grup),
                        max(k[4] for k in grup)
                    ),
                    "eslesen": eslesen,
                    "baslik": baslik
                })

    if not isaretler:
        return ilk_roi

    satir_h = float(np.median([
        a["kutu"][3] - a["kutu"][1]
        for a in isaretler
    ]))

    isaretler.sort(key=lambda a: a["kutu"][1])

    kumeler = []

    for a in isaretler:

        if (
            not kumeler
            or a["kutu"][1] -
            kumeler[-1][-1]["kutu"][3] > 4 * satir_h
        ):
            kumeler.append([a])
        else:
            kumeler[-1].append(a)

    adaylar = []

    for kume in kumeler:

        eslesen = set().union(
            *(a["eslesen"] for a in kume)
        )

        if len(eslesen) < 2 and not any(
            a["baslik"] for a in kume
        ):
            continue

        basliklar = [
            a for a in kume if a["baslik"]
        ]

        kutular = [a["kutu"] for a in kume]

        baslangic = min(k[1] for k in kutular)

        if basliklar:
            baslangic = min(a["kutu"][1] for a in basliklar)

        pay_x = int(max(3 * satir_h, 0.12 * gw))
        pay_y = int(satir_h * 0.65)
        alt_pay = int(satir_h * 3)

        roi = (
            max(sol, sol + min(k[0] for k in kutular) - pay_x),
            max(ust, ust + baslangic - pay_y),
            min(sag, sol + max(k[2] for k in kutular) + pay_x),
            min(alt, ust + max(k[3] for k in kutular) + alt_pay)
        )

        skor = len(eslesen) + 3 * bool(basliklar)
        adaylar.append((skor, roi))

    if not adaylar:
        return ilk_roi

    return max(adaylar, key=lambda a: a[0])[1]

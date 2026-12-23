import re
import numpy as np

from rapidfuzz import process, fuzz
from src.inci_ai import model_yukle, ozellikler
from src.ocr_temizleme import norm, sozluk, genis_sozluk


def otomatik_duzelt(metin):
    sorgu = norm(metin)
    adlar = sozluk()

    sonuc = {
        "orijinal": metin,
        "sonuc": metin,
        "degisti": False
    }

    if (
        len(sorgu) < 5
        or sorgu in genis_sozluk()
        or re.match(r"^ci\s*\d", sorgu) is not None
    ):
        return sonuc

    adaylar = process.extract(
        sorgu,
        list(adlar),
        scorer=fuzz.ratio,
        score_cutoff=85,
        limit=10
    )

    if not adaylar:
        return sonuc

    X = np.array([
        ozellikler(sorgu, a[0])
        for a in adaylar
    ])

    model = model_yukle()
    if model is None:
        return sonuc
    skorlar = model.predict_proba(X)[:, 1]

    sirali = sorted(
        zip(adaylar, skorlar),
        key=lambda x: -x[1]
    )

    aday, skor = sirali[0]
    hedef = adlar[aday[0]]

    ikinci = max(
        (
            float(p)
            for a, p in sirali[1:]
            if adlar[a[0]] != hedef
        ),
        default=0.0
    )

    fark = float(skor) - ikinci

    sonuc.update({
        "aday": hedef,
        "model_skoru": round(float(skor), 4),
        "skor_farki": round(fark, 4)
    })

    if (
        skor >= 0.95
        and fark >= 0.20
        and re.findall(r"\d+(?:[.,-]\d+)*", metin)
        == re.findall(r"\d+(?:[.,-]\d+)*", hedef)
        and re.match(r"^ci\s*\d", norm(hedef)) is None
    ):
        sonuc["sonuc"] = hedef
        sonuc["degisti"] = True

    return sonuc

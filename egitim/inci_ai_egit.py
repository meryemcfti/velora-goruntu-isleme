import sys
import json
import random
import time

from pathlib import Path

import numpy as np
import joblib

from rapidfuzz import fuzz, process
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from src.ocr_temizleme import sozluk
from src.inci_ai import ozellikler

baslangic = time.perf_counter()
rng = random.Random(42)

adlar = sorted(
    a for a in sozluk()
    if len(a) >= 5
)

rng.shuffle(adlar)

secim = adlar[:6000]
sinir = int(len(secim) * 0.8)

egitim = secim[:sinir]
test = secim[sinir:]

assert not set(egitim) & set(test)

arama_havuzu = sorted(sozluk())

karisimlar = {
    "o": "0",
    "0": "o",
    "l": "1",
    "i": "l",
    "s": "5",
    "b": "8",
    "m": "rn",
    "n": "ri"
}


def hata_uret(ad):
    s = ad

    for _ in range(rng.choice([1, 1, 2])):
        i = rng.randrange(len(s))
        tur = rng.randrange(5)

        if tur == 0:
            s = s[:i] + s[i+1:]

        elif tur == 1:
            s = s[:i] + karisimlar.get(
                s[i], rng.choice("abcdefghijklmnopqrstuvwxyz")
            ) + s[i+1:]

        elif tur == 2:
            s = s[:i] + s[i] + s[i:]

        elif tur == 3 and i < len(s)-1:
            s = s[:i] + s[i+1] + s[i] + s[i+2:]

        else:
            s = s[:i] + " " + s[i:]

    return s.strip()


def veri_uret(kaynaklar):
    X, y, sorgular = [], [], []

    for no, dogru in enumerate(kaynaklar, 1):
        sorgu = hata_uret(dogru)

        if sorgu == dogru or sorgu in sozluk():
            continue

        adaylar = process.extract(
            sorgu,
            arama_havuzu,
            scorer=fuzz.ratio,
            score_cutoff=70,
            limit=10
        )

        isimler = [a[0] for a in adaylar]

        if not isimler:
            continue

        for aday in isimler:
            X.append(ozellikler(sorgu, aday))
            y.append(int(
                sozluk()[aday] == sozluk()[dogru]
            ))

        sorgular.append((sorgu, dogru, isimler))

        if no % 1000 == 0:
            print(
                "ISLENEN:", no,
                "/", len(kaynaklar),
                flush=True
            )

    return np.array(X), np.array(y), sorgular


print("SOZLUK:", len(arama_havuzu))
print("EGITIM KAYNAKLARI:", len(egitim))
print("TEST KAYNAKLARI:", len(test))

Xt, yt, _ = veri_uret(egitim)
Xv, yv, sorgular = veri_uret(test)

assert len(np.unique(yt)) == 2
assert len(np.unique(yv)) == 2

model = RandomForestClassifier(
    n_estimators=120,
    max_depth=12,
    min_samples_leaf=3,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)

model.fit(Xt, yt)

print("\n=== ADAY SINIFLANDIRMA ===")
print(classification_report(
    yv,
    model.predict(Xv),
    zero_division=0
))

klasik_dogru = 0
ai_dogru = 0
ai_kabul = 0
ai_kabul_dogru = 0
adayda_var = 0

for sorgu, dogru, adaylar in sorgular:
    hedef = sozluk()[dogru]

    adayda_var += int(any(
        sozluk()[a] == hedef for a in adaylar
    ))

    klasik_dogru += int(
        sozluk()[adaylar[0]] == hedef
    )

    p = model.predict_proba(np.array([
        ozellikler(sorgu, a)
        for a in adaylar
    ]))[:, 1]

    i = int(p.argmax())
    dogru_mu = sozluk()[adaylar[i]] == hedef

    ai_dogru += int(dogru_mu)

    if p[i] >= 0.65:
        ai_kabul += 1
        ai_kabul_dogru += int(dogru_mu)

n = len(sorgular)
assert n > 0

rapor = {
    "egitim_aday_cifti": len(Xt),
    "test_aday_cifti": len(Xv),
    "test_sorgusu": n,
    "aday_kapsami": adayda_var / n,
    "klasik_top1": klasik_dogru / n,
    "ai_top1": ai_dogru / n,
    "ai_oneri_kapsami": ai_kabul / n,
    "ai_oneri_dogrulugu": (
        ai_kabul_dogru / max(ai_kabul, 1)
    ),
    "sure_saniye": round(
        time.perf_counter() - baslangic, 2
    ),
    "veri_turu": "Sentetik OCR hatalari"
}

joblib.dump(
    model,
    "models/inci_ai_v1.joblib"
)

Path("models/inci_ai_v1_sonuclari.json").write_text(
    json.dumps(rapor, indent=2)
)

print("\n=== VELORA INCI AI SONUCLARI ===")
print(json.dumps(rapor, indent=2))
print("INCI AI EGITIMI TAMAMLANDI")

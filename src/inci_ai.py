import numpy as np
import joblib

from pathlib import Path
from functools import lru_cache
from rapidfuzz import fuzz, process
from rapidfuzz.distance import Levenshtein, JaroWinkler

MODEL_YOLU = (
    Path(__file__).resolve().parents[1]
    / "models/inci_ai_v1.joblib"
)


def ozellikler(sorgu, aday):
    a = sorgu.lower()
    b = aday.lower()

    return [
        fuzz.ratio(a, b) / 100,
        fuzz.WRatio(a, b) / 100,
        fuzz.token_sort_ratio(a, b) / 100,
        Levenshtein.normalized_similarity(a, b),
        JaroWinkler.normalized_similarity(a, b),
        abs(len(a) - len(b)),
        min(len(a), len(b)) / max(len(a), len(b), 1),
        float(a[:3] == b[:3]),
        float(a[-3:] == b[-3:]),
        float(a.split()[0] == b.split()[0])
        if a.split() and b.split() else 0,
        float(
            "".join(c for c in a if c.isdigit())
            ==
            "".join(c for c in b if c.isdigit())
        )
    ]


@lru_cache(maxsize=1)
def model_yukle():
    if not MODEL_YOLU.is_file():
        return None
    return joblib.load(MODEL_YOLU)


def akilli_aday(sorgu, adlar):
    adaylar = process.extract(
        sorgu,
        adlar,
        scorer=fuzz.ratio,
        score_cutoff=70,
        limit=10
    )

    if not adaylar:
        return None

    X = np.array([
        ozellikler(sorgu, a[0])
        for a in adaylar
    ])

    model = model_yukle()
    if model is None:
        return None
    skorlar = model.predict_proba(X)[:, 1]

    i = int(np.argmax(skorlar))

    if skorlar[i] < 0.65:
        return None

    return {
        "aday": adaylar[i][0],
        "benzerlik": float(adaylar[i][1] / 100),
        "model_skoru": float(skorlar[i]),
        "model": "Velora INCI AI V1",
        "dogrulama_gerekli": True
    }

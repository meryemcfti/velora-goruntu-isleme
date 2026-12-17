import numpy as np
from .goruntu_kalitesi import kalite_olc


def goruntu_dogrula(goruntu):

    if (
        not isinstance(goruntu, np.ndarray)
        or goruntu.size == 0
        or goruntu.ndim != 3
        or goruntu.shape[2] != 3
        or goruntu.dtype != np.uint8
    ):
        return {
            "uygun": False,
            "hatalar": ["Gecersiz goruntu."],
            "uyarilar": [],
            "olcumler": None
        }

    if min(goruntu.shape[:2]) < 128:
        return {
            "uygun": False,
            "hatalar": ["Goruntu cozunurlugu yetersiz."],
            "uyarilar": [],
            "olcumler": None
        }

    olcumler = kalite_olc(goruntu)

    hatalar = []
    uyarilar = []

    if olcumler["parlaklik"] < 45:
        hatalar.append("Goruntu cok karanlik.")

    if olcumler["parlaklik"] > 225:
        hatalar.append("Goruntu cok aydinlik.")

    if olcumler["standart_sapma"] < 8:
        uyarilar.append("Goruntu kontrasti dusuk.")

    if olcumler["keskinlik"] < 20:
        hatalar.append("Goruntu bulanik veya ayrintisiz.")

    return {
        "uygun": len(hatalar) == 0,
        "hatalar": hatalar,
        "uyarilar": uyarilar,
        "olcumler": olcumler
    }

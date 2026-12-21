
import joblib
from .ann_tahmin import ann_model_yukle
import numpy as np

from pathlib import Path
from functools import lru_cache

from .ozellik_cikarimi import ozellik_cikar
from .goruntu_dogrulama import goruntu_dogrula


@lru_cache(maxsize=1)
def model_yukle():

    model_yolu = (
        Path(__file__).resolve().parents[1]
        / "models"
        / "goruntu_kalitesi_rf_v2.joblib"
    )

    return joblib.load(model_yolu)


def kalite_siniflandir(goruntu):

    if (
        not isinstance(goruntu, np.ndarray)
        or goruntu.size == 0
        or goruntu.ndim != 3
        or goruntu.shape[2] != 3
        or goruntu.dtype != np.uint8
        or min(goruntu.shape[:2]) < 128
    ):

        return {
            "uygun": False,
            "durum": "gecersiz",
            "etiket": None,
            "model_skoru": None,
            "mesaj": "Gecersiz veya dusuk cozunurluklu fotograf."
        }

    kontrol = goruntu_dogrula(goruntu)

    ozellikler = ozellik_cikar(goruntu)

    model = ann_model_yukle()

    olasiliklar = model.predict_proba(
        [list(ozellikler.values())]
    )[0]

    indeks = int(np.argmax(olasiliklar))

    etiket = str(model.classes_[indeks])
    skor = float(olasiliklar[indeks])

    mesajlar = {
        "normal": "Fotograf analiz icin uygun.",
        "bulanik": "Daha net bir fotograf cekiniz.",
        "karanlik": "Daha aydinlik bir ortamda fotograf cekiniz.",
        "asiri_aydinlik": "Asiri isiktan kacininiz."
    }

    hatalar = list(kontrol["hatalar"])

    if etiket != "normal":
        hatalar.append(mesajlar[etiket])

    if skor < 0.60:
        hatalar.append(
            "Goruntu kalitesi belirsiz. Fotograf tekrar cekilmeli."
        )

    uygun = bool(kontrol["uygun"]) and not hatalar

    return {
        "uygun": uygun,
        "durum": "uygun" if uygun else "tekrar_cek",
        "etiket": etiket,
        "model_skoru": skor,
        "kalite_modeli": "Velora ANN V3",
        "ozellikler": ozellikler,
        "olcumler": kontrol["olcumler"],
        "uyarilar": kontrol["uyarilar"],
        "mesaj": (
            mesajlar["normal"]
            if uygun
            else " ".join(hatalar)
        )
    }

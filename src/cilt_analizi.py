
import cv2
import numpy as np

from .yuz_tespiti import yuz_kirp
from .kalite_siniflandirma import kalite_siniflandir


def bolge_olc(bolge):

    gri = cv2.cvtColor(bolge, cv2.COLOR_BGR2GRAY)
    lab = cv2.cvtColor(bolge, cv2.COLOR_BGR2LAB)

    yumusak = cv2.GaussianBlur(gri, (5, 5), 0)

    doku = np.abs(
        gri.astype(np.float32)
        - yumusak.astype(np.float32)
    )

    return {
        "parlaklik": float(np.mean(gri)),
        "parlaklik_std": float(np.std(gri)),
        "renk_a_ort": float(np.mean(lab[:, :, 1])),
        "goruntu_detayi": float(np.mean(doku))
    }


def yuz_gorunum_olc(yuz):

    h, w = yuz.shape[:2]

    sol_yanak = yuz[
        int(h * 0.50):int(h * 0.69),
        int(w * 0.14):int(w * 0.36)
    ]

    sag_yanak = yuz[
        int(h * 0.50):int(h * 0.69),
        int(w * 0.64):int(w * 0.86)
    ]

    sol = bolge_olc(sol_yanak)
    sag = bolge_olc(sag_yanak)

    return {
        "sol_yanak": sol,
        "sag_yanak": sag,
        "isik_farki": abs(
            sol["parlaklik"] - sag["parlaklik"]
        )
    }


def cilt_analiz(goruntu):

    kalite = kalite_siniflandir(goruntu)

    if not kalite["uygun"]:

        return {
            "basarili": False,
            "mesaj": kalite["mesaj"],
            "kalite": kalite
        }

    yuz, mesaj = yuz_kirp(goruntu)

    if yuz is None:

        return {
            "basarili": False,
            "mesaj": mesaj
        }

    if min(yuz.shape[:2]) < 80:

        return {
            "basarili": False,
            "mesaj": "Yuz bolgesi kucuk. Kameraya yaklasiniz."
        }

    gorunum = yuz_gorunum_olc(yuz)

    return {
        "basarili": True,
        "mesaj": "Gorsel inceleme tamamlandi.",
        "kalite": kalite,
        "gorunum": gorunum,
        "uyari": "Bu sonuc tibbi tani niteliginde degildir."
    }

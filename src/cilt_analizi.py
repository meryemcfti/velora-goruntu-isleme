import cv2
import numpy as np

from .yuz_tespiti import yuz_tespit_detayli
from .yuz_bolgeleri import yuz_bolgelerini_cikar
from .yuz_haritasi import yuz_haritasi_cikar
from .yuz_maskeleri import yuz_maskelerini_cikar
from .kalite_siniflandirma import kalite_siniflandir

from .cilt_gorunumu import (
    kizariklik_analiz,
    sivilce_analiz,
    gozenek_analiz,
    goz_alti_analiz,
    leke_analiz,
    doku_analiz,
    ince_cizgi_analiz
)


def cilt_analiz(goruntu):

    kalite = kalite_siniflandir(goruntu)

    if not kalite["uygun"]:
        return {
            "basarili": False,
            "mesaj": kalite["mesaj"],
            "kalite": kalite
        }

    yuzler = yuz_tespit_detayli(goruntu)

    if len(yuzler) != 1:
        return {
            "basarili": False,
            "mesaj": (
                "Yüz tespit edilemedi."
                if not yuzler else
                "Tek kişilik fotoğraf kullanınız."
            )
        }

    try:
        hizali, _ = yuz_bolgelerini_cikar(
            goruntu, yuzler[0]
        )
    except ValueError as hata:
        return {
            "basarili": False,
            "mesaj": str(hata)
        }

    haritalar = yuz_haritasi_cikar(hizali)

    if len(haritalar) != 1:
        return {
            "basarili": False,
            "mesaj": "Yüz haritası oluşturulamadı."
        }

    try:
        bolgeler = yuz_maskelerini_cikar(
            hizali, haritalar[0]
        )
    except ValueError as hata:
        return {
            "basarili": False,
            "mesaj": str(hata)
        }

    gerekli = ("sol_yanak", "sag_yanak")

    if not all(ad in bolgeler for ad in gerekli):
        return {
            "basarili": False,
            "mesaj": "Yanak bölgeleri belirlenemedi."
        }

    lab = cv2.cvtColor(
        hizali, cv2.COLOR_BGR2LAB
    )

    referans = np.concatenate([
        lab[:, :, 1][bolgeler[ad]["maske"] > 0]
        for ad in gerekli
    ])

    referans_a = float(np.median(referans))

    gorunum = {}

    for ad, bilgi in bolgeler.items():

        maske = bilgi["maske"]

        if ad in ("sol_goz_alti", "sag_goz_alti"):

            yanak = (
                "sol_yanak"
                if ad == "sol_goz_alti"
                else "sag_yanak"
            )

            gorunum[ad] = goz_alti_analiz(
                hizali,
                maske,
                bolgeler[yanak]["maske"]
            )

            continue

        sonuc = {
            "kizariklik": kizariklik_analiz(
                hizali, maske, referans_a
            ),
            "sivilce": sivilce_analiz(
                hizali, maske
            ),
            "leke": leke_analiz(
                hizali, maske
            ),
            "doku": doku_analiz(
                hizali, maske
            )
        }

        if ad in (
            "burun", "sol_yanak",
            "sag_yanak", "alin"
        ):
            sonuc["gozenek"] = gozenek_analiz(
                hizali, maske
            )

        if ad in (
            "alin", "sol_yanak", "sag_yanak"
        ):
            sonuc["ince_cizgi"] = ince_cizgi_analiz(
                hizali, maske
            )

        gorunum[ad] = sonuc

    beklenen = [
        "alin", "burun", "cene",
        "sol_yanak", "sag_yanak",
        "sol_goz_alti", "sag_goz_alti"
    ]

    eksik = [
        ad for ad in beklenen
        if ad not in gorunum
    ]

    return {
        "basarili": True,
        "mesaj": "Cilt görünümü analizi tamamlandı.",
        "yontem": "bolgesel_cilt_analizi_v2",
        "kalite": kalite,
        "bolge_sayisi": len(gorunum),
        "eksik_bolgeler": eksik,
        "gorunum": gorunum,
        "uyari": (
            "Sonuçlar deneysel görüntü işleme "
            "algoritmalarına dayanır. "
            "Tıbbi teşhis niteliğinde değildir."
        )
    }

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



def aday_koordinatlarini_duzelt(sonuc, sx, sy):
    for aday in sonuc.get("adaylar", []):
        for anahtar in ("x", "genislik"):
            if anahtar in aday:
                aday[anahtar] = int(round(aday[anahtar] / sx))

        for anahtar in ("y", "yukseklik"):
            if anahtar in aday:
                aday[anahtar] = int(round(aday[anahtar] / sy))

        if "alan" in aday:
            aday["alan"] = round(aday["alan"] / (sx * sy), 2)

    return sonuc



def sivilce_leke_ayir(sivilce, leke):
    if leke.get("durum") != "tamamlandi":
        return leke

    def kesisim(a, b):
        x1 = max(a["x"], b["x"])
        y1 = max(a["y"], b["y"])

        x2 = min(
            a["x"] + a["genislik"],
            b["x"] + b["genislik"]
        )

        y2 = min(
            a["y"] + a["yukseklik"],
            b["y"] + b["yukseklik"]
        )

        ortak = max(0, x2-x1) * max(0, y2-y1)

        alan = min(
            a["genislik"] * a["yukseklik"],
            b["genislik"] * b["yukseklik"]
        )

        return ortak / max(1, alan)

    onceki = leke.get("adaylar", [])
    sivilceler = sivilce.get("adaylar", [])

    kalan = []
    cakisan = []

    for aday in onceki:
        oran = max(
            (kesisim(aday, a) for a in sivilceler),
            default=0.0
        )

        if oran >= 0.80:
            cakisan.append({
                **aday,
                "kesisim_orani": round(oran, 4)
            })
        else:
            kalan.append(aday)

    eski_alan = sum(a["alan"] for a in onceki)
    yeni_alan = sum(a["alan"] for a in kalan)

    oran = (
        leke.get("leke_aday_orani", 0)
        * yeni_alan / eski_alan
        if eski_alan > 0 else 0.0
    )

    if oran < 0.5:
        seviye = "Düşük"
    elif oran < 2:
        seviye = "Hafif"
    elif oran < 5:
        seviye = "Orta"
    else:
        seviye = "Belirgin"

    leke["adaylar"] = kalan
    leke["leke_aday_sayisi"] = len(kalan)
    leke["leke_aday_orani"] = round(oran, 2)
    leke["seviye"] = seviye
    leke["sivilce_ile_cakisan_adaylar"] = cakisan
    leke["cakisan_aday_sayisi"] = len(cakisan)

    return leke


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

    noktalar = haritalar[0]

    goz_mesafesi = float(np.linalg.norm(
        noktalar[33, :2] - noktalar[263, :2]
    ))

    oran = 1.0

    if np.isfinite(goz_mesafesi) and goz_mesafesi > 0:
        oran = float(np.clip(240.0 / goz_mesafesi, 0.1, 1.0))

    if oran < 1.0:
        standart = cv2.resize(
            hizali, None, fx=oran, fy=oran,
            interpolation=cv2.INTER_AREA
        )
    else:
        standart = hizali

    sx = standart.shape[1] / hizali.shape[1]
    sy = standart.shape[0] / hizali.shape[0]

    gorunum = {}

    for ad, bilgi in bolgeler.items():

        maske = bilgi["maske"]

        standart_maske = cv2.resize(
            maske,
            (standart.shape[1], standart.shape[0]),
            interpolation=cv2.INTER_NEAREST
        )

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
            "sivilce": aday_koordinatlarini_duzelt(
                sivilce_analiz(standart, standart_maske),
                sx, sy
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
            sonuc["gozenek"] = aday_koordinatlarini_duzelt(
                gozenek_analiz(standart, standart_maske),
                sx, sy
            )

        if ad in (
            "alin", "sol_yanak", "sag_yanak"
        ):
            sonuc["ince_cizgi"] = ince_cizgi_analiz(
                hizali, maske
            )

        sonuc["leke"] = sivilce_leke_ayir(
            sonuc["sivilce"], sonuc["leke"]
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
        "yontem": "bolgesel_cilt_analizi_v3",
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

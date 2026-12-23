
import cv2
import numpy as np

from src.urun_ocr import urun_etiketi_oku
from src.ocr_temizleme import temizle


def egim_duzelt(gri):
    kenarlar = cv2.Canny(gri, 50, 150)

    cizgiler = cv2.HoughLinesP(
        kenarlar,
        1,
        np.pi / 180,
        threshold=45,
        minLineLength=max(30, gri.shape[1] // 12),
        maxLineGap=20
    )

    if cizgiler is None:
        return gri, 0.0

    acilar = []

    for x1, y1, x2, y2 in np.asarray(cizgiler).reshape(-1, 4):
        aci = np.degrees(
            np.arctan2(y2-y1, x2-x1)
        )
        aci = (aci + 90) % 180 - 90

        if abs(aci) <= 20:
            acilar.append(aci)

    if len(acilar) < 5:
        return gri, 0.0

    aci = float(np.median(acilar))
    sapma = np.median(
        np.abs(np.array(acilar) - aci)
    )

    if abs(aci) < 1 or sapma > 3:
        return gri, 0.0

    h, w = gri.shape

    matris = cv2.getRotationMatrix2D(
        (w/2, h/2), aci, 1
    )

    cos = abs(matris[0, 0])
    sin = abs(matris[0, 1])
    yeni_w = int(np.ceil(h*sin + w*cos))
    yeni_h = int(np.ceil(h*cos + w*sin))

    matris[0, 2] += (yeni_w-w)/2
    matris[1, 2] += (yeni_h-h)/2

    sonuc = cv2.warpAffine(
        gri, matris, (yeni_w, yeni_h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )

    return sonuc, round(aci, 2)


def urun_etiketi_oku_v2(goruntu, roi=None):

    if (
        not isinstance(goruntu, np.ndarray)
        or goruntu.ndim != 3
        or goruntu.shape[2] != 3
        or goruntu.dtype != np.uint8
        or min(goruntu.shape[:2]) < 32
    ):
        return {
            "basarili": False,
            "mesaj": "Gecersiz goruntu."
        }

    if roi is not None:
        x1, y1, x2, y2 = roi
        h, w = goruntu.shape[:2]

        if not (
            0 <= x1 < x2 <= w
            and 0 <= y1 < y2 <= h
            and x2 - x1 >= 32
            and y2 - y1 >= 32
        ):
            return {
                "basarili": False,
                "mesaj": "Gecersiz ROI koordinatlari."
            }

        goruntu = goruntu[y1:y2, x1:x2].copy()

    gri = cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    ).apply(gri)

    bulanik = cv2.GaussianBlur(clahe, (0, 0), 1.2)

    keskin = cv2.addWeighted(
        clahe, 1.5, bulanik, -0.5, 0
    )

    yontemler = {
        "CLAHE": clahe,
        "Keskinlestirme": keskin,
        "Otsu": cv2.threshold(
            clahe, 0, 255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )[1]
    }

    duzeltilmis, aci = egim_duzelt(keskin)

    if aci != 0:
        yontemler["Egim_duzeltme"] = duzeltilmis

    yontemler.update({
        "Gri_PSM6": gri,
        "Gri_PSM11": gri,
        "CLAHE_PSM11": clahe,
        "Adaptif_Gaussian": cv2.adaptiveThreshold(
            gri, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 31, 10
        ),
        "Buyutme": cv2.resize(
            gri, None, fx=1.5, fy=1.5,
            interpolation=cv2.INTER_CUBIC
        )
    })

    adaylar = []

    for ad, img in yontemler.items():

        sonuc = urun_etiketi_oku(
            cv2.cvtColor(img, cv2.COLOR_GRAY2BGR),
            psm=11 if ad in {
                "Otsu",
                "Gri_PSM11",
                "CLAHE_PSM11",
                "Adaptif_Gaussian"
            } else 6
        )

        if sonuc["basarili"]:
            adaylar.append({
                "yontem": ad,
                "metin": sonuc["metin"],
                "ocr_skoru": sonuc["ocr_skoru"]
            })

    for aday in adaylar:
        temiz = temizle(aday["metin"])
        aday.update(temiz)

        toplam = len(temiz["icerikler"])
        oran = temiz["taninan"] / max(1, toplam)

        aday["secim_skoru"] = round(
            0.45 * aday["ocr_skoru"]
            + 30 * oran
            + 4 * min(temiz["taninan"], 20)
            + 5 * temiz["baslik_bulundu"],
            2
        )

    adaylar = [
        a for a in adaylar
        if a["metin"].strip()
    ]

    adaylar.sort(
        key=lambda a: a["secim_skoru"],
        reverse=True
    )

    return {
        "basarili": bool(adaylar),
        "metin": adaylar[0]["metin"] if adaylar else "",
        "adaylar": adaylar,
        "onay_gerekli": True,
        "mesaj": (
            "Okunan icerikleri dogrulayiniz."
            if adaylar else "Metin okunamadi."
        )
    }

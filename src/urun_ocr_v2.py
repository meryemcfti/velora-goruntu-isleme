
import cv2
import numpy as np

from src.urun_ocr import urun_etiketi_oku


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
        "Keskinlestirme": keskin
    }

    adaylar = []

    for ad, img in yontemler.items():

        sonuc = urun_etiketi_oku(
            cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        )

        if sonuc["basarili"]:
            adaylar.append({
                "yontem": ad,
                "metin": sonuc["metin"],
                "ocr_skoru": sonuc["ocr_skoru"]
            })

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

import cv2
import numpy as np
from pathlib import Path

model_yolu = (
    Path(__file__).resolve().parents[1]
    / "models"
    / "face_detection_yunet_2026may.onnx"
)

yuz_modeli = cv2.FaceDetectorYN.create(
    str(model_yolu), "", (320, 320), 0.85, 0.3, 5000
)

def yuz_tespit_detayli(goruntu):

    if (
        not isinstance(goruntu, np.ndarray)
        or goruntu.size == 0
        or goruntu.ndim != 3
        or goruntu.shape[2] != 3
        or goruntu.dtype != np.uint8
    ):
        return []

    yukseklik, genislik = goruntu.shape[:2]

    oran = min(320 / genislik, 320 / yukseklik)

    yeni_genislik = max(1, round(genislik * oran))
    yeni_yukseklik = max(1, round(yukseklik * oran))

    kucuk = cv2.resize(
        goruntu,
        (yeni_genislik, yeni_yukseklik)
    )

    tuval = np.zeros((320, 320, 3), dtype=np.uint8)

    sol = (320 - yeni_genislik) // 2
    ust = (320 - yeni_yukseklik) // 2

    tuval[
        ust:ust + yeni_yukseklik,
        sol:sol + yeni_genislik
    ] = kucuk

    yuz_modeli.setInputSize((320, 320))

    _, yuzler = yuz_modeli.detect(tuval)

    if yuzler is None:
        return []

    sonuc = []

    for yuz in yuzler:

        x, y, w, h = yuz[:4]

        x1 = max(0, int((x - sol) / oran))
        y1 = max(0, int((y - ust) / oran))

        x2 = min(genislik, int((x + w - sol) / oran))
        y2 = min(yukseklik, int((y + h - ust) / oran))

        if x2 > x1 and y2 > y1:
            noktalar = {}

            adlar = [
                "sag_goz",
                "sol_goz",
                "burun",
                "sag_agiz",
                "sol_agiz"
            ]

            for i, ad in enumerate(adlar):
                px = (float(yuz[4 + i * 2]) - sol) / oran
                py = (float(yuz[5 + i * 2]) - ust) / oran

                noktalar[ad] = (px, py)

            sonuc.append({
                "kutu": (x1, y1, x2 - x1, y2 - y1),
                "noktalar": noktalar,
                "tespit_skoru": float(yuz[14])
            })

    return sonuc


def yuz_tespit(goruntu):
    return [
        yuz["kutu"]
        for yuz in yuz_tespit_detayli(goruntu)
    ]


def yuz_kirp(goruntu):
    yuzler = yuz_tespit(goruntu)

    if len(yuzler) == 0:
        return None, "Yüz tespit edilemedi."

    if len(yuzler) > 1:
        return None, "Lütfen tek kişilik fotoğraf kullanın."

    x, y, w, h = yuzler[0]

    yuz = goruntu[y:y+h, x:x+w].copy()

    return yuz, "Yüz başarıyla kırpıldı."


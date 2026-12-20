import cv2
import numpy as np


BOLGE_INDEKSLERI = {

    "sol_goz_alti": [
        33, 7, 163, 144, 145,
        153, 154, 155, 133,
        243, 112, 26, 22, 23,
        24, 110, 25, 130
    ],

    "sag_goz_alti": [
        263, 249, 390, 373, 374,
        380, 381, 382, 362,
        463, 341, 256, 252, 253,
        254, 339, 255, 359
    ],

    "alin": [
        109, 10, 338, 297, 332,
        334, 296, 336, 9, 107,
        66, 105, 63, 103, 67
    ],
    "burun": [
        168, 193, 122, 196, 3,
        51, 45, 4, 275, 281,
        248, 419, 351, 417
    ],
    "sol_yanak": [
        116, 117, 118, 119, 100,
        126, 209, 49, 203, 205,
        187, 123
    ],
    "sag_yanak": [
        345, 346, 347, 348, 329,
        355, 429, 279, 423, 425,
        411, 352
    ],
    "cene": [
        175, 199, 200, 18,
        83, 201, 208, 152,
        428, 421, 313
    ]
}



GOZ_ALT_KAPAK = {
    "sol_goz_alti": [33, 7, 163, 144, 145, 153, 154, 155, 133],
    "sag_goz_alti": [263, 249, 390, 373, 374, 380, 381, 382, 362]
}


def bolge_koordinatlari(ad, indeksler, noktalar):

    koordinatlar = noktalar[indeksler, :2].copy()

    if ad in GOZ_ALT_KAPAK:

        kapak = noktalar[GOZ_ALT_KAPAK[ad], :2].copy()

        goz_genisligi = np.linalg.norm(
            kapak[-1] - kapak[0]
        )

        yon = noktalar[152, :2] - noktalar[10, :2]
        yon = yon / max(np.linalg.norm(yon), 1e-6)

        kapak = kapak[1:-1]

        ust = kapak + yon * goz_genisligi * 0.08
        alt = kapak + yon * goz_genisligi * 0.30

        return np.vstack([ust, alt[::-1]])

    if ad == "alin":

        ust_y = float(np.min(koordinatlar[:, 1]))

        koordinatlar[:, 1] = (
            ust_y + (koordinatlar[:, 1] - ust_y) * 0.80
        )

    return koordinatlar


def yuz_maskelerini_cikar(goruntu, noktalar):

    if noktalar.shape != (478, 3):
        raise ValueError("Gecersiz yuz haritasi.")

    if not np.isfinite(noktalar).all():
        raise ValueError("Gecersiz referans noktalari.")

    h, w = goruntu.shape[:2]

    bolgeler = {}

    for ad, indeksler in BOLGE_INDEKSLERI.items():

        koordinatlar = bolge_koordinatlari(ad, indeksler, noktalar)

        if (
            np.any(koordinatlar[:, 0] < 0)
            or np.any(koordinatlar[:, 0] >= w)
            or np.any(koordinatlar[:, 1] < 0)
            or np.any(koordinatlar[:, 1] >= h)
        ):
            continue

        koordinatlar = np.rint(
            koordinatlar
        ).astype(np.int32)

        cokgen = cv2.convexHull(koordinatlar)

        maske = np.zeros(
            (h, w), dtype=np.uint8
        )

        if ad in GOZ_ALT_KAPAK:
            cokgen = koordinatlar.reshape(-1, 1, 2)
            cv2.fillPoly(maske, [cokgen], 255)
        else:
            cv2.fillConvexPoly(maske, cokgen, 255)

        maske = cv2.erode(
            maske,
            np.ones((3, 3), dtype=np.uint8),
            iterations=1
        )

        piksel_sayisi = int(
            np.count_nonzero(maske)
        )

        if piksel_sayisi < 50:
            continue

        bolgeler[ad] = {
            "maske": maske,
            "cokgen": cokgen,
            "piksel_sayisi": piksel_sayisi
        }

    return bolgeler

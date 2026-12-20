import cv2
import numpy as np
from .adaptif_roi import adaptif_alin_sec


def yuz_bolgelerini_cikar(goruntu, yuz):

    noktalar = yuz["noktalar"]
    x, y, w, h = yuz["kutu"]

    if min(w, h) < 80:
        raise ValueError("Yuz bolgesi cok kucuk.")

    gozler = np.array([
        noktalar["sag_goz"],
        noktalar["sol_goz"]
    ], dtype=np.float32)

    agizlar = np.array([
        noktalar["sag_agiz"],
        noktalar["sol_agiz"]
    ], dtype=np.float32)

    burun = np.array(
        noktalar["burun"],
        dtype=np.float32
    )

    gozler = gozler[np.argsort(gozler[:, 0])]

    goz_orta = gozler.mean(axis=0)
    agiz_orta = agizlar.mean(axis=0)

    mesafe = float(
        np.linalg.norm(gozler[1] - gozler[0])
    )

    if not np.isfinite(mesafe) or mesafe < 20:
        raise ValueError("Yuz referans noktalari yetersiz.")

    aci = np.degrees(np.arctan2(
        gozler[1, 1] - gozler[0, 1],
        gozler[1, 0] - gozler[0, 0]
    ))

    if abs(aci) > 20:
        raise ValueError("Yuzunuzu dik konumda tutunuz.")

    matris = cv2.getRotationMatrix2D(
        tuple(map(float, goz_orta)),
        float(aci),
        1.0
    )

    gh, gw = goruntu.shape[:2]

    hizali = cv2.warpAffine(
        goruntu,
        matris,
        (gw, gh)
    )

    maske = cv2.warpAffine(
        np.full((gh, gw), 255, dtype=np.uint8),
        matris,
        (gw, gh),
        flags=cv2.INTER_NEAREST
    )

    def donustur(nokta):
        return matris @ np.array([
            nokta[0], nokta[1], 1.0
        ])

    goz_orta = donustur(goz_orta)
    agiz_orta = donustur(agiz_orta)
    burun = donustur(burun)

    d = mesafe

    if not (
        goz_orta[1] < burun[1] < agiz_orta[1]
        and abs(burun[0] - goz_orta[0]) < d * 0.30
        and abs(agiz_orta[0] - goz_orta[0]) < d * 0.35
    ):
        raise ValueError("Lutfen kameraya dogrudan bakiniz.")

    merkezler = {
        "burun": (
            burun[0],
            burun[1] - d * 0.27,
            d * 0.24,
            d * 0.32
        ),
        "sol_yanak": (
            burun[0] - d * 0.55,
            burun[1] + d * 0.12,
            d * 0.36,
            d * 0.40
        ),
        "sag_yanak": (
            burun[0] + d * 0.55,
            burun[1] + d * 0.12,
            d * 0.36,
            d * 0.40
        ),
        "cene": (
            agiz_orta[0],
            agiz_orta[1] + d * 0.36,
            d * 0.55,
            d * 0.25
        )
    }

    bolgeler = {}

    for ad, (cx, cy, bw, bh) in merkezler.items():

        x1 = int(round(cx - bw / 2))
        x2 = int(round(cx + bw / 2))
        y1 = int(round(cy - bh / 2))
        y2 = int(round(cy + bh / 2))

        if not (
            0 <= x1 < x2 <= gw
            and 0 <= y1 < y2 <= gh
        ):
            raise ValueError(
                "Yuzun tamami fotograf icinde olmali."
            )

        bolge = hizali[y1:y2, x1:x2]

        if min(bolge.shape[:2]) < 5:
            raise ValueError(
                "Analiz bolgesi yetersiz: " + ad
            )

        if np.any(maske[y1:y2, x1:x2] != 255):
            raise ValueError(
                "Analiz bolgesi goruntu disinda."
            )

        bolgeler[ad] = {
            "goruntu": bolge.copy(),
            "kutu": (x1, y1, x2, y2)
        }

    alin = adaptif_alin_sec(
        hizali,
        maske,
        goz_orta,
        d,
        bolgeler
    )

    if alin is not None:
        bolgeler["alin"] = alin

    return hizali, bolgeler

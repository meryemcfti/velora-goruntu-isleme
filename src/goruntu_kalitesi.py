import cv2
import numpy as np


KALITE_UZUN_KENAR = 640


def kalite_olc(goruntu):

    if goruntu is None or goruntu.size == 0:
        raise ValueError("Geçersiz görüntü.")

    gri = cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)

    h, w = goruntu.shape[:2]

    if max(h, w) > KALITE_UZUN_KENAR:
        oran = KALITE_UZUN_KENAR / max(h, w)

        boyutlu = cv2.resize(
            goruntu,
            (max(1, round(w * oran)),
             max(1, round(h * oran))),
            interpolation=cv2.INTER_AREA
        )

        kalite_gri = cv2.cvtColor(
            boyutlu, cv2.COLOR_BGR2GRAY
        )
    else:
        kalite_gri = gri

    return {
        "parlaklik": float(np.mean(gri)),
        "standart_sapma": float(np.std(gri)),
        "keskinlik": float(
            cv2.Laplacian(
                kalite_gri, cv2.CV_64F
            ).var()
        )
    }

import cv2
import numpy as np


def kalite_olc(goruntu):
    if goruntu is None or goruntu.size == 0:
        raise ValueError("Geçersiz görüntü.")

    gri = cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)

    return {
        "parlaklik": float(np.mean(gri)),
        "standart_sapma": float(np.std(gri)),
        "keskinlik": float(cv2.Laplacian(gri, cv2.CV_64F).var())
    }
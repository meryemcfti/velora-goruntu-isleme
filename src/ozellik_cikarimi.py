import cv2
import numpy as np

def ozellik_cikar(goruntu):

    if (
        not isinstance(goruntu, np.ndarray)
        or goruntu.size == 0
        or goruntu.ndim != 3
        or goruntu.shape[2] != 3
        or goruntu.dtype != np.uint8
    ):
        raise ValueError("Gecersiz goruntu.")

    boyutlu = cv2.resize(goruntu, (128, 128))

    gri = cv2.cvtColor(boyutlu, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(boyutlu, cv2.COLOR_BGR2HSV)

    doygunluk = hsv[:, :, 1]

    kenarlar = cv2.Canny(gri, 50, 150)

    return {
        "parlaklik_ort": float(np.mean(gri)),
        "parlaklik_std": float(np.std(gri)),
        "doygunluk_ort": float(np.mean(doygunluk)),
        "doygunluk_std": float(np.std(doygunluk)),
        "keskinlik": float(cv2.Laplacian(gri, cv2.CV_64F).var()),
        "kenar_yogunlugu": float(np.mean(kenarlar > 0))
    }

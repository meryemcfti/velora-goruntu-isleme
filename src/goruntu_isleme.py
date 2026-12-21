import cv2


def goruntu_oku(dosya_yolu):
    goruntu = cv2.imread(dosya_yolu)

    if goruntu is None:
        raise ValueError("Görüntü okunamadı.")

    return goruntu


def griye_donustur(goruntu):
    return cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)


def gurultu_azalt(goruntu):
    return cv2.GaussianBlur(goruntu, (5, 5), 0)


def on_isleme(goruntu):
    gri = griye_donustur(goruntu)
    filtreli = gurultu_azalt(gri)

    return filtreli

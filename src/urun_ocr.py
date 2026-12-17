
import cv2
import numpy as np
import pytesseract


def urun_etiketi_oku(goruntu):

    if (
        not isinstance(goruntu, np.ndarray)
        or goruntu.ndim != 3
        or goruntu.shape[2] != 3
        or goruntu.dtype != np.uint8
        or min(goruntu.shape[:2]) < 32
    ):
        return {
            "basarili": False,
            "metin": "",
            "ocr_skoru": 0.0,
            "mesaj": "Gecersiz goruntu."
        }

    gri = cv2.cvtColor(goruntu, cv2.COLOR_BGR2GRAY)

    # Goruntu boyutunu OCR icin duzenle
    uzun_kenar = max(gri.shape)
    hedef = min(max(uzun_kenar, 1000), 1800)
    oran = hedef / uzun_kenar

    gri = cv2.resize(
        gri, None,
        fx=oran, fy=oran,
        interpolation=cv2.INTER_CUBIC if oran > 1
        else cv2.INTER_AREA
    )

    try:
        veri = pytesseract.image_to_data(
            gri,
            lang="eng",
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
            timeout=20
        )

    except (RuntimeError, pytesseract.TesseractError,
            pytesseract.TesseractNotFoundError):
        return {
            "basarili": False,
            "metin": "",
            "ocr_skoru": 0.0,
            "mesaj": "OCR islemi tamamlanamadi."
        }

    satirlar = {}
    skorlar = []

    for i, kelime in enumerate(veri["text"]):
        kelime = kelime.strip()
        skor = float(veri["conf"][i])

        if kelime and skor >= 0:

            anahtar = (
                veri["page_num"][i],
                veri["block_num"][i],
                veri["par_num"][i],
                veri["line_num"][i]
            )

            satirlar.setdefault(anahtar, []).append(kelime)
            skorlar.append(skor)

    metin = "\n".join(
        " ".join(kelimeler)
        for kelimeler in satirlar.values()
    )

    ortalama_skor = (
        round(float(np.mean(skorlar)), 2)
        if skorlar else 0.0
    )

    return {
        "basarili": bool(metin),
        "metin": metin,
        "ocr_skoru": ortalama_skor,
        "mesaj": (
            "Metin okundu. Icerikleri kontrol ediniz."
            if metin else "Okunabilir metin bulunamadi."
        )
    }

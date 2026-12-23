from src.gemini_ai import gemini_icerik_oku, GeminiHatasi
from src.urun_ocr_v2 import urun_etiketi_oku_v2
from src.ocr_temizleme import temizle


from src.inci_auto_ai import otomatik_duzelt
from src.inci_ai import model_yukle


def yerel_ai_uygula(sonuc):
    sonuc = dict(sonuc)

    if not sonuc.get("basarili"):
        return sonuc

    model_mevcut = model_yukle() is not None
    adaylar = sonuc.get("adaylar", [])
    if adaylar and "icerikler" in adaylar[0]:
        kontrol = adaylar[0]
        orijinal = kontrol.get(
            "ham_metin", sonuc.get("metin", "")
        )
    else:
        orijinal = sonuc.get("metin", "")
        kontrol = temizle(orijinal)

    detay = [
        otomatik_duzelt(ad)
        for ad in kontrol["icerikler"]
    ]

    degisenler = [
        d for d in detay if d["degisti"]
    ]

    icerikler = [
        d["sonuc"] for d in detay
    ]

    sonuc.update({
        "orijinal_ocr_metni": orijinal,
        "metin": ", ".join(icerikler),
        "icerikler": icerikler,
        "yerel_ai_kullanildi": model_mevcut,
        "yerel_ai_model": "Velora INCI AI V1" if model_mevcut else None,
        "otomatik_duzeltmeler": degisenler,
        "otomatik_duzeltme_sayisi": len(degisenler),
        "onay_gerekli": True
    })

    return sonuc


def hibrit_icerik_oku(goruntu, roi=None, ai_aktif=False, manuel_roi=False):
    klasik = urun_etiketi_oku_v2(goruntu, roi=roi)

    klasik["yontem"] = "opencv_tesseract"
    klasik["ai_kullanildi"] = False
    klasik["onay_gerekli"] = True

    if not ai_aktif:
        return yerel_ai_uygula(klasik)

    try:
        ai_goruntu = goruntu

        if manuel_roi and roi is not None:
            x1, y1, x2, y2 = roi
            ai_goruntu = goruntu[y1:y2, x1:x2]

        ai = gemini_icerik_oku(ai_goruntu)

        if not ai["basarili"]:
            klasik["ai_durumu"] = "icerik_bulunamadi"
            return yerel_ai_uygula(klasik)

        kontrol = temizle(ai["metin"])

        sonuc = dict(klasik)

        sonuc.update({
            "basarili": True,
            "metin": ai["metin"],
            "icerikler": ai["icerikler"],
            "urun_adi": ai["urun_adi"],
            "marka": ai["marka"],
            "belirsiz_kisimlar": ai["belirsiz_kisimlar"],
            "liste_tam_mi": ai["liste_tam_mi"],
            "yontem": "hibrit_ocr",
            "ai_kullanildi": True,
            "ai_model": ai["model"],
            "ai_durumu": "basarili",
            "inci_kontrolu": kontrol,
            "klasik_metin": klasik.get("metin", ""),
            "onay_gerekli": True
        })

        return sonuc

    except GeminiHatasi as hata:
        klasik["ai_durumu"] = "yerel_ocr_yedegi"
        klasik["ai_uyari"] = str(hata)
        return yerel_ai_uygula(klasik)

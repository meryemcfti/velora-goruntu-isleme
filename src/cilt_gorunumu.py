import cv2
import numpy as np


def kizariklik_analiz(goruntu, maske, referans_a):

    lab = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2LAB
    ).astype(np.float32)

    pikseller = lab[:, :, 1][maske > 0]

    if pikseller.size < 200:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    fark = pikseller - referans_a

    oran = float(
        np.mean(fark > 8) * 100
    )

    if oran < 5:
        seviye = "Düşük"
    elif oran < 15:
        seviye = "Hafif"
    elif oran < 30:
        seviye = "Orta"
    else:
        seviye = "Belirgin"

    return {
        "durum": "tamamlandi",
        "seviye": seviye,
        "kizariklik_aday_orani": round(oran, 2),
        "ortalama_renk_farki": round(
            float(np.mean(fark)), 2
        ),
        "yontem": "lab_goreceli_v1"
    }


def sivilce_analiz(goruntu, maske):

    alan = int(np.count_nonzero(maske))

    if alan < 1000:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    lab = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2LAB
    ).astype(np.float32)

    a = lab[:, :, 1]

    lokal = cv2.GaussianBlur(
        a, (0, 0), 5
    )

    fark = a - lokal

    aday = np.zeros(
        maske.shape, dtype=np.uint8
    )

    aday[(fark > 5) & (maske > 0)] = 255

    kernel = np.ones((3, 3), np.uint8)

    aday = cv2.morphologyEx(
        aday, cv2.MORPH_OPEN, kernel
    )

    aday = cv2.morphologyEx(
        aday, cv2.MORPH_CLOSE, kernel
    )

    konturlar, _ = cv2.findContours(
        aday,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    bulunanlar = []

    for kontur in konturlar:

        boyut = cv2.contourArea(kontur)
        cevre = cv2.arcLength(kontur, True)

        if cevre <= 0:
            continue

        dairesellik = (
            4 * np.pi * boyut / cevre ** 2
        )

        if not (
            8 <= boyut <= alan * 0.03
            and dairesellik >= 0.35
        ):
            continue

        x, y, w, h = cv2.boundingRect(kontur)

        bulunanlar.append({
            "x": int(x),
            "y": int(y),
            "genislik": int(w),
            "yukseklik": int(h),
            "alan": round(float(boyut), 2)
        })

    sayi = len(bulunanlar)

    if sayi == 0:
        seviye = "Belirgin aday yok"
    elif sayi <= 3:
        seviye = "Hafif"
    elif sayi <= 8:
        seviye = "Orta"
    else:
        seviye = "Belirgin"

    return {
        "durum": "tamamlandi",
        "seviye": seviye,
        "aday_sayisi": sayi,
        "adaylar": bulunanlar,
        "yontem": "lokal_renk_kontur_v1"
    }


def gozenek_analiz(goruntu, maske):

    alan = int(np.count_nonzero(maske))

    if alan < 2500:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    gri = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2GRAY
    )

    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (9, 9)
    )

    detay = cv2.morphologyEx(
        gri, cv2.MORPH_BLACKHAT, kernel
    )

    guvenli_maske = cv2.erode(
        maske,
        np.ones((9, 9), np.uint8)
    )

    gecerli_alan = int(
        np.count_nonzero(guvenli_maske)
    )

    if gecerli_alan < 2000:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    aday = np.zeros_like(gri)

    aday[
        (detay > 18)
        & (guvenli_maske > 0)
    ] = 255

    n, etiketler, istatistikler, merkezler = (
        cv2.connectedComponentsWithStats(
            aday, connectivity=8
        )
    )

    bulunanlar = []

    for i in range(1, n):

        x, y, w, h, boyut = istatistikler[i]

        if not (
            3 <= boyut <= 60
            and 0.5 <= w / max(h, 1) <= 2.0
        ):
            continue

        bulunanlar.append({
            "x": int(x),
            "y": int(y),
            "genislik": int(w),
            "yukseklik": int(h),
            "alan": int(boyut)
        })

    sayi = len(bulunanlar)

    yogunluk = sayi / gecerli_alan * 10000

    if yogunluk < 2:
        seviye = "Düşük"
    elif yogunluk < 6:
        seviye = "Hafif"
    elif yogunluk < 12:
        seviye = "Orta"
    else:
        seviye = "Belirgin"

    return {
        "durum": "tamamlandi",
        "seviye": seviye,
        "koyu_nokta_aday_sayisi": sayi,
        "aday_yogunlugu": round(yogunluk, 2),
        "adaylar": bulunanlar,
        "yontem": "blackhat_bilesen_v2"
    }


def goz_alti_analiz(goruntu, maske, referans_maske):

    lab = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2LAB
    ).astype(np.float32)

    pikseller = lab[maske > 0]
    referans = lab[referans_maske > 0]

    if (
        len(pikseller) < 300
        or len(referans) < 300
    ):
        return {
            "durum": "yetersiz_veri",
            "morluk_gorunumu": None,
            "golgelenme_gorunumu": None
        }

    goz_renk = np.median(pikseller, axis=0)
    cilt_renk = np.median(referans, axis=0)

    koyuluk = max(
        0.0,
        float(cilt_renk[0] - goz_renk[0])
    )

    kirmizi_farki = float(
        goz_renk[1] - cilt_renk[1]
    )

    mavi_farki = float(
        cilt_renk[2] - goz_renk[2]
    )

    renk_puani = (
        0.25 * koyuluk
        + 0.375 * max(0, kirmizi_farki)
        + 0.375 * max(0, mavi_farki)
    )

    l = pikseller[:, 0]

    golge_puani = float(
        np.percentile(l, 90)
        - np.percentile(l, 10)
    )

    def seviye(puan, esikler):

        if puan < esikler[0]:
            return "Düşük"
        elif puan < esikler[1]:
            return "Hafif"
        elif puan < esikler[2]:
            return "Orta"

        return "Belirgin"

    return {
        "durum": "tamamlandi",

        "morluk_gorunumu": {
            "seviye": seviye(
                renk_puani, (5, 10, 18)
            ),
            "renk_puani": round(renk_puani, 2),
            "koyuluk_farki": round(koyuluk, 2),
            "kirmizi_farki": round(kirmizi_farki, 2),
            "mavi_farki": round(mavi_farki, 2)
        },

        "golgelenme_gorunumu": {
            "seviye": seviye(
                golge_puani, (8, 16, 28)
            ),
            "golge_puani": round(golge_puani, 2)
        },

        "yontem": "lab_goz_alti_v2",

        "uyari": (
            "Golgelenme fiziksel cokukluk "
            "derinligini gostermez."
        )
    }


def leke_analiz(goruntu, maske):

    alan = int(np.count_nonzero(maske))

    if alan < 2500:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    lab = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2LAB
    ).astype(np.float32)

    l = lab[:, :, 0]

    lokal = cv2.GaussianBlur(
        l, (0, 0), 15
    )

    koyuluk = lokal - l

    guvenli_maske = cv2.erode(
        maske,
        np.ones((11, 11), np.uint8)
    )

    gecerli_alan = int(
        np.count_nonzero(guvenli_maske)
    )

    if gecerli_alan < 2000:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    aday = np.zeros(
        maske.shape, dtype=np.uint8
    )

    aday[
        (koyuluk > 10)
        & (guvenli_maske > 0)
    ] = 255

    aday = cv2.morphologyEx(
        aday,
        cv2.MORPH_OPEN,
        np.ones((5, 5), np.uint8)
    )

    n, _, istatistikler, _ = (
        cv2.connectedComponentsWithStats(
            aday, connectivity=8
        )
    )

    bulunanlar = []

    for i in range(1, n):

        x, y, w, h, boyut = istatistikler[i]

        if not (
            70 <= boyut <= gecerli_alan * 0.15
        ):
            continue

        bulunanlar.append({
            "x": int(x),
            "y": int(y),
            "genislik": int(w),
            "yukseklik": int(h),
            "alan": int(boyut)
        })

    toplam = sum(
        a["alan"] for a in bulunanlar
    )

    oran = toplam / gecerli_alan * 100

    if oran < 0.5:
        seviye = "Düşük"
    elif oran < 2:
        seviye = "Hafif"
    elif oran < 5:
        seviye = "Orta"
    else:
        seviye = "Belirgin"

    return {
        "durum": "tamamlandi",
        "seviye": seviye,
        "leke_aday_sayisi": len(bulunanlar),
        "leke_aday_orani": round(oran, 2),
        "adaylar": bulunanlar,
        "yontem": "lokal_koyuluk_v1"
    }


def doku_analiz(goruntu, maske):

    guvenli_maske = cv2.erode(
        maske,
        np.ones((7, 7), np.uint8)
    )

    if np.count_nonzero(guvenli_maske) < 2000:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    gri = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2GRAY
    )

    yumusak = cv2.GaussianBlur(
        gri, (3, 3), 0
    )

    detay = cv2.Laplacian(
        yumusak, cv2.CV_32F
    )

    pikseller = np.abs(
        detay[guvenli_maske > 0]
    )

    puan = float(np.mean(pikseller))

    if puan < 2:
        seviye = "Düşük"
    elif puan < 5:
        seviye = "Hafif"
    elif puan < 10:
        seviye = "Orta"
    else:
        seviye = "Belirgin"

    return {
        "durum": "tamamlandi",
        "seviye": seviye,
        "doku_puani": round(puan, 2),
        "yontem": "laplacian_doku_v1"
    }


def ince_cizgi_analiz(goruntu, maske):

    gri = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2GRAY
    )

    guvenli_maske = cv2.erode(
        maske,
        np.ones((11, 11), np.uint8)
    )

    alan = int(
        np.count_nonzero(guvenli_maske)
    )

    if alan < 2000:
        return {
            "durum": "yetersiz_veri",
            "seviye": None
        }

    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (11, 11)
    )

    detay = cv2.morphologyEx(
        gri, cv2.MORPH_BLACKHAT, kernel
    )

    aday = np.zeros_like(gri)

    aday[
        (detay > 12)
        & (guvenli_maske > 0)
    ] = 255

    n, etiketler, istatistikler, _ = (
        cv2.connectedComponentsWithStats(
            aday, connectivity=8
        )
    )

    bulunanlar = []

    for i in range(1, n):

        x, y, w, h, boyut = istatistikler[i]

        if boyut < 15:
            continue

        yy, xx = np.where(etiketler == i)

        noktalar = np.column_stack(
            (xx, yy)
        ).astype(np.float32)

        _, (bw, bh), _ = cv2.minAreaRect(
            noktalar
        )

        uzunluk = max(bw, bh)
        kalinlik = max(1.0, min(bw, bh))

        oran = uzunluk / kalinlik

        if not (
            uzunluk >= 12
            and oran >= 4
            and kalinlik <= 8
        ):
            continue

        bulunanlar.append({
            "x": int(x),
            "y": int(y),
            "genislik": int(w),
            "yukseklik": int(h),
            "uzunluk": round(
                float(uzunluk), 2
            )
        })

    sayi = len(bulunanlar)

    if sayi == 0:
        seviye = "Belirgin aday yok"
    elif sayi <= 3:
        seviye = "Hafif"
    elif sayi <= 7:
        seviye = "Orta"
    else:
        seviye = "Belirgin"

    return {
        "durum": "tamamlandi",
        "seviye": seviye,
        "cizgi_aday_sayisi": sayi,
        "adaylar": bulunanlar,
        "yontem": "blackhat_cizgi_v1"
    }

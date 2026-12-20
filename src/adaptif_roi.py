import cv2
import numpy as np


def adaptif_alin_sec(
    goruntu, maske, goz_orta, d, bolgeler
):

    lab = cv2.cvtColor(
        goruntu, cv2.COLOR_BGR2LAB
    ).astype(np.float32)

    referanslar = []

    for ad in ("sol_yanak", "sag_yanak"):

        yanak = bolgeler[ad]["goruntu"]

        renk = cv2.cvtColor(
            yanak, cv2.COLOR_BGR2LAB
        ).astype(np.float32)

        referanslar.append(
            renk.reshape(-1, 3)
        )

    referans = np.median(
        np.concatenate(referanslar),
        axis=0
    )

    adaylar = []
    h, w = goruntu.shape[:2]

    for oran in (0.40, 0.48, 0.56, 0.64, 0.72):

        cx = goz_orta[0]
        cy = goz_orta[1] - d * oran

        bw = d * 0.65
        bh = d * 0.20

        x1 = int(round(cx - bw / 2))
        x2 = int(round(cx + bw / 2))
        y1 = int(round(cy - bh / 2))
        y2 = int(round(cy + bh / 2))

        if not (
            0 <= x1 < x2 <= w
            and 0 <= y1 < y2 <= h
        ):
            continue

        if min(x2 - x1, y2 - y1) < 5:
            continue

        if np.any(
            maske[y1:y2, x1:x2] != 255
        ):
            continue

        pikseller = lab[
            y1:y2, x1:x2
        ].reshape(-1, 3)

        medyan = np.median(
            pikseller, axis=0
        )

        renk_farki = float(
            np.linalg.norm(
                medyan[1:] - referans[1:]
            )
        )

        isik_farki = float(
            abs(medyan[0] - referans[0])
        )

        dagilim = float(
            np.mean(
                np.linalg.norm(
                    pikseller - medyan,
                    axis=1
                )
            )
        )

        puan = (
            renk_farki
            + 0.45 * isik_farki
            + 0.65 * dagilim
        )

        adaylar.append({
            "kutu": (x1, y1, x2, y2),
            "puan": puan,
            "renk_farki": renk_farki,
            "isik_farki": isik_farki,
            "dagilim": dagilim,
            "oran": oran
        })

    uygunlar = [
        a for a in adaylar
        if a["renk_farki"] <= 18
        and a["isik_farki"] <= 45
        and a["dagilim"] <= 20
    ]

    if not uygunlar:
        return None

    secilen = min(
        uygunlar,
        key=lambda a: a["puan"]
    )

    x1, y1, x2, y2 = secilen["kutu"]

    return {
        "goruntu": goruntu[y1:y2, x1:x2].copy(),
        "kutu": secilen["kutu"],
        "secim_puani": secilen["puan"],
        "secim_orani": secilen["oran"]
    }

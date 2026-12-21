import sys
import json
import time
from pathlib import Path
from itertools import product

import numpy as np
import joblib

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix
)
from sklearn.ensemble import RandomForestClassifier

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from src.yapay_sinir_agi import VeloraANN

baslangic = time.perf_counter()

d = np.load(
    "veri_setleri/ann_v3/egitim_verisi.npz",
    allow_pickle=False
)

X = d["X"].astype(np.float64)
siniflar = d["siniflar"]
y = np.searchsorted(siniflar, d["y"])

train = d["train"]
val = d["val"]
test = d["test"]


ortalama = X[train].mean(axis=0)
std = X[train].std(axis=0)
std = np.where(std < 1e-8, 1.0, std)

Z = (X - ortalama) / std

Xt, yt = Z[train], y[train]
Xv, yv = Z[val], y[val]

mimariler = [
    [6, 16, 8, 4],
    [6, 32, 16, 4],
    [6, 64, 32, 16, 4]
]

deneyler = list(product(
    mimariler,
    [0.001, 0.003],
    [0.0001, 0.001]
))

raporlar = []
en_iyi = None

print("TOPLAM DENEY:", len(deneyler), flush=True)

for no, (mimari, lr, l2) in enumerate(
    deneyler, 1
):
    print(
        f"\n=== DENEY {no}/{len(deneyler)} ===",
        flush=True
    )

    print(
        "MIMARI:", mimari,
        "LR:", lr,
        "L2:", l2,
        flush=True
    )

    model = VeloraANN(mimari, seed=42)
    rng = np.random.default_rng(42)

    gecmis = {
        "egitim_kaybi": [],
        "dogrulama_kaybi": [],
        "egitim_dogruluk": [],
        "dogrulama_dogruluk": [],
        "dogrulama_f1": []
    }

    en_iyi_f1 = -1.0
    en_iyi_kayip = float("inf")
    en_iyi_agirlik = None
    en_iyi_epoch = 0
    sabir = 0

    for epoch in range(1, 501):

        siralama = rng.permutation(len(Xt))

        for i in range(0, len(Xt), 64):
            idx = siralama[i:i+64]

            model.egitim_adimi(
                Xt[idx],
                yt[idx],
                lr=lr,
                l2=l2
            )

        train_pred = model.predict(Xt)
        val_pred = model.predict(Xv)

        train_loss = model.kayip(Xt, yt)
        val_loss = model.kayip(Xv, yv)

        train_acc = accuracy_score(
            yt, train_pred
        )

        val_acc = accuracy_score(
            yv, val_pred
        )

        val_f1 = f1_score(
            yv,
            val_pred,
            average="macro"
        )

        gecmis["egitim_kaybi"].append(
            float(train_loss)
        )

        gecmis["dogrulama_kaybi"].append(
            float(val_loss)
        )

        gecmis["egitim_dogruluk"].append(
            float(train_acc)
        )

        gecmis["dogrulama_dogruluk"].append(
            float(val_acc)
        )

        gecmis["dogrulama_f1"].append(
            float(val_f1)
        )

        iyilesti = (
            val_f1 > en_iyi_f1 + 1e-6
            or (
                abs(val_f1 - en_iyi_f1) <= 1e-6
                and val_loss < en_iyi_kayip - 1e-4
            )
        )

        if iyilesti:
            en_iyi_f1 = val_f1
            en_iyi_kayip = val_loss
            en_iyi_agirlik = (
                model.agirliklari_al()
            )
            en_iyi_epoch = epoch
            sabir = 0
        else:
            sabir += 1

        if epoch % 50 == 0:
            print(
                f"Epoch {epoch:3d} | "
                f"Loss {train_loss:.4f} | "
                f"Val F1 {val_f1:.4f}",
                flush=True
            )

        if sabir >= 50:
            print(
                "EARLY STOPPING:", epoch,
                flush=True
            )
            break

    model.agirliklari_yukle(en_iyi_agirlik)

    deney = {
        "deney": no,
        "mimari": mimari,
        "lr": lr,
        "l2": l2,
        "parametre_sayisi": sum(
            p.size for p in model.parametreler
        ),
        "en_iyi_epoch": en_iyi_epoch,
        "toplam_epoch": epoch,
        "dogrulama_f1": float(en_iyi_f1),
        "dogrulama_kaybi": float(en_iyi_kayip),
        "gecmis": gecmis
    }

    raporlar.append(deney)

    print(
        "EN IYI DOGRULAMA F1:",
        round(en_iyi_f1, 4),
        flush=True
    )

    if en_iyi is None or (
        en_iyi_f1, -en_iyi_kayip
    ) > (
        en_iyi["dogrulama_f1"],
        -en_iyi["dogrulama_kaybi"]
    ):
        en_iyi = deney.copy()
        en_iyi_model = model

print("\n=== SECILEN ANN ===")
print("MIMARI:", en_iyi["mimari"])
print("LR:", en_iyi["lr"])
print("L2:", en_iyi["l2"])
print("PARAMETRE:", en_iyi["parametre_sayisi"])
print("EPOCH:", en_iyi["en_iyi_epoch"])
print("VAL F1:", en_iyi["dogrulama_f1"])


rf = RandomForestClassifier(
    n_estimators=200,
    min_samples_leaf=2,
    random_state=42,
    n_jobs=1
)

rf.fit(X[train], y[train])

ann_val = en_iyi_model.predict_proba(Z[val])
rf_val = rf.predict_proba(X[val])

assert np.array_equal(
    rf.classes_, np.arange(len(siniflar))
)

hibrit_deneyler = []

for oran in np.linspace(0, 1, 11):
    p = oran * ann_val + (1 - oran) * rf_val

    skor = f1_score(
        y[val],
        p.argmax(axis=1),
        average="macro"
    )

    hibrit_deneyler.append({
        "ann_orani": float(oran),
        "rf_orani": float(1 - oran),
        "dogrulama_f1": float(skor)
    })

hibrit = max(
    hibrit_deneyler,
    key=lambda r: (
        r["dogrulama_f1"],
        r["ann_orani"]
    )
)

oran = hibrit["ann_orani"]

print("\n=== DOGRULAMADA SECILEN KARAR ===")
print("ANN ORANI:", oran)
print("RF ORANI:", 1 - oran)
print("VAL F1:", hibrit["dogrulama_f1"])


ann_test = en_iyi_model.predict_proba(Z[test])
rf_test = rf.predict_proba(X[test])

eski_rf = joblib.load(
    "models/goruntu_kalitesi_rf_v2.joblib"
)

eski_tahmin = np.searchsorted(
    siniflar,
    eski_rf.predict(X[test])
)

tahminler = {
    "Random Forest V2": eski_tahmin,
    "Random Forest yeni ayrim": rf_test.argmax(axis=1),
    "Velora ANN V3": ann_test.argmax(axis=1),
    "Velora secilen karar": (
        oran * ann_test +
        (1 - oran) * rf_test
    ).argmax(axis=1)
}

sonuclar = {}

normal = int(
    np.flatnonzero(siniflar == "normal")[0]
)

for ad, tahmin in tahminler.items():

    sonuc = {
        "accuracy": float(
            accuracy_score(y[test], tahmin)
        ),
        "macro_f1": float(
            f1_score(
                y[test], tahmin,
                average="macro"
            )
        ),
        "confusion_matrix": confusion_matrix(
            y[test], tahmin,
            labels=np.arange(len(siniflar))
        ).tolist(),
        "classification_report":
            classification_report(
                y[test],
                tahmin,
                target_names=siniflar.tolist(),
                output_dict=True,
                zero_division=0
            ),
        "kalitesiz_yanlis_kabul": int(
            np.sum(
                (y[test] != normal) &
                (tahmin == normal)
            )
        ),
        "normal_yanlis_ret": int(
            np.sum(
                (y[test] == normal) &
                (tahmin != normal)
            )
        )
    }

    sonuclar[ad] = sonuc

    print("\nMODEL:", ad)
    print(
        "ACCURACY:",
        round(sonuc["accuracy"] * 100, 2)
    )
    print(
        "MACRO F1:",
        round(sonuc["macro_f1"] * 100, 2)
    )
    print(
        "KALITESIZ YANLIS KABUL:",
        sonuc["kalitesiz_yanlis_kabul"]
    )
    print(
        "NORMAL YANLIS RET:",
        sonuc["normal_yanlis_ret"]
    )


eski_rapor = json.loads(
    Path("models/v2_sonuclari.json").read_text()
)

eski_test_eslesiyor = np.isclose(
    sonuclar["Random Forest V2"]["accuracy"],
    eski_rapor["v2_dogruluk"]
)

print(
    "\nESKI TEST SONUCU ESLESIYOR:",
    bool(eski_test_eslesiyor)
)


agirliklar = {
    f"W{i}": W
    for i, W in enumerate(en_iyi_model.W)
}

agirliklar.update({
    f"b{i}": b
    for i, b in enumerate(en_iyi_model.b)
})

np.savez_compressed(
    "models/goruntu_kalitesi_ann_v3.npz",
    mimari=np.array(en_iyi["mimari"]),
    siniflar=siniflar,
    ortalama=ortalama,
    std=std,
    **agirliklar
)

joblib.dump(
    rf,
    "models/goruntu_kalitesi_rf_v3.joblib"
)

rapor = {
    "toplam_ornek": len(X),
    "egitim": len(train),
    "dogrulama": len(val),
    "test": len(test),
    "siniflar": siniflar.tolist(),
    "deneyler": raporlar,
    "secilen_ann": en_iyi,
    "hibrit_deneyler": hibrit_deneyler,
    "secilen_karar": hibrit,
    "test_sonuclari": sonuclar,
    "eski_test_eslesiyor": bool(
        eski_test_eslesiyor
    ),
    "sure_saniye": round(
        time.perf_counter() - baslangic, 2
    )
}

Path("models/ann_v3_sonuclari.json").write_text(
    json.dumps(
        rapor,
        ensure_ascii=False,
        indent=2
    )
)


k = np.load(
    "models/goruntu_kalitesi_ann_v3.npz",
    allow_pickle=False
)

kontrol = VeloraANN(k["mimari"].tolist())

kontrol.agirliklari_yukle(
    [k[f"W{i}"] for i in range(len(kontrol.W))]
    +
    [k[f"b{i}"] for i in range(len(kontrol.b))]
)

assert np.allclose(
    kontrol.predict_proba(
        (X[test] - k["ortalama"]) / k["std"]
    ),
    ann_test
)

print("\nKAYITLI ANN TESTI: BASARILI")
print("TOPLAM SURE:", rapor["sure_saniye"])
print("ANN V3 EGITIMI TAMAMLANDI")


import numpy as np

from pathlib import Path
from functools import lru_cache
from .yapay_sinir_agi import VeloraANN


class ANNKaliteModeli:
    def __init__(self, yol):
        with np.load(yol, allow_pickle=False) as d:
            self.classes_ = d["siniflar"].copy()
            self.ortalama = d["ortalama"].copy()
            self.std = d["std"].copy()

            self.model = VeloraANN(
                d["mimari"].tolist()
            )

            self.model.agirliklari_yukle(
                [
                    d[f"W{i}"]
                    for i in range(len(self.model.W))
                ] + [
                    d[f"b{i}"]
                    for i in range(len(self.model.b))
                ]
            )

    def predict_proba(self, X):
        X = np.asarray(X, dtype=np.float64)

        if X.ndim != 2 or X.shape[1] != 6:
            raise ValueError("Gecersiz ANN girdisi.")

        if not np.all(np.isfinite(X)):
            raise ValueError("Gecersiz ozellik degeri.")

        Z = (X - self.ortalama) / self.std

        return self.model.predict_proba(Z)

    def predict(self, X):
        return self.classes_[
            self.predict_proba(X).argmax(axis=1)
        ]


@lru_cache(maxsize=1)
def ann_model_yukle():
    yol = (
        Path(__file__).resolve().parents[1]
        / "models"
        / "goruntu_kalitesi_ann_v3.npz"
    )

    return ANNKaliteModeli(yol)

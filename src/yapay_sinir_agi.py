
import numpy as np


class VeloraANN:
    def __init__(self, katmanlar, seed=42):
        self.katmanlar = katmanlar
        self.rng = np.random.default_rng(seed)

        self.W = [
            self.rng.normal(
                0, np.sqrt(2 / a), (a, b)
            )
            for a, b in zip(katmanlar[:-1], katmanlar[1:])
        ]

        self.b = [
            np.zeros((1, n))
            for n in katmanlar[1:]
        ]

        self.parametreler = self.W + self.b

        self.m = [
            np.zeros_like(p) for p in self.parametreler
        ]

        self.v = [
            np.zeros_like(p) for p in self.parametreler
        ]

        self.t = 0

    @staticmethod
    def relu(x):
        return np.maximum(0, x)

    @staticmethod
    def softmax(x):
        x = x - np.max(x, axis=1, keepdims=True)
        e = np.exp(x)
        return e / np.sum(e, axis=1, keepdims=True)

    def ileri(self, X):
        aktivasyonlar = [X]
        z_degerleri = []

        a = X

        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = a @ W + b
            z_degerleri.append(z)

            if i == len(self.W) - 1:
                a = self.softmax(z)
            else:
                a = self.relu(z)

            aktivasyonlar.append(a)

        return aktivasyonlar, z_degerleri

    def predict_proba(self, X):
        return self.ileri(X)[0][-1]

    def predict(self, X):
        return np.argmax(self.predict_proba(X), axis=1)

    def kayip(self, X, y, l2=0.0):
        p = self.predict_proba(X)

        ce = -np.mean(
            np.log(np.clip(
                p[np.arange(len(y)), y], 1e-12, 1
            ))
        )

        ce += 0.5 * l2 * sum(
            np.sum(W ** 2) for W in self.W
        )

        return float(ce)

    def geri(self, X, y, l2=0.0001):
        A, Z = self.ileri(X)

        delta = A[-1].copy()
        delta[np.arange(len(y)), y] -= 1
        delta /= len(y)

        dW = [None] * len(self.W)
        db = [None] * len(self.b)

        for i in reversed(range(len(self.W))):
            dW[i] = A[i].T @ delta + l2 * self.W[i]
            db[i] = np.sum(delta, axis=0, keepdims=True)

            if i > 0:
                delta = (
                    delta @ self.W[i].T
                ) * (Z[i - 1] > 0)

        return dW + db

    def adam(self, gradyanlar, lr=0.001):
        self.t += 1

        for i, (p, g) in enumerate(
            zip(self.parametreler, gradyanlar)
        ):
            self.m[i] = 0.9 * self.m[i] + 0.1 * g
            self.v[i] = 0.999 * self.v[i] + 0.001 * g ** 2

            m_hat = self.m[i] / (1 - 0.9 ** self.t)
            v_hat = self.v[i] / (1 - 0.999 ** self.t)

            p -= lr * m_hat / (np.sqrt(v_hat) + 1e-8)

    def egitim_adimi(self, X, y, lr=0.001, l2=0.0001):
        gradyanlar = self.geri(X, y, l2)
        self.adam(gradyanlar, lr)

    def agirliklari_al(self):
        return [p.copy() for p in self.parametreler]

    def agirliklari_yukle(self, agirliklar):
        for p, yeni in zip(self.parametreler, agirliklar):
            p[:] = yeni

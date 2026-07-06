"""From-scratch logistic regression (numpy).

A small, dependency-light binary classifier trained by full-batch gradient
descent with L2 regularization. Deterministic given the same data and seed. This
is the ranking head; a gradient-boosted model can replace it behind the same
``fit`` / ``predict_proba`` interface.
"""

from __future__ import annotations

import numpy as np


class LogisticRegression:
    def __init__(
        self,
        *,
        learning_rate: float = 0.1,
        epochs: int = 500,
        l2: float = 1e-3,
    ) -> None:
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.l2 = l2
        self.weights: np.ndarray | None = None
        self.bias: float = 0.0
        self._mean: np.ndarray | None = None
        self._std: np.ndarray | None = None

    @staticmethod
    def _sigmoid(z: np.ndarray) -> np.ndarray:
        result: np.ndarray = 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))
        return result

    def _standardize(self, x: np.ndarray) -> np.ndarray:
        assert self._mean is not None and self._std is not None
        result: np.ndarray = (x - self._mean) / self._std
        return result

    def fit(self, x: np.ndarray, y: np.ndarray) -> LogisticRegression:
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        n, d = x.shape

        self._mean = x.mean(axis=0)
        self._std = x.std(axis=0)
        self._std[self._std == 0] = 1.0
        xs = self._standardize(x)

        self.weights = np.zeros(d)
        self.bias = 0.0
        for _ in range(self.epochs):
            preds = self._sigmoid(xs @ self.weights + self.bias)
            error = preds - y
            grad_w = xs.T @ error / n + self.l2 * self.weights
            grad_b = float(error.mean())
            self.weights -= self.learning_rate * grad_w
            self.bias -= self.learning_rate * grad_b
        return self

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        if self.weights is None:
            raise RuntimeError("model is not fitted")
        xs = self._standardize(np.asarray(x, dtype=float))
        return self._sigmoid(xs @ self.weights + self.bias)

    def predict(self, x: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(x) >= threshold).astype(int)


__all__ = ["LogisticRegression"]

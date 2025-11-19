# src/forecast.py
from typing import Tuple
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.neural_network import MLPRegressor

class Forecaster:
    def __init__(self):
        self.lr = LinearRegression()
        # tornar determinístico para testes e evitar iterações longas
        self.mlp = MLPRegressor(hidden_layer_sizes=(32,16), max_iter=500, random_state=1)
        self._is_fitted = False
        self._t0 = None
        self._scale = 3600.0  # scale seconds -> hours to keep numeric range small

    def fit(self, timestamps: np.ndarray, loads: np.ndarray):
        # timestamps: 1D numeric (e.g., epoch or integer steps)
        ts = np.asarray(timestamps, dtype=float).ravel()
        y = np.asarray(loads, dtype=float).ravel()
        if ts.size == 0 or y.size == 0:
            raise ValueError("empty training data")
        # normalize timestamps to reduce numerical issues (use hours)
        self._t0 = float(ts.min())
        X = ((ts - self._t0) / self._scale).reshape(-1,1)
        # if only one sample, fit a trivial model (constant)
        if ts.size == 1:
            self._const = float(y.ravel()[-1])
            self._t0 = float(ts.ravel()[-1])
            self._is_fitted = True
            return
        self.lr.fit(X, y)
        try:
            # MLP can fail for small datasets; wrap
            if ts.size >= 3:
                self.mlp.fit(X, y)
            else:
                # don't fit mlp for tiny datasets
                pass
        except Exception:
            pass
        self._is_fitted = True

    def predict(self, timestamps: np.ndarray):
        ts = np.asarray(timestamps, dtype=float).ravel()
        if not getattr(self, '_is_fitted', False):
            raise RuntimeError('Forecaster not fitted')
        if ts.size == 0:
            return np.array([])
        # if constant model
        if hasattr(self, '_const'):
            return np.full(ts.shape, float(self._const))
        # apply same normalization used at training
        if self._t0 is None:
            raise RuntimeError('Forecaster missing training offset')
        X = ((ts - self._t0) / self._scale).reshape(-1,1)
        lr_pred = self.lr.predict(X)
        try:
            mlp_pred = self.mlp.predict(X)
            return 0.5 * lr_pred + 0.5 * mlp_pred
        except Exception:
            return lr_pred

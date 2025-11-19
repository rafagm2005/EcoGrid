import numpy as np
from src.forecast import Forecaster


def test_forecaster_basic_predict():
    f = Forecaster()
    ts = np.array([1.0, 2.0, 3.0, 4.0])
    vals = np.array([10.0, 12.0, 14.0, 16.0])
    f.fit(ts, vals)
    future = np.array([5.0, 6.0])
    preds = f.predict(future)
    assert preds.shape == (2,)
    # esperar valores finitos e crescente
    assert np.all(np.isfinite(preds))
    assert preds[1] >= preds[0]


def test_forecaster_single_sample():
    f = Forecaster()
    ts = np.array([100.0])
    vals = np.array([42.0])
    f.fit(ts, vals)
    future = np.array([200.0, 300.0])
    preds = f.predict(future)
    # para um único ponto, predição deve ser constante igual ao valor observado
    assert preds.shape == (2,)
    assert np.allclose(preds, 42.0)

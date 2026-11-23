import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from axp import forecast as fc  # noqa: E402


def _toy(n=24):
    idx = pd.period_range("2018Q1", periods=n, freq="Q")
    season = np.tile([0.95, 1.0, 1.0, 1.05], n // 4)
    return pd.Series(100 * 1.02 ** np.arange(n) * season, index=idx)


def test_seasonal_naive_repeats_last_year():
    y = _toy()
    f = fc.seasonal_naive(y, 4)
    assert np.allclose(f.values, y.iloc[-4:].values)
    assert f.index[0] == y.index[-1] + 1


def test_yoy_carry_on_constant_growth_is_exact():
    y = _toy()
    f = fc.yoy_carry(y, 4)
    nxt = pd.period_range(y.index[-1] + 1, periods=4, freq="Q")
    truth = _toy(28).loc[nxt]
    assert np.allclose(f.values, truth.values)


def test_sarima_and_ets_run_and_are_positive():
    y = _toy()
    for f in (fc.ets(y, 4), fc.sarima(y, 4), fc.sarima(y, 4, covid_dummy=True)):
        assert len(f) == 4 and (f > 0).all()


def test_backtest_never_peeks():
    # if the forecast for a target could see the target, error would be ~0 everywhere
    y = _toy().to_frame("revenue_net")
    y["a"] = y["revenue_net"] * 0.5
    y["b"] = y["revenue_net"] * 0.3
    y["c"] = y["revenue_net"] * 0.2
    y.loc[y.index[-1], ["revenue_net", "a", "b", "c"]] *= 1.5   # shock the last point
    bt = fc.rolling_backtest(y, first_origin=str(y.index[-6]), components=("a", "b", "c"))
    last = bt[bt["target"] == str(y.index[-1])]
    assert (last["ape"] > 0.1).all()


def test_dm_test_sign():
    rng = np.random.default_rng(0)
    good, bad = rng.normal(0, 1, 40), rng.normal(0, 3, 40)
    stat, p = fc.diebold_mariano(good, bad)
    assert stat < 0 and p < 0.05

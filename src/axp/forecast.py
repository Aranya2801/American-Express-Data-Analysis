"""Quarterly revenue forecasting + rolling-origin backtest.

Kept deliberately simple. With 36 quarters (one of which is a pandemic) the
honest question is whether anything beats "same quarter last year, grown at
last year's rate", not which neural net wins.

All models work on log revenue so seasonality is multiplicative.
"""
import warnings

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

COVID_QUARTERS = pd.period_range("2020Q2", "2021Q1", freq="Q")


def _future_index(y, h):
    return pd.period_range(y.index[-1] + 1, periods=h, freq="Q")


# ---------------------------------------------------------------- baselines

def seasonal_naive(y, h):
    vals = [y.iloc[-4 + (k % 4)] for k in range(h)]
    return pd.Series(vals, index=_future_index(y, h))


def yoy_carry(y, h):
    """Same quarter last year x (1 + latest YoY growth). Roughly what a lot of
    sell-side spreadsheets do."""
    g = y.iloc[-1] / y.iloc[-5] - 1
    hist = list(y.values)
    out = []
    for _ in range(h):
        nxt = hist[-4] * (1 + g)
        hist.append(nxt)
        out.append(nxt)
    return pd.Series(out, index=_future_index(y, h))


# ---------------------------------------------------------------- models

def ets(y, h, return_fit=False):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ExponentialSmoothing(np.log(y.values), trend="add", damped_trend=True,
                                   seasonal="add", seasonal_periods=4).fit(optimized=True)
    fc = pd.Series(np.exp(fit.forecast(h)), index=_future_index(y, h))
    return (fc, fit) if return_fit else fc


def _covid_dummy(index):
    return pd.DataFrame({"covid": index.isin(COVID_QUARTERS).astype(float)}, index=index)


def sarima(y, h, covid_dummy=False, return_fit=False):
    """Airline model (0,1,1)(0,1,1)_4 on logs, optionally with a level-shift
    dummy for 2020Q2-2021Q1 so the pandemic doesn't get baked into the trend."""
    exog = _covid_dummy(y.index) if covid_dummy else None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = SARIMAX(np.log(y.values), exog=None if exog is None else exog.values,
                      order=(0, 1, 1), seasonal_order=(0, 1, 1, 4),
                      enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
    fidx = _future_index(y, h)
    fexog = _covid_dummy(fidx).values if covid_dummy else None
    pred = fit.get_forecast(h, exog=fexog)
    fc = pd.Series(np.exp(pred.predicted_mean), index=fidx)
    if return_fit:
        return fc, pred
    return fc


def bottom_up(components, h):
    """Forecast each revenue line on its own (ETS) and add them up."""
    parts = [ets(components[c], h) for c in components.columns]
    return sum(parts)


MODELS = {
    "Seasonal naive": lambda y, comp, h: seasonal_naive(y, h),
    "YoY carry-forward": lambda y, comp, h: yoy_carry(y, h),
    "ETS (damped, log)": lambda y, comp, h: ets(y, h),
    "SARIMA airline": lambda y, comp, h: sarima(y, h),
    "SARIMA + COVID dummy": lambda y, comp, h: sarima(y, h, covid_dummy=True),
    "Bottom-up ETS": lambda y, comp, h: bottom_up(comp, h),
}


# ---------------------------------------------------------------- backtest

def rolling_backtest(quarterly, first_origin="2021Q4", max_h=4, models=None,
                     target="revenue_net", components=("spend_services", "net_card_fees", "net_interest_income")):
    """Expanding-window backtest. Every model is refit at every origin using
    only data up to that origin."""
    models = models or MODELS
    y_all = quarterly[target]
    comp_all = quarterly[list(components)]
    last = y_all.index[-1]
    rows = []
    for origin in pd.period_range(first_origin, last - 1, freq="Q"):
        y = y_all.loc[:origin]
        comp = comp_all.loc[:origin]
        h = min(max_h, (last - origin).n)
        for name, fn in models.items():
            fc = fn(y, comp, h)
            for k, (p, f) in enumerate(fc.items(), start=1):
                a = y_all.loc[p]
                rows.append({"model": name, "origin": str(origin), "target": str(p), "h": k,
                             "forecast": f, "actual": a, "error": a - f,
                             "ape": abs(a - f) / a})
    return pd.DataFrame(rows)


def summarise(bt, benchmark="Seasonal naive"):
    """MAPE, bias and MAE relative to the benchmark at the same horizon.

    I dropped MASE: its usual scale (in-sample seasonal-naive MAE) is blown up
    by the 2020 quarters, which makes every model look great.
    """
    bt = bt.assign(abs_err=bt["error"].abs(), pct_err=bt["error"] / bt["actual"])
    g = bt.groupby(["model", "h"])
    out = pd.DataFrame({
        "n": g.size(),
        "MAPE_pct": g["ape"].mean() * 100,
        "bias_pct": g["pct_err"].mean() * 100,   # positive = forecast too low
        "MAE": g["abs_err"].mean(),
    }).reset_index()
    bench = out[out["model"] == benchmark].set_index("h")["MAE"]
    out["rel_MAE"] = out["MAE"] / out["h"].map(bench)
    return out


def diebold_mariano(e1, e2, h=1):
    """DM test on squared errors with the Harvey et al. (1997) small-sample fix.
    Negative stat => model 1 more accurate. Returns (stat, two-sided p)."""
    d = np.asarray(e1) ** 2 - np.asarray(e2) ** 2
    n = len(d)
    dbar = d.mean()
    gamma = [np.sum((d[k:] - dbar) * (d[:n - k] - dbar)) / n for k in range(h)]
    var = (gamma[0] + 2 * sum(gamma[1:])) / n
    stat = dbar / np.sqrt(var)
    stat *= np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    p = 2 * stats.t.sf(abs(stat), df=n - 1)
    return stat, p


def interval_coverage(quarterly, first_origin="2021Q4", max_h=4, level=0.8, target="revenue_net"):
    """How often the SARIMA prediction interval actually contains the outcome,
    with and without the COVID dummy."""
    y_all = quarterly[target]
    last = y_all.index[-1]
    rows = []
    for origin in pd.period_range(first_origin, last - 1, freq="Q"):
        y = y_all.loc[:origin]
        h = min(max_h, (last - origin).n)
        for dummy in (False, True):
            fc = forecast_with_intervals(y, h, covid_dummy=dummy, levels=(level,))
            lo, hi = fc[f"lo{int(level * 100)}"], fc[f"hi{int(level * 100)}"]
            for k, p in enumerate(fc.index, start=1):
                a = y_all.loc[p]
                rows.append({"covid_dummy": dummy, "h": k, "inside": lo[p] <= a <= hi[p],
                             "width_pct": (hi[p] - lo[p]) / fc.loc[p, "forecast"] * 100})
    df = pd.DataFrame(rows)
    return df.groupby(["covid_dummy", "h"]).agg(coverage=("inside", "mean"), n=("inside", "size"),
                                                median_width_pct=("width_pct", "median")).reset_index()


# ---------------------------------------------------------------- final forecast

def forecast_with_intervals(y, h=4, covid_dummy=True, levels=(0.8, 0.95)):
    fc, pred = sarima(y, h, covid_dummy=covid_dummy, return_fit=True)
    out = pd.DataFrame({"forecast": fc})
    for lv in levels:
        ci = pred.conf_int(alpha=1 - lv)
        with np.errstate(over="ignore"):   # early origins can have absurd upper bounds
            out[f"lo{int(lv * 100)}"] = np.exp(ci[:, 0])
            out[f"hi{int(lv * 100)}"] = np.exp(ci[:, 1])
    return out


def empirical_band(point, backtest, model, quantiles=(0.1, 0.9)):
    """Wrap a point forecast in a band built from the model's own backtest
    errors at each horizon. Cruder than a model interval, but it is at least
    calibrated to how wrong the model has actually been post-2021."""
    bt = backtest[backtest["model"] == model]
    pct_err = (bt["error"] / bt["forecast"]).groupby(bt["h"])
    lo_q, hi_q = pct_err.quantile(quantiles[0]), pct_err.quantile(quantiles[1])
    out = pd.DataFrame({"forecast": point})
    hs = range(1, len(point) + 1)
    out["lo"] = [point.iloc[k - 1] * (1 + lo_q[k]) for k in hs]
    out["hi"] = [point.iloc[k - 1] * (1 + hi_q[k]) for k in hs]
    return out

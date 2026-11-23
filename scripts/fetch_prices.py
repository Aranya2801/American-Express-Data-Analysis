"""Optional: pull AXP daily prices with yfinance and print a few return stats.

Not part of the main analysis (prices aren't needed for any of the results),
but handy for checking valuation multiples against the fundamentals.

    python scripts/fetch_prices.py            # AXP, 10 years
    python scripts/fetch_prices.py V MA COF   # other tickers
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import yfinance as yf
except ImportError:
    raise SystemExit("pip install yfinance")

OUT = Path(__file__).resolve().parents[1] / "data" / "prices"


def main(tickers):
    OUT.mkdir(parents=True, exist_ok=True)
    for t in tickers:
        hist = yf.Ticker(t).history(period="10y", auto_adjust=True)
        if hist.empty:
            print(f"{t}: no data (network blocked or bad ticker?)")
            continue
        hist.to_csv(OUT / f"{t}.csv")
        close = hist["Close"]
        r = np.log(close).diff().dropna()
        years = (close.index[-1] - close.index[0]).days / 365.25
        cagr = (close.iloc[-1] / close.iloc[0]) ** (1 / years) - 1
        dd = (close / close.cummax() - 1).min()
        print(f"{t}: {close.index[0].date()} -> {close.index[-1].date()}  "
              f"total-return CAGR {cagr:.1%}  ann. vol {r.std() * np.sqrt(252):.1%}  max drawdown {dd:.1%}")

        if t == "AXP":
            annual = pd.read_csv(OUT.parent / "axp_annual.csv", index_col="year")
            ye = close.groupby(close.index.year).last()
            # note: adjusted closes, so early-year P/E is understated a bit
            pe = (ye / annual["eps_diluted"]).dropna()
            print("  year-end P/E (adjusted close / diluted EPS):", pe.round(1).to_dict())


if __name__ == "__main__":
    main(sys.argv[1:] or ["AXP"])

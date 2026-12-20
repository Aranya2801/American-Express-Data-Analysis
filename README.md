# American Express: fees, spend and lending (2016–2025)

A study of how American Express makes money, how that has changed since 2016,
and how predictable it is. All the data is collected by hand from Amex's SEC
earnings exhibits, every number is traceable to a filing, and the analysis can be
re-run with one command.

**Live demo:** [interactive dashboard](https://raw.githack.com/Aranya2801/American-Express-Data-Analysis/main/dashboard/index.html) ·
**Full write-up:** [`report/findings.md`](report/findings.md) ·
**Notebook:** [`notebooks/amex_revenue_study.ipynb`](notebooks/amex_revenue_study.ipynb)

![Quarterly revenue by line](figures/fig01_revenue_mix.png)

## Questions

1. How has the revenue mix moved between spend-driven revenue, card fees and lending income?
2. Did the move toward fees make revenue less cyclical? COVID serves as the stress test.
3. Where did EPS growth come from: better margins, more revenue, or buybacks?
4. How well do simple models forecast quarterly revenue, and does that hold up on 2026 data they never saw?

## What I found

- **Fees and lending are taking over from spend.** Between 2019 and 2025, card
  fees grew 16% a year and net interest income 12%, against 6% for spend &
  services revenue. Their combined share of revenue rose from 29% to 38%. Fees per
  proprietary card doubled ($58 → $117), so this is mostly pricing and product
  mix, not just more cards.
- **Card fees are very stable.** In Q2 2020 spend revenue fell 40% year on year,
  while card fees *grew* 15%. YoY fee growth has a standard deviation of about 3
  points. If the same per-line shock hit the 2025 revenue mix, revenue would fall
  about 4 points less than it did with the 2019 mix.
- **Growth, not margin.** The pretax margin was 19.4% in 2019 and 19.1% in 2025.
  The extra fee revenue went back out as rewards and card benefits. Revenue growth
  explains about 77% of the EPS increase ($7.99 → $15.38) and buybacks about 27%.
- **Forecasting is harder than the backtest suggests.** A seasonal ARIMA had the
  lowest backtest error (2.2% one quarter ahead), but with only 16 test points a
  Diebold–Mariano test can't separate it from a simple "same quarter last year ×
  latest growth" rule. I froze the model at the end of 2025 and checked it against
  the Q1–Q3 2026 results: it came in 1.8–3.4% too low in every quarter. The naive
  rule and management's guidance were both closer.

| | |
|---|---|
| ![](figures/fig03_covid_shock.png) | ![](figures/fig05_eps_bridge.png) |
| ![](figures/fig10_backtest.png) | ![](figures/fig11_forecast_2026.png) |

## Data

| File | Contents |
|---|---|
| `data/axp_annual.csv` | 2016–2025, recast to the current revenue-recognition basis |
| `data/axp_quarterly.csv` | 2017Q1–2025Q4 (36 quarters) |
| `data/axp_segments.csv` | Segment revenue and pretax income, 2022–2025 |
| `data/peers.csv` | Visa, Mastercard, Capital One for context (2024–2025) |
| `data/axp_2026_actuals.csv` | Q1–Q3 2026, used **only** as a hold-out |
| `data/SOURCES.md` | The filing behind every number, plus definition changes to watch for |

Some series that look obvious aren't in the data on purpose. Amex changed how it
defines billed business (2021), discount and processed revenue (2022, 2025) and
write-off rates (2023), and joining those series across the breaks gives
misleading trends. `SOURCES.md` explains each one.

The tests in `tests/` check that the hand-typed numbers satisfy the accounting
identities: revenue = non-interest revenue + NII, pretax = revenue − provisions −
expenses, and the four quarters add up to the year. They all hold to the
million.

## Running it

Python 3.10+. On Windows (PowerShell):

```powershell
git clone https://github.com/Aranya2801/American-Express-Data-Analysis.git
cd American-Express-Data-Analysis
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python scripts/run_analysis.py   # rebuilds figures/, results/ and dashboard/data.js (~10 s)
python -m pytest                 # data + model tests
jupyter notebook notebooks/amex_revenue_study.ipynb
```

On macOS/Linux, use `source .venv/bin/activate` for the activate step.

`scripts/fetch_prices.py` is optional. It downloads price history through
yfinance and prints return and P/E stats. None of the results depend on it.

## Layout

```
data/          hand-collected CSVs + SOURCES.md
src/axp/       loading/validation, ratios & decompositions, forecasting, plot style
scripts/       run_analysis.py (everything), fetch_prices.py (optional)
notebooks/     the walkthrough, executed
results/       tables written by run_analysis.py (backtest errors, DM tests, forecast, ...)
figures/       charts written by run_analysis.py
report/        findings.md
dashboard/     static page; reads dashboard/data.js
tests/
```

## Methods in brief

- Revenue split into three stable lines; growth contribution and per-card unit economics.
- Same-quarter shock analysis for 2020, recovery time measured from the trough,
  and YoY growth volatility with and without 2020–21.
- Exact pretax-margin bridge (expense ratio + provision ratio) and a log
  decomposition of EPS growth.
- Rolling-origin, expanding-window backtest (origins 2021Q4–2025Q3, h = 1–4, every
  model refit at every origin) of seasonal naive, YoY carry-forward, damped ETS,
  SARIMA(0,1,1)(0,1,1)₄ with and without a COVID dummy, and a bottom-up ETS.
  Accuracy is measured with MAPE and bias, models are compared with the
  Diebold–Mariano test (Harvey correction), and the model-based prediction
  intervals are checked for coverage.
- One out-of-sample test on 2026 data that was published after the forecast date.

## Limitations

There are only 36 quarters, and one of them is a pandemic. All figures are GAAP,
so one-off gains are left in. Segment data starts in 2022. More detail is in
section 6 of the report.

## History

The first version of this repo (May 2026) used numbers from aggregator sites,
and many of them were wrong. For example, FY2025 revenue was listed as $80.5B
instead of $72.2B, and net interest income was off by about half. It also
included metrics with no source, such as NPS and spending-category splits. I
rebuilt the dataset from the filings and redid the analysis. The old figures are
still in the git history, and `data/SOURCES.md` lists what was wrong.

---

Not investment advice. American Express is a trademark of American Express
Company; this is an independent analysis and is not affiliated with the company.

Aranya Ghosh · [github.com/Aranya2801](https://github.com/Aranya2801) · [aranyaghosh.org](https://aranyaghosh.org)

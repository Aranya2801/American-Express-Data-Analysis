# Fees, Spend and Lending: How American Express's Revenue Model Changed, 2017–2025

*Aranya Ghosh — November 2026*

## Abstract

I rebuilt a 2016–2025 dataset of American Express financials by hand from the
company's SEC earnings exhibits and used it to answer four questions: how the
revenue mix has shifted, whether that shift made revenue less cyclical, where EPS
growth came from, and how well simple models can forecast quarterly revenue.

Revenue grew from $43.6B (2019) to $72.2B (2025), 8.8% a year. Card fees (16%
CAGR) and net interest income (12%) grew much faster than spend-driven revenue
(6%), and together went from 29% to 38% of revenue. Card fees were the only line
that grew through COVID (+15% YoY in Q2 2020, when spend revenue fell 40%). But
the pretax margin hardly moved (19.4% → 19.1%): the extra fee revenue was largely
spent on rewards and card benefits. About three quarters of the EPS increase came
from revenue growth and about a quarter from buybacks.

For forecasting, a seasonal ARIMA on logs had the lowest backtest error (2.2% MAPE
one quarter ahead), but it was not statistically distinguishable from a simple
"last year × latest growth" rule, and a forecast frozen at the end of 2025
under-predicted 2026 Q1–Q3 revenue by 1.8–3.4%. Management's guidance was more
accurate than any of the models.

## 1. Data

Source documents and caveats are listed in [`data/SOURCES.md`](../data/SOURCES.md).
In short:

- 36 quarters (2017Q1–2025Q4) and 10 years (2016–2025), all on the post-2018
  revenue-recognition basis (2016–2017 recast).
- Only line items with a stable definition are kept: card fees, total non-interest
  revenue, net interest income, provisions, expenses, net income, EPS, cards in
  force. "Spend & services" = non-interest revenue − card fees.
- Billed business is used only from 2020 (definition changed in 2021, 2020 recast).
- Write-off rates are excluded (definition changed in 2023); provisions / revenue
  and provisions / average loans are used instead.
- Data integrity is checked by unit tests: revenue = non-interest + NII,
  pretax = revenue − provisions − expenses, and quarters sum exactly to years.
  All identities hold to the dollar (million).
- Q1–Q3 2026 results are stored separately and used **only** as a hold-out.

An earlier version of this repository used aggregator data that was materially
wrong (e.g. FY2025 revenue of $80.5B instead of $72.2B). Those files were
removed; the differences are documented in `SOURCES.md`.

## 2. Revenue mix

| Share of revenue | 2017 | 2019 | 2025 |
|---|---|---|---|
| Spend & services | 74.1% | 70.9% | 62.1% |
| Card fees | 8.4% | 9.3% | 13.8% |
| Net interest income | 17.5% | 19.8% | 24.0% |

Of the $28.7B added between 2019 and 2025, spend & services contributed $14.0B
(49%), NII $8.7B (30%) and card fees $6.0B (21%).

Fee growth is mostly price and mix, not volume. Net card fees per proprietary
card went from $58 (2019) to $117 (2025) while proprietary cards grew 23%
(70.3M → 86.6M).

![Revenue mix](../figures/fig01_revenue_mix.png)
![Growth contribution](../figures/fig02_growth_contribution.png)

## 3. Resilience

Comparing Q2 2020 with Q2 2019:

| Line | Q2'20 vs Q2'19 | Quarters from trough back to 2019 level | Std. dev. of YoY growth 2018–25 | … excluding 2020–21 |
|---|---|---|---|---|
| Spend & services | −40.2% | 6 | 18.6 pts | 8.9 pts |
| Card fees | **+15.5%** | never fell | 3.4 pts | 3.3 pts |
| Net interest income | −9.2% | 5 | 14.5 pts | 8.4 pts |
| Total | −29.2% | 6 | 14.2 pts | 6.9 pts |

Applying the Q2 2020 line-by-line shocks to each year's mix, the 2019 mix implies
a 28.9% revenue drop and the 2025 mix a 25.0% drop. This is a mechanical what-if:
it assumes each line would react the same way again, and it ignores that a larger
loan book means larger credit losses in a downturn. Still, about 4 points of
cyclicality have been removed by the mix shift alone.

Credit provisions ran at ~8% of revenue before 2020, peaked at 25% in Q1 2020,
turned negative in 2021 (reserve releases) and have been 7–8% since 2023.
Provisions relative to average loans were 4.2% in 2019 and 3.6% in 2025.

![COVID shock](../figures/fig03_covid_shock.png)
![Credit](../figures/fig06_credit.png)

## 4. Margins and EPS

Pretax margin = 1 − expenses/revenue − provisions/revenue, so the change splits
exactly into two parts. Between 2019 and 2025 the expense ratio rose 1.2 points
and the provision ratio fell 0.9 points; the pretax margin went from 19.4% to 19.1%.

A log decomposition of diluted EPS ($7.99 → $15.38) using average diluted shares
of 830M (2019) and 696M (2025):

| Driver | Share of EPS growth |
|---|---|
| Revenue growth | 77% |
| Fewer shares (buybacks) | 27% |
| Pretax margin | −2% |
| Tax rate | −3% |
| Other (preferred dividends etc.) | +1% |

So the premium strategy bought **growth, not margin**. That matters for
valuation: the bull case rests on sustaining high-single-digit revenue growth,
because there is no evidence of operating leverage in this period.

![Margins](../figures/fig04_margins.png)
![EPS bridge](../figures/fig05_eps_bridge.png)

Segment margins (2022–2025) point the same way: US Consumer and Commercial sit
around 20% pretax, International improved from 6% to 12%, and the merchant/network
segment (GMNS) earns ~50%. The fastest-growing segments (USCS 13% CAGR, ICS 13%)
are not the highest-margin one.

![Segments](../figures/fig08_segments.png)
![Peers](../figures/fig09_peers.png)

## 5. Forecasting quarterly revenue

**Design.** Expanding window starting 2017Q1; forecast origins 2021Q4–2025Q3;
horizons 1–4 quarters; every model refit at every origin (16, 15, 14 and 13
forecasts per horizon). Models: seasonal naive; YoY carry-forward; damped
Holt-Winters on logs; SARIMA (0,1,1)(0,1,1)₄ on logs, with and without a
2020Q2–2021Q1 level-shift dummy; bottom-up ETS (each revenue line separately,
then summed).

**Mean absolute percentage error**

| Model | h=1 | h=2 | h=3 | h=4 |
|---|---|---|---|---|
| Seasonal naive | 12.4 | 11.7 | 10.9 | 10.2 |
| YoY carry-forward | 2.3 | **2.9** | 4.5 | 5.9 |
| ETS (damped, log) | 2.8 | 4.3 | 3.7 | 3.6 |
| Bottom-up ETS | 3.1 | 4.6 | 3.9 | 3.7 |
| SARIMA airline | **2.2** | 3.2 | **3.5** | **3.1** |
| SARIMA + COVID dummy | 3.4 | 5.4 | 4.4 | 3.9 |

![Backtest](../figures/fig10_backtest.png)

Observations:

1. SARIMA has the lowest error at three of four horizons and almost no bias
   (+0.2–0.4%). The ETS variants are biased low by 1–3.5%: having seen 2020 they
   keep damping a trend that did not slow down.
2. The Diebold–Mariano test (squared errors, h=1, Harvey correction) rejects
   equal accuracy only against seasonal naive (p < 0.001). Against ETS,
   bottom-up ETS, the COVID-dummy SARIMA and the YoY rule, p = 0.32–0.38. With
   16 forecasts, the honest conclusion is "several reasonable models perform
   about the same".
3. Forecasting the three revenue lines separately did not help.
4. The COVID dummy made point forecasts worse at every horizon.
5. Model-based 80% intervals covered the outcome 100% of the time and had a
   median width of 26–55% (17–32% with the dummy). They are useless here; 2020
   inflates the variance estimate. I use the empirical 10th–90th percentile of
   backtest errors instead.

**Out-of-sample check (2026).** Models frozen with data through 2025Q4:

| Quarter | Actual | SARIMA | Error | YoY rule | Error |
|---|---|---|---|---|---|
| 2026Q1 | 18,907 | 18,573 | +1.8% | 18,746 | +0.9% |
| 2026Q2 | 19,637 | 18,973 | +3.4% | 19,728 | −0.5% |
| 2026Q3 | 20,062 | 19,659 | +2.0% | 20,358 | −1.5% |

($ millions; positive error = forecast too low.)

All three actuals fell inside the empirical band, but SARIMA was low every
quarter. The full-year SARIMA forecast was $77.8B (+7.7%); the YoY rule gave
$79.8B (+10.5%); management guided to +9–10% ($78.7–79.5B). Q1–Q3 revenue came
in 10.1% above Q1–Q3 2025, so the guidance was the best forecast.

![2026 forecast](../figures/fig11_forecast_2026.png)

## 6. Limitations and next steps

- Small sample: 36 quarters including a pandemic. None of the forecast
  comparisons except "beats seasonal naive" is statistically solid.
- GAAP numbers; one-off gains are not removed.
- Hand-entered data — identity checks reduce, but don't eliminate, the risk of
  errors.
- Segments only from 2022.
- Next step I'd actually try: a driver-based model (billed business growth ×
  discount rate, loan growth × net interest yield, cards × fee per card) where
  each driver can be checked against what management says on earnings calls.
  The 2026 miss is mostly card fees and NII accelerating, which a driver model
  could at least represent.

## Reproducing

```
pip install -r requirements.txt
python scripts/run_analysis.py
python -m pytest
```

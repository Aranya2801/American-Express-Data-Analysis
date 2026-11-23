"""Rebuild every table in results/ and every chart in figures/ from data/.

    python scripts/run_analysis.py

Takes ~1-2 minutes, almost all of it the backtest (each model is refit at 16
origins).
"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from axp import load_actuals_2026, load_annual, load_peers, load_quarterly, load_segments  # noqa: E402
from axp import forecast as fc  # noqa: E402
from axp import metrics as m  # noqa: E402
from axp import plots as P  # noqa: E402
from axp.data import check_identities  # noqa: E402

FIG = ROOT / "figures"
RES = ROOT / "results"
FIG.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

# Average diluted shares (millions) from the Q4 earnings tables, used only for the EPS bridge
SHARES = {2019: 830, 2025: 696}
# FY2026 guidance given with Q4'25 results (30 Jan 2026): revenue growth of 9-10%
GUIDE_LO, GUIDE_HI = 0.09, 0.10
BEST_MODEL = "SARIMA airline"


def main():
    P.use_style()
    annual, q = load_annual(), load_quarterly()
    seg, peers, act26 = load_segments(), load_peers(), load_actuals_2026()

    problems = check_identities(annual, q)
    if problems:
        raise SystemExit("data problems:\n" + "\n".join(problems))

    ratios = m.add_ratios(annual)
    ratios.round(4).to_csv(RES / "ratios_annual.csv")
    summary = {}

    # ---- 1. revenue mix -------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(q))
    bottom = np.zeros(len(q))
    for col in m.LINES:
        ax.bar(x, q[col], bottom=bottom, width=0.82, color=P.LINE_COLORS[col],
               edgecolor=P.SURFACE, linewidth=1.5, label=m.LINE_LABELS[col])
        bottom += q[col].values
    ax.set_xticks(x[::4], [str(p.year) for p in q.index[::4]])
    P.billions(ax)
    ax.set_title("Quarterly revenue by line, 2017–2025")
    ax.legend(loc="upper left", ncol=3)
    P.source_note(fig)
    P.save(fig, FIG / "fig01_revenue_mix.png")

    mix = ratios.loc[[2017, 2019, 2025], ["spend_share", "fee_share", "nii_share"]]
    summary["mix"] = mix.round(3).to_dict(orient="index")

    # ---- 2. where 2019->2025 growth came from ---------------------------
    contrib, total = m.growth_contribution(annual, 2019, 2025)
    contrib.round(4).to_csv(RES / "growth_contribution_2019_2025.csv")
    summary["growth_2019_2025"] = {"total_change_musd": int(total),
                                   "revenue_cagr": m.cagr(annual.loc[2019, "revenue_net"], annual.loc[2025, "revenue_net"], 6),
                                   **contrib.round(4).to_dict(orient="index")}

    fig, ax = plt.subplots(figsize=(7, 4))
    start = annual.loc[2019, "revenue_net"]
    running = start
    labels = ["2019"] + list(contrib.index) + ["2025"]
    ax.bar(0, start, color=P.MUTED, width=0.6)
    for i, (name, row) in enumerate(contrib.iterrows(), start=1):
        col = [c for c in m.LINES if m.LINE_LABELS[c] == name][0]
        ax.bar(i, row["change_musd"], bottom=running, color=P.LINE_COLORS[col], width=0.6)
        ax.text(i, running + row["change_musd"] + 600, f"+${row['change_musd'] / 1000:.1f}B\n({row['share_of_growth']:.0%})",
                ha="center", va="bottom", fontsize=9, color=P.INK)
        running += row["change_musd"]
    ax.bar(4, running, color=P.MUTED, width=0.6)
    for i, v in [(0, start), (4, running)]:
        ax.text(i, v + 600, f"${v / 1000:.1f}B", ha="center", va="bottom", fontsize=9, color=P.INK)
    ax.set_xticks(range(5), labels)
    ax.set_ylim(0, running * 1.15)
    P.billions(ax)
    ax.set_title("Where the extra $28.7B of revenue came from (2019 → 2025)")
    P.source_note(fig)
    P.save(fig, FIG / "fig02_growth_contribution.png")

    # ---- 3. COVID shock -------------------------------------------------
    shock = m.shock_table(q)
    rec = {m.LINE_LABELS.get(c, "Total revenue"): m.recovery_quarters(q, c) for c in m.LINES + ["revenue_net"]}
    vol_all = m.growth_volatility(q)
    vol_ex = m.growth_volatility(q, exclude_covid=True)
    shock_df = pd.DataFrame({"q2_2020_vs_q2_2019": shock, "quarters_to_recover": pd.Series(rec),
                             "yoy_std_2018_2025": vol_all["std_yoy"], "yoy_std_ex_covid": vol_ex["std_yoy"],
                             "worst_yoy": vol_all["worst_yoy"]})
    shock_df.round(4).to_csv(RES / "covid_shock.csv")
    summary["covid"] = shock_df.round(4).to_dict(orient="index")

    fig, ax = plt.subplots(figsize=(8, 4))
    win = pd.period_range("2020Q1", "2021Q4", freq="Q")
    for col in m.LINES:
        base = [q.loc[pd.Period(f"2019Q{p.quarter}", freq="Q"), col] for p in win]
        idx = q.loc[win, col].values / np.array(base) * 100
        ax.plot(range(len(win)), idx, color=P.LINE_COLORS[col], marker="o", ms=5)
        ax.text(len(win) - 0.8, idx[-1], m.LINE_LABELS[col], va="center", fontsize=9, color=P.INK)
    ax.axhline(100, color=P.MUTED, lw=1, ls="--")
    ax.set_xticks(range(len(win)), [str(p) for p in win], fontsize=8)
    ax.set_xlim(-0.3, len(win) + 1.6)
    ax.set_ylabel("Same quarter of 2019 = 100")
    ax.set_title("Card fees never fell during COVID; spend revenue lost 40%")
    P.source_note(fig)
    P.save(fig, FIG / "fig03_covid_shock.png")

    # ---- 4. margin structure --------------------------------------------
    yrs = ratios.index
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharex=True)
    for ax, col, title in zip(axes, ["expense_ratio", "provision_ratio", "pretax_margin"],
                              ["Expenses / revenue", "Provisions / revenue", "Pretax margin"]):
        ax.plot(yrs, ratios[col], color=P.SERIES[0], marker="o", ms=5)
        ax.set_title(title)
        P.pct(ax)
        ax.set_xticks(yrs[::3])
    fig.suptitle("Margins have barely moved since 2018 — growth came from the top line", x=0.01, ha="left",
                 fontsize=12, fontweight="bold", y=1.04)
    P.source_note(fig)
    P.save(fig, FIG / "fig04_margins.png")

    mb = m.margin_bridge(annual, 2019, 2025)
    eb, eps_total = m.eps_bridge(annual, 2019, 2025, SHARES[2019], SHARES[2025])
    summary["margin_bridge_2019_2025"] = mb.round(4).to_dict()
    summary["eps_bridge_2019_2025"] = {"log_total": round(float(eps_total), 4),
                                       **{k: round(float(v), 4) for k, v in eb.items()},
                                       "share_of_eps_growth": (eb / eps_total).round(3).to_dict()}

    fig, ax = plt.subplots(figsize=(8, 2.4))
    parts = eb / eps_total
    colors = [P.SERIES[0], P.SERIES[3], P.SERIES[4], P.SERIES[2], P.MUTED]
    left = 0
    for (name, share), c in zip(parts.items(), colors):
        ax.barh(0, share, left=left, color=c, edgecolor=P.SURFACE, linewidth=2, height=0.5)
        if abs(share) > 0.06:
            ax.text(left + share / 2, 0, f"{name}\n{share:.0%}", ha="center", va="center", fontsize=9, color="white")
        left += share
    ax.set_yticks([])
    ax.grid(False)
    P.pct(ax, axis="x")
    ax.set_xlim(min(0, parts.min()) - 0.05, 1.05)
    small = ", ".join(f"{k} {v:+.0%}" for k, v in parts.items() if abs(v) <= 0.06)
    ax.set_title(f"EPS went from \\${annual.loc[2019, 'eps_diluted']:.2f} to \\${annual.loc[2025, 'eps_diluted']:.2f}: what explains the growth")
    P.source_note(fig, f"Share of log EPS growth. Not labelled: {small}.\nSource: Amex earnings tables; "
                       "average diluted shares 830M (2019) and 696M (2025).", y=-0.12)
    P.save(fig, FIG / "fig05_eps_bridge.png")

    # ---- 5. credit ------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 3.8))
    qr = q["provisions"] / q["revenue_net"]
    ax.bar(np.arange(len(q)), qr, color=[P.SERIES[7] if v < 0 else P.SERIES[0] for v in qr], width=0.8)
    ax.axhline(0, color=P.INK_2, lw=0.8)
    ax.set_xticks(np.arange(len(q))[::4], [str(p.year) for p in q.index[::4]])
    P.pct(ax)
    ax.set_title("Credit provisions as a share of revenue (negative = reserve releases)")
    P.source_note(fig)
    P.save(fig, FIG / "fig06_credit.png")
    summary["credit"] = {"provision_to_avg_loans": ratios["provision_to_loans"].round(4).dropna().to_dict(),
                         "worst_quarter": str(qr.idxmax()), "worst_quarter_ratio": round(float(qr.max()), 4)}

    # ---- 6. unit economics ----------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    fp = ratios["fee_per_prop_card"].dropna()
    axes[0].bar(fp.index, fp, color=P.SERIES[1], width=0.65)
    for yr, v in fp.items():
        axes[0].text(yr, v + 2, f"${v:.0f}", ha="center", fontsize=8, color=P.INK_2)
    axes[0].set_title("Net card fees per proprietary card")
    axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:.0f}"))
    sp = ratios["spend_per_card"].dropna()
    axes[1].bar(sp.index, sp / 1000, color=P.SERIES[0], width=0.65)
    axes[1].set_title("Billed business per card in force")
    axes[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:.0f}K"))
    axes[1].set_xticks(sp.index)
    P.source_note(fig, "Source: Amex earnings tables. Per-card = line / average of opening and closing cards. "
                       "Billed business only from 2020 (definition change).")
    P.save(fig, FIG / "fig07_unit_economics.png")
    summary["unit_economics"] = {"fee_per_prop_card": fp.round(1).to_dict(), "spend_per_card_usd": sp.round(0).to_dict()}

    # ---- 7. segments ----------------------------------------------------
    seg["pretax_margin"] = seg["pretax_income"] / seg["revenue_net"]
    piv_rev = seg.pivot(index="year", columns="segment", values="revenue_net")
    piv_mar = seg.pivot(index="year", columns="segment", values="pretax_margin")
    order = ["USCS", "CS", "ICS", "GMNS"]
    seg_cagr = {s: m.cagr(piv_rev.loc[2022, s], piv_rev.loc[2025, s], 3) for s in order}
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for i, s in enumerate(order):
        axes[0].bar(i, seg_cagr[s], color=P.SERIES[i], width=0.6)
        axes[0].text(i, seg_cagr[s] + 0.003, f"{seg_cagr[s]:.1%}", ha="center", fontsize=9)
        axes[1].plot(piv_mar.index, piv_mar[s], color=P.SERIES[i], marker="o", ms=5, label=s)
    axes[0].set_xticks(range(4), order)
    P.pct(axes[0])
    axes[0].set_title("Revenue CAGR by segment, 2022–2025")
    P.pct(axes[1])
    axes[1].set_xticks(piv_mar.index)
    axes[1].set_title("Pretax margin by segment")
    axes[1].legend(ncol=2, loc="center right")
    P.source_note(fig, "USCS = US Consumer, CS = Commercial, ICS = International Card, GMNS = Global Merchant & Network. "
                       "Segments exclude Corporate & Other.")
    P.save(fig, FIG / "fig08_segments.png")
    summary["segments"] = {"revenue_cagr_2022_2025": {k: round(v, 4) for k, v in seg_cagr.items()},
                           "pretax_margin": piv_mar.round(3).to_dict(orient="index")}

    # ---- 8. peers -------------------------------------------------------
    peers["nii_share"] = peers["net_interest_income_b"] / peers["revenue_b"]
    peers["net_margin"] = peers["net_income_b"] / peers["revenue_b"]
    peers["provision_share"] = peers["provisions_b"] / peers["revenue_b"]
    peers.round(4).to_csv(RES / "peers.csv", index=False)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for i, (tic, g) in enumerate(peers.groupby("ticker", sort=False)):
        ax.plot(g["nii_share"], g["net_margin"], color=P.SERIES[i], lw=1.2, marker="o", ms=8,
                markeredgecolor=P.SURFACE, markeredgewidth=2)
        last = g.iloc[-1]
        ax.annotate(f"{tic} {int(last.fiscal_year)}", (last.nii_share, last.net_margin), xytext=(8, 4),
                    textcoords="offset points", fontsize=9)
    P.pct(ax)
    P.pct(ax, axis="x")
    ax.grid(True, axis="both")
    ax.set_xlabel("Net interest income / revenue")
    ax.set_ylabel("Net income / revenue")
    ax.set_title("Amex sits between the networks and the lenders")
    P.source_note(fig, "Source: company filings, FY2024 → FY2025 (Visa fiscal year ends Sep). COF 2025 includes Discover.")
    P.save(fig, FIG / "fig09_peers.png")

    # ---- 9. backtest ----------------------------------------------------
    print("running backtest ...")
    bt = fc.rolling_backtest(q)
    bt.to_csv(RES / "backtest_errors.csv", index=False)
    bs = fc.summarise(bt)
    bs.round(4).to_csv(RES / "backtest_summary.csv", index=False)
    cov = fc.interval_coverage(q)
    cov.round(4).to_csv(RES / "interval_coverage.csv", index=False)

    h1 = bt[bt["h"] == 1].pivot(index="target", columns="model", values="error")
    dm = {}
    for other in h1.columns:
        if other == BEST_MODEL:
            continue
        stat, p = fc.diebold_mariano(h1[BEST_MODEL], h1[other])
        dm[other] = {"dm_stat": round(float(stat), 3), "p_value": round(float(p), 4)}
    pd.DataFrame(dm).T.to_csv(RES / "dm_tests_h1.csv")

    summary["backtest"] = {
        "origins": f"{bt['origin'].min()}–{bt['origin'].max()}",
        "mape_by_h": bs.pivot(index="model", columns="h", values="MAPE_pct").round(2).to_dict(orient="index"),
        "bias_by_h": bs.pivot(index="model", columns="h", values="bias_pct").round(2).to_dict(orient="index"),
        "dm_vs_best_h1": dm,
        "interval_coverage_80": cov.round(3).to_dict(orient="records"),
    }

    fig, ax = plt.subplots(figsize=(8, 4.2))
    piv = bs.pivot(index="h", columns="model", values="MAPE_pct")
    order_models = ["Seasonal naive", "YoY carry-forward", "ETS (damped, log)", "Bottom-up ETS",
                    "SARIMA airline", "SARIMA + COVID dummy"]
    width = 0.13
    for i, name in enumerate(order_models):
        ax.bar(piv.index + (i - 2.5) * width, piv[name], width=width * 0.92, color=P.SERIES[i], label=name)
    ax.set_xticks(piv.index, [f"{h} quarter{'s' if h > 1 else ''} ahead" for h in piv.index])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylabel("Mean absolute % error")
    ax.set_title("Rolling-origin backtest, forecasts made 2021Q4–2025Q3")
    ax.legend(ncol=3, loc="upper left", bbox_to_anchor=(0, -0.1))
    P.source_note(fig, "Expanding window from 2017Q1; every model refit at every origin. Lower is better.", y=-0.16)
    P.save(fig, FIG / "fig10_backtest.png")

    # ---- 10. 2026 forecast vs what actually happened ----------------------
    y = q["revenue_net"]
    point = fc.sarima(y, 4)
    band = fc.empirical_band(point, bt, BEST_MODEL)
    model_ci = fc.forecast_with_intervals(y, 4, covid_dummy=False, levels=(0.8,))
    yoy_pt = fc.yoy_carry(y, 4)
    out = band.join(model_ci[["lo80", "hi80"]].rename(columns={"lo80": "model_lo80", "hi80": "model_hi80"}))
    out["yoy_carry"] = yoy_pt
    out = out.join(act26["revenue_net"].rename("actual"))
    out["sarima_err_pct"] = (out["actual"] - out["forecast"]) / out["actual"] * 100
    out["yoy_err_pct"] = (out["actual"] - out["yoy_carry"]) / out["actual"] * 100
    out.index = out.index.astype(str)
    out.round(2).to_csv(RES / "forecast_2026.csv")

    fy25 = annual.loc[2025, "revenue_net"]
    summary["forecast_2026"] = {
        "made_with_data_through": "2025Q4",
        "model": BEST_MODEL,
        "fy2026_sarima": round(float(point.sum())), "fy2026_sarima_growth": round(float(point.sum() / fy25 - 1), 4),
        "fy2026_yoy_carry": round(float(yoy_pt.sum())), "fy2026_yoy_growth": round(float(yoy_pt.sum() / fy25 - 1), 4),
        "guidance_range": [round(fy25 * (1 + GUIDE_LO)), round(fy25 * (1 + GUIDE_HI))],
        "ytd_actual_q1_q3": int(act26["revenue_net"].sum()),
        "ytd_sarima_q1_q3": round(float(point.iloc[:3].sum())),
        "ytd_yoy_q1_q3": round(float(yoy_pt.iloc[:3].sum())),
        "quarters": out.round(1).to_dict(orient="index"),
    }

    fig, ax = plt.subplots(figsize=(9, 4.2))
    hist = y.loc["2022Q1":]
    xh = np.arange(len(hist))
    xf = np.arange(len(hist), len(hist) + 4)
    ax.plot(xh, hist.values, color=P.INK_2, marker="o", ms=4, label="Reported (through 2025Q4)")
    ax.fill_between(xf, band["lo"], band["hi"], color=P.SERIES[0], alpha=0.18, lw=0,
                    label="Backtest error band (10th–90th pct)")
    ax.plot(xf, point.values, color=P.SERIES[0], marker="o", ms=5, label=f"{BEST_MODEL} forecast")
    ax.plot(xf, yoy_pt.values, color=P.SERIES[1], ls="--", marker="o", ms=4, label="YoY carry-forward")
    ax.plot(xf[:len(act26)], act26["revenue_net"].values, ls="none", marker="D", ms=8, color=P.INK,
            markeredgecolor=P.SURFACE, markeredgewidth=1.5, label="2026 actual (not used in fitting)")
    ax.axvline(len(hist) - 0.5, color=P.MUTED, lw=1, ls=":")
    labels = [str(p) for p in hist.index] + [str(p) for p in point.index]
    ax.set_xticks(np.arange(len(labels))[::2], labels[::2], fontsize=8)
    P.billions(ax, decimals=0)
    ax.set_title("A forecast made in January 2026, checked against Q1–Q3 2026 results")
    ax.legend(loc="upper left", fontsize=8)
    P.source_note(fig)
    P.save(fig, FIG / "fig11_forecast_2026.png")

    with open(RES / "summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))

    write_dashboard_data(annual, ratios, q, seg, out)
    print("done -> figures/, results/, dashboard/data.js")


def write_dashboard_data(annual, ratios, q, seg, fc26):
    d = {
        "years": [int(y) for y in annual.index],
        "annual": {c: [None if pd.isna(v) else float(v) for v in annual[c]] for c in
                   ["revenue_net", "net_card_fees", "net_interest_income", "spend_services", "net_income",
                    "eps_diluted", "roe_pct", "provisions"]},
        "ratios": {c: [None if pd.isna(v) else round(float(v), 4) for v in ratios[c]] for c in
                   ["fee_share", "nii_share", "spend_share", "expense_ratio", "provision_ratio", "pretax_margin",
                    "fee_per_prop_card"]},
        "quarters": [str(p) for p in q.index],
        "quarterly": {c: [float(v) for v in q[c]] for c in
                      ["revenue_net", "net_card_fees", "net_interest_income", "spend_services", "provisions", "net_income"]},
        "segments": seg.drop(columns=["pretax_margin"], errors="ignore").to_dict(orient="records"),
        "forecast2026": fc26.reset_index().rename(columns={"index": "period"}).replace({np.nan: None}).to_dict(orient="records"),
    }
    (ROOT / "dashboard" / "data.js").write_text("// generated by scripts/run_analysis.py - don't edit by hand\n"
                                                 "window.AXP = " + json.dumps(d, indent=1) + ";\n")


if __name__ == "__main__":
    main()

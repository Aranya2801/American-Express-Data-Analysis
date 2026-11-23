"""Derived ratios and the decompositions used in the report."""
import numpy as np
import pandas as pd

LINES = ["spend_services", "net_card_fees", "net_interest_income"]
LINE_LABELS = {
    "spend_services": "Spend & services",
    "net_card_fees": "Card fees",
    "net_interest_income": "Net interest income",
}


def cagr(start, end, years):
    return (end / start) ** (1 / years) - 1


def add_ratios(annual):
    df = annual.copy()
    rev = df["revenue_net"]
    df["fee_share"] = df["net_card_fees"] / rev
    df["nii_share"] = df["net_interest_income"] / rev
    df["spend_share"] = df["spend_services"] / rev
    df["expense_ratio"] = df["total_expenses"] / rev
    df["provision_ratio"] = df["provisions"] / rev
    df["pretax_margin"] = df["pretax_income"] / rev
    df["net_margin"] = df["net_income"] / rev
    df["tax_rate"] = 1 - df["net_income"] / df["pretax_income"]

    # per-card numbers use the average of opening and closing card counts
    avg_prop = df["proprietary_cards_m"].rolling(2).mean()
    df["fee_per_prop_card"] = df["net_card_fees"] / avg_prop          # $ per card ($M / M cards)
    avg_loans = df["card_member_loans_b"].rolling(2).mean()
    df["provision_to_loans"] = df["provisions"] / (avg_loans * 1000)
    df["nii_to_loans"] = df["net_interest_income"] / (avg_loans * 1000)

    # billed business per card only makes sense within one definition
    current = df["billed_business_def"] == "current"
    avg_cif = df["cards_in_force_m"].rolling(2).mean()
    df["spend_per_card"] = np.where(current, df["billed_business_b"] * 1e3 / avg_cif, np.nan)  # $K
    return df


def growth_contribution(annual, start, end):
    """Split the change in revenue between two years into the three lines."""
    d = annual.loc[end, LINES] - annual.loc[start, LINES]
    total = annual.loc[end, "revenue_net"] - annual.loc[start, "revenue_net"]
    out = pd.DataFrame({
        "change_musd": d,
        "share_of_growth": d / total,
        "line_cagr": [cagr(annual.loc[start, c], annual.loc[end, c], end - start) for c in LINES],
    })
    out.index = [LINE_LABELS[c] for c in out.index]
    return out, total


def yoy(quarterly, cols=None):
    cols = cols or LINES + ["revenue_net"]
    return quarterly[cols].pct_change(4)


def shock_table(quarterly, shock="2020Q2", base="2019Q2"):
    """Same-quarter change for each line during the worst COVID quarter."""
    q = quarterly
    rows = {}
    for c in LINES + ["revenue_net"]:
        rows[LINE_LABELS.get(c, "Total revenue")] = q.loc[shock, c] / q.loc[base, c] - 1
    return pd.Series(rows, name=f"{shock} vs {base}")


def recovery_quarters(quarterly, col, base_year=2019, window=("2020Q1", "2021Q4")):
    """Quarters from the COVID trough until the line is back above the same
    quarter of 2019. 0 means it never dropped below its 2019 level."""
    q = quarterly[col]
    span = q.loc[window[0]:window[1]]
    ref = pd.Series([q[pd.Period(f"{base_year}Q{p.quarter}", freq="Q")] for p in span.index], index=span.index)
    rel = span / ref
    if (rel >= 1).all():
        return 0
    trough = rel.idxmin()
    for p in q.loc[trough:].index:
        if q[p] >= q[pd.Period(f"{base_year}Q{p.quarter}", freq="Q")]:
            return (p - trough).n
    return None


def growth_volatility(quarterly, start="2018Q1", end="2025Q4", exclude_covid=False):
    g = yoy(quarterly).loc[start:end]
    if exclude_covid:
        g = g.drop(pd.period_range("2020Q1", "2021Q4", freq="Q"), errors="ignore")
    out = pd.DataFrame({"mean_yoy": g.mean(), "std_yoy": g.std(), "worst_yoy": g.min()})
    out.index = [LINE_LABELS.get(c, "Total revenue") for c in out.index]
    return out


def margin_bridge(annual, start, end):
    """Change in pretax margin explained by expense ratio and provision ratio (they add up exactly)."""
    r = add_ratios(annual)
    return pd.Series({
        "pretax margin (start)": r.loc[start, "pretax_margin"],
        "expense ratio change": -(r.loc[end, "expense_ratio"] - r.loc[start, "expense_ratio"]),
        "provision ratio change": -(r.loc[end, "provision_ratio"] - r.loc[start, "provision_ratio"]),
        "pretax margin (end)": r.loc[end, "pretax_margin"],
    })


def eps_bridge(annual, start, end, shares_start, shares_end):
    """Log-decompose EPS growth into revenue growth, margin, tax and buybacks.

    Share counts are average diluted shares from the earnings tables (they are
    not in the CSV because I only have them for a few years). The 'other'
    term catches preferred dividends / participating securities.
    """
    a = annual
    parts = {
        "revenue growth": np.log(a.loc[end, "revenue_net"] / a.loc[start, "revenue_net"]),
        "pretax margin": np.log((a.loc[end, "pretax_income"] / a.loc[end, "revenue_net"]) /
                                (a.loc[start, "pretax_income"] / a.loc[start, "revenue_net"])),
        "tax rate": np.log((a.loc[end, "net_income"] / a.loc[end, "pretax_income"]) /
                           (a.loc[start, "net_income"] / a.loc[start, "pretax_income"])),
        "share count": -np.log(shares_end / shares_start),
    }
    total = np.log(a.loc[end, "eps_diluted"] / a.loc[start, "eps_diluted"])
    parts["other"] = total - sum(parts.values())
    s = pd.Series(parts)
    return s, total

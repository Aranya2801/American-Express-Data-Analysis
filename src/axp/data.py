"""Loading + light validation of the hand-collected Amex data.

Everything is in $ millions unless the column says otherwise. See data/SOURCES.md
for where each number came from.
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read(name, data_dir=None):
    return pd.read_csv(Path(data_dir or DATA_DIR) / name)


def load_annual(data_dir=None):
    df = _read("axp_annual.csv", data_dir)
    # spend & services = everything non-interest except card fees
    # (discount revenue + service fees + processed revenue; those three
    #  get reshuffled between each other every few years so I keep them together)
    df["spend_services"] = df["non_interest_revenue"] - df["net_card_fees"]
    return df.set_index("year")


def load_quarterly(data_dir=None):
    df = _read("axp_quarterly.csv", data_dir)
    df["period"] = pd.PeriodIndex(df["period"], freq="Q")
    df = df.set_index("period").sort_index()
    df["spend_services"] = df["non_interest_revenue"] - df["net_card_fees"]
    return df


def load_segments(data_dir=None):
    return _read("axp_segments.csv", data_dir)


def load_peers(data_dir=None):
    return _read("peers.csv", data_dir)


def load_actuals_2026(data_dir=None):
    df = _read("axp_2026_actuals.csv", data_dir)
    df["period"] = pd.PeriodIndex(df["period"], freq="Q")
    return df.set_index("period")


def check_identities(annual, quarterly, tol=1):
    """Return a list of problems (empty list = data is internally consistent)."""
    problems = []

    for name, df in [("annual", annual), ("quarterly", quarterly)]:
        gap = df["revenue_net"] - df["non_interest_revenue"] - df["net_interest_income"]
        for idx in gap[gap.abs() > tol].index:
            problems.append(f"{name} {idx}: revenue != non-interest + NII")

    gap = annual["revenue_net"] - annual["provisions"] - annual["total_expenses"] - annual["pretax_income"]
    for idx in gap[gap.abs() > tol].index:
        problems.append(f"annual {idx}: pretax != revenue - provisions - expenses")

    cols = ["revenue_net", "net_card_fees", "non_interest_revenue", "net_interest_income",
            "provisions", "total_expenses", "net_income"]
    qsum = quarterly[cols].groupby(quarterly.index.year).sum()
    qcount = quarterly.groupby(quarterly.index.year).size()
    for year in qsum.index:
        if qcount[year] != 4 or year not in annual.index:
            continue
        diff = (qsum.loc[year] - annual.loc[year, cols]).abs()
        for col in diff[diff > tol].index:
            problems.append(f"{year} {col}: quarters sum to {qsum.loc[year, col]}, annual says {annual.loc[year, col]}")

    return problems

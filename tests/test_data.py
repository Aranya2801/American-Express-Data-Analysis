"""Sanity checks on the hand-entered numbers. Every value was typed in from a
PDF/HTML table, so the accounting identities are the main defence against typos."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from axp import load_annual, load_quarterly, load_segments  # noqa: E402
from axp.data import check_identities  # noqa: E402
from axp import metrics  # noqa: E402


@pytest.fixture(scope="module")
def annual():
    return load_annual()


@pytest.fixture(scope="module")
def quarterly():
    return load_quarterly()


def test_identities_hold(annual, quarterly):
    assert check_identities(annual, quarterly) == []


def test_quarters_are_complete_and_ordered(quarterly):
    expected = pd.period_range("2017Q1", "2025Q4", freq="Q")
    assert list(quarterly.index) == list(expected)


def test_known_headline_numbers(annual):
    # straight from the Q4'25 release
    assert annual.loc[2025, "revenue_net"] == 72229
    assert annual.loc[2025, "eps_diluted"] == 15.38
    assert annual.loc[2025, "net_card_fees"] == 9993


def test_segments_below_total(annual):
    seg = load_segments()
    by_year = seg.groupby("year")["revenue_net"].sum()
    for y, v in by_year.items():
        # Corporate & Other is negative, so segments can sum slightly above the total,
        # but never by more than a few percent
        assert abs(v / annual.loc[y, "revenue_net"] - 1) < 0.05


def test_billed_business_definition_flag(annual):
    assert set(annual["billed_business_def"]) == {"legacy", "current"}
    assert (annual.loc[2020:, "billed_business_def"] == "current").all()


def test_growth_contribution_adds_up(annual):
    contrib, total = metrics.growth_contribution(annual, 2019, 2025)
    assert contrib["change_musd"].sum() == total
    assert contrib["share_of_growth"].sum() == pytest.approx(1.0)


def test_margin_bridge_adds_up(annual):
    b = metrics.margin_bridge(annual, 2019, 2025)
    assert b["pretax margin (start)"] + b["expense ratio change"] + b["provision ratio change"] == \
        pytest.approx(b["pretax margin (end)"])

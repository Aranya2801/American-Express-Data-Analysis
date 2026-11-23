"""Shared matplotlib style. Light background, one y-axis per chart, thin marks."""
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
MUTED = "#9a9893"

# fixed order: blue, orange, aqua, yellow, magenta, green, violet, red
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]

# revenue lines always get the same colour across every figure
LINE_COLORS = {
    "spend_services": SERIES[0],
    "net_card_fees": SERIES[1],
    "net_interest_income": SERIES[2],
}


def use_style():
    mpl.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK_2,
        "axes.titlecolor": INK,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "font.size": 10,
        "font.family": "DejaVu Sans",
        "legend.frameon": False,
        "legend.fontsize": 9,
        "lines.linewidth": 2,
        "figure.dpi": 110,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
    })


def billions(ax, axis="y", decimals=0):
    fmt = mticker.FuncFormatter(lambda v, _: f"${v / 1000:,.{decimals}f}B")
    a = ax.yaxis if axis == "y" else ax.xaxis
    a.set_major_locator(mticker.MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
    a.set_major_formatter(fmt)


def pct(ax, axis="y", decimals=0):
    fmt = mticker.PercentFormatter(1.0, decimals=decimals)
    a = ax.yaxis if axis == "y" else ax.xaxis
    a.set_major_locator(mticker.MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
    a.set_major_formatter(fmt)


def source_note(fig, text="Source: American Express 8-K earnings tables (Exhibit 99.2); author's calculations.", y=-0.02):
    fig.text(0.01, y, text, fontsize=8, color=MUTED, ha="left")


def save(fig, path):
    fig.savefig(path)
    plt.close(fig)

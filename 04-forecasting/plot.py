"""Step 1: draw one forecast next to what really happened.

    uv run plot.py                        # writes out/forecast.png
    uv run plot.py --data dwell --series CSX --back 30
"""

import argparse
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from data import DATASETS, OUT, load
from models import MIDDLE, chronos

BLUE, INK, MUTED = "#257de0", "#191919", "#666666"
HORIZON = 12


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", choices=tuple(DATASETS), default="shops")
    p.add_argument("--series", help="shop or railroad (default: the first)")
    p.add_argument("--back", type=int, default=HORIZON, help="stand this many weeks before the end")
    a = p.parse_args()
    table = load(a.data)
    name = a.series or next(iter(table))
    if name not in table:
        sys.exit(f"No series {name!r}. Choose from: {', '.join(table)}")
    series, cut = table[name], len(table[name]) - a.back
    if a.back < HORIZON or cut < 26:
        sys.exit(f"--back must be between {HORIZON} and {len(series) - 26}")
    forecast = chronos([series.to_numpy()[:cut]], HORIZON)[0]
    weeks = series.index[cut:cut + HORIZON]
    shown = series.iloc[max(0, cut - 78):cut + HORIZON]

    fig, ax = plt.subplots(figsize=(10, 4.5), dpi=150)
    ax.fill_between(weeks, forecast[:, 0], forecast[:, -1], color=BLUE, alpha=0.18, linewidth=0,
                    label="80% range")
    ax.plot(weeks, forecast[:, MIDDLE], color=BLUE, linewidth=2, label="Middle forecast")
    ax.plot(shown.index, shown, color=INK, linewidth=1.5, label="What happened")
    ax.axvline(series.index[cut - 1], color=MUTED, linewidth=1, linestyle=(0, (3, 3)))
    ax.annotate("the model sees\nnothing after this", (series.index[cut - 1], 1), xycoords=("data", "axes fraction"),
                xytext=(-6, -4), textcoords="offset points", ha="right", va="top", color=MUTED, fontsize=9)
    ax.set_title(f"{name}: {DATASETS[a.data]}", loc="left", color=INK, fontsize=12, pad=26)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncols=3, frameon=False, labelcolor=MUTED, fontsize=9, borderaxespad=0.2)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(bottom=0, top=max(shown.max(), forecast.max()) * 1.18)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.tick_params(colors=MUTED, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#cccccc")
    fig.tight_layout()
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "forecast.png")
    print(f"Open {OUT / 'forecast.png'}")


if __name__ == "__main__":
    main()

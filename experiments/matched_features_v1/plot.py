"""Optional plot for the report. Requires Matplotlib."""

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parent


def draw(folder, output):
    with (folder / "rates.csv").open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["cue"] == "noisy"]
    panels = [
        ("97 features per method", [
            ("hme97", "HME phase", "#ad451e", "solid"),
            ("real97", "Real products", "#007369", "solid"),
            ("real201", "201-feature reference", "#405775", "dashed")]),
        ("194 real inputs per decoder", [
            ("phase194", "Phase components", "#ad451e", "solid"),
            ("real194", "Real products", "#007369", "solid")]),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.15), sharey=True)
    fig.subplots_adjust(left=.073, right=.985, bottom=.16, top=.76, wspace=.10)
    for ax, (title, models) in zip(axes, panels):
        ax.set_title(title, loc="left", pad=46, fontsize=14, color="#122d43", weight="bold")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#d9e3e7", linewidth=.8)
        ax.axhline(.9, color="#6b8196", linewidth=1, dashes=(3, 3))
        for model, label, color, style in models:
            series = {int(r["n"]): float(r["exact"]) for r in rows if r["method"] == model}
            ax.plot(list(series), list(series.values()), color=color, lw=2.4,
                    linestyle=style, label=label)
        ax.set_xlim(32, 256)
        ax.set_ylim(-.02, 1.03)
        ax.set_xticks(range(32, 257, 32))
        ax.set_yticks([0, .25, .5, .75, .9, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.set_xlabel("Memories written", color="#30495d", labelpad=6)
        ax.tick_params(length=0, colors="#405775", pad=6)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#adc0c8")
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.02), ncol=len(models),
                  frameon=False, fontsize=9.3, borderaxespad=0, handlelength=1.8,
                  columnspacing=1.15, handletextpad=.45)
    axes[0].set_ylabel("Exact 64-bit recall", color="#30495d", labelpad=8)
    fig.savefig(output, dpi=180, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    draw(ROOT/"evidence", args.out)

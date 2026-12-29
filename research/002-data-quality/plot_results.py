"""Generate an evidence figure from computed summaries (requires matplotlib)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(results_dir: Path, output: Path) -> None:
    c, x = [json.loads((results_dir / f"{n}_summary.json").read_text())
            for n in ("clean", "challenge")]
    total = x["expected_keys"]
    if c["expected_keys"] != total:
        raise ValueError("The control and challenge must have the same planned denominator.")
    counts = [x["missing_keys"], x["duplicate_keys"], x["invalid_payload_keys"]]
    if sum(counts) != total - x["usable_keys"]:
        raise ValueError("Non-usable key accounting does not reconcile.")

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.spines.bottom": False,
                         "text.color": "#142b3a", "axes.labelcolor": "#516373",
                         "xtick.color": "#516373", "ytick.color": "#142b3a"})
    navy, teal, grey = "#142b3a", "#147d83", "#e7edf1"
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 5.4),
                                gridspec_kw={"width_ratios": [1.1, 1]})
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(left=.18, right=.95, top=.75, bottom=.22, wspace=.80)
    fig.text(.06, .94, "Data quality audit | synthetic challenge", fontsize=20, fontweight="bold", color=navy)
    fig.text(.06, .885, f"PUB-002   •   Two fictional instruments   •   {total} expected minute keys per fixture",
             fontsize=10.5, color="#516373")
    ax.set_title("Usable keys / planned grid", loc="left", fontsize=13, fontweight="bold", pad=15)
    ys = [1, 0]
    for y, row in zip(ys, (c, x)):
        ax.barh(y, total, height=.42, color=grey, zorder=1)
        ax.barh(y, row["usable_keys"], height=.42, color=teal, zorder=2)
        ax.text(row["usable_keys"] / 2, y, f'{row["usable_keys"]} / {total}',
                color="white", ha="center", va="center", fontweight="bold")
        ax.text(total + total * .025, y, f'{row["usable_coverage_pct"]:.1f}%',
                ha="left", va="center", color=navy, fontweight="bold")
    ax.set_yticks(ys, ["Clean control", "Challenge"])
    ax.set_ylim(-.6, 1.65)
    ax.set_xlim(0, total * 1.26)
    ax.set_xticks([0, total // 2, total])
    ax.set_xlabel("Expected minute keys", labelpad=10)
    ax.tick_params(length=0)
    ax.axvline(total, color="#8ba0ac", linewidth=.9, linestyle="--", zorder=0)
    bx.set_title(f"Challenge: {sum(counts)} non-usable keys", loc="left",
                 fontsize=13, fontweight="bold", pad=15)
    colors = ["#b56c25", "#7d659c", "#b94c49"]
    labels = ["Missing", "Duplicate", "Invalid payload"]
    for y, value, color in zip([2, 1, 0], counts, colors):
        bx.barh(y, value, height=.42, color=color)
        bx.text(value + .15, y, str(value), ha="left", va="center", fontweight="bold", color=navy)
    bx.set_ylim(-.6, 2.6)
    bx.set_xlim(0, max(counts) + 1.5)
    bx.set_yticks([2, 1, 0], labels)
    bx.set_xticks(range(0, max(counts) + 1, 2))
    bx.set_xlabel("Distinct expected keys", labelpad=10)
    bx.tick_params(length=0)
    fig.text(.06, .10, f"Key counts are mutually exclusive. {x['rejected_records']} rejected source records are a separate measure.",
             color="#516373", fontsize=10)
    fig.text(.06, .06, "Designed synthetic fixture; no real market observations or performance inference.",
             color="#516373", fontsize=10)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160, facecolor=fig.get_facecolor(), metadata={"Software": "QuantLab PUB-002"})
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("figures/data_quality.png"))
    args = parser.parse_args()
    plot(args.results_dir, args.output)


if __name__ == "__main__":
    main()

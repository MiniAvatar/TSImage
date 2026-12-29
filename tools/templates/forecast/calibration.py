import argparse
import csv
import hashlib
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np


ROOT = Path(__file__).resolve().parent
NAME = Path(__file__).stem
EXAMPLE = "7268a57cf98e67fa5a0af39a08f457abbea49e2a356f458707b2d067c44cbe9f"
INK, MUTED, GRID = "#19283F", "#52657D", "#DCE4EE"
BLUE, TEAL, ORANGE = "#3456C4", "#0C8C85", "#E57741"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8,
    "axes.labelsize": 8, "axes.labelcolor": INK, "text.color": INK,
    "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": .65, "axes.edgecolor": "#9AAAC0",
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.major.width": .6, "ytick.major.width": .6, "axes.axisbelow": True,
    "axes.formatter.useoffset": False, "legend.frameon": False,
    "figure.facecolor": "white", "savefig.facecolor": "white",
    "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": NAME,
    "text.parse_math": False, "lines.solid_capstyle": "round",
})


def options():
    parser = argparse.ArgumentParser(description="Render " + NAME + " as PDF, SVG and PNG.")
    parser.add_argument("input", type=Path, nargs="?")
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--csv", type=Path, help="Custom UTF-8 input CSV.")
    parser.add_argument("--out", type=Path, help="Output directory.")
    parser.add_argument("--simulated", action="store_true", help="Mark your own simulated inputs.")
    parser.add_argument("--bins", type=int, default=16, help="Number of equal-width PIT bins.")
    args = parser.parse_args()
    if (args.input and args.csv) or (args.destination and args.out):
        parser.error("Choose positional arguments or named options for each path.")
    args.csv = args.csv or args.input or ROOT / (NAME + ".csv")
    args.out = args.out or args.destination or ROOT
    return args


def load(path):
    raw = path.read_text(encoding="utf-8-sig")
    rows = csv.DictReader(io.StringIO(raw))
    header = rows.fieldnames or []
    if not header or len(set(header)) != len(header):
        raise ValueError("Missing header or duplicate column names.")
    records = list(rows)
    if not records or any(None in row or None in row.values() for row in records):
        raise ValueError("Expected a rectangular CSV with at least one data row.")
    return header, records, hashlib.sha256(raw.strip().encode()).hexdigest() == EXAMPLE


def rectangle(fig, name, left, bottom, width, height):
    w, h = fig.get_size_inches() * 72
    ax = fig.add_axes([left/w, bottom/h, width/w, height/h])
    ax.set_gid(name)
    return ax


def label(fig, x, y, title, size=8, color=INK, bold=False, align="left"):
    w, h = fig.get_size_inches() * 72
    return fig.text(x/w, y/h, title, ha=align, va="center", fontsize=size,
                    fontweight="bold" if bold else "normal", color=color)


def save(fig, out, demo):
    if demo:
        label(fig, 461, 11, "Simulated data", 6.6, MUTED, align="right")
    out.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "svg", "pdf"):
        filename = out / (NAME + "." + suffix)
        fig.savefig(filename, dpi=300)
        print(filename)
    plt.close(fig)


def read_pit(path):
    header, rows, demo = load(path)
    if not {"model", "pit"}.issubset(header):
        raise ValueError("Expected the columns model and pit.")
    values = {}
    for row in rows:
        model = row["model"].strip()
        pit = float(row["pit"])
        if not model or not 0 <= pit <= 1:
            raise ValueError("Use a nonempty model name and a PIT value in [0, 1].")
        values.setdefault(model, []).append(pit)
    return {name: np.asarray(u) for name, u in values.items()}, demo


def draw(args):
    pit, demo = read_pit(args.csv)
    if not 2 <= args.bins <= 100:
        raise ValueError("--bins must be between 2 and 100.")
    levels = np.arange(1, 20) / 20
    bins = np.linspace(0, 1, args.bins + 1)
    counts = {m: np.histogram(u, bins=bins, density=True)[0] for m, u in pit.items()}
    ymax = max(max(a) for a in counts.values()) * 1.13
    top = 54
    stride = 118
    height = top + 83 + stride*(len(pit)-1) + 45
    fig = plt.figure(figsize=(480/72, height/72))
    label(fig, 52, height-21, "a", 9.5, BLUE, True)
    label(fig, 64, height-21, "PIT distribution", 9, INK, True)
    label(fig, 278, height-21, "b", 9.5, BLUE, True)
    label(fig, 290, height-21, "Interval coverage", 9, INK, True)
    key = rectangle(fig, "ideal-reference", 413, height-24, 18, 6)
    key.axhline(.5, color=MUTED, ls=(0, (3, 2)), lw=1.1)
    key.set_axis_off()
    label(fig, 435, height-21, "Ideal", 7.6, MUTED)
    for row, (model, u) in enumerate(pit.items()):
        bottom = height-top-stride*row-83
        hist = rectangle(fig, f"pit-{row+1}", 52, bottom, 176, 83)
        cover = rectangle(fig, f"coverage-{row+1}", 278, bottom, 181, 83)
        color = [BLUE, TEAL, "#C46232", "#674BB5"][row % 4]
        coverage = np.mean((np.abs(2*u[:, None]-1) <= levels[None, :] + 1e-13), axis=0)
        label(fig, 52, bottom+94, model, min(8.2, 199/max(1, len(model))), color, True)
        label(fig, 228, bottom+94, f"n = {len(u):,}", 7.3, MUTED, align="right")
        label(fig, 278, bottom+94, "At 90% nominal coverage", 7.5, MUTED)
        label(fig, 459, bottom+94, f"{coverage[-2]:.1%} observed", 7.7, color, True, "right")
        hist.bar(bins[:-1], counts[model], align="edge", width=np.diff(bins),
                 edgecolor="white", color=color, alpha=.83, linewidth=.7)
        hist.axhline(1, lw=2.1, color="white", alpha=.9)
        hist.axhline(1, color=MUTED, ls=(0, (3, 2)), lw=1.1)
        hist.set_ylabel("Density")
        hist.set_xticks(np.linspace(0, 1, 6))
        hist.set_xlim(0, 1)
        hist.set_ylim(0, ymax)
        hist.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
        hist.grid(axis="y", linewidth=.5, color=GRID)
        cover.fill_between(levels, levels, coverage, color=color, alpha=.1, lw=0)
        cover.plot([0, 1], [0, 1], color=MUTED, ls=(0, (3, 2)), lw=1)
        cover.plot(levels, coverage, color=color, linewidth=1.25,
                   marker="o", ms=3.1, markeredgecolor="white", markeredgewidth=.45)
        cover.vlines(.90, 0, coverage[-2], colors=ORANGE, lw=.85, linestyles=(0, (2, 2)))
        cover.scatter([.90], [coverage[-2]], color=ORANGE, s=22, zorder=5,
                      edgecolors="white", linewidth=.75)
        cover.set_ylabel("Observed")
        cover.set_xlim(0, 1)
        cover.set_ylim(0, 1)
        cover.grid(linewidth=.5, color=GRID)
        cover.set_xticks(np.linspace(0, 1, 6))
        cover.set_yticks(np.linspace(0, 1, 5))
        cover.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        cover.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        if row == len(pit)-1:
            hist.set_xlabel("PIT value")
            cover.set_xlabel("Nominal coverage")
        else:
            hist.tick_params(labelbottom=False)
            cover.tick_params(labelbottom=False)
    save(fig, args.out, demo or args.simulated)


if __name__ == "__main__":
    try:
        draw(options())
    except (ValueError, OSError, csv.Error) as error:
        raise SystemExit(str(error))

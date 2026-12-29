import argparse
import csv
import hashlib
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import numpy as np


ROOT = Path(__file__).resolve().parent
NAME = Path(__file__).stem
EXAMPLE = "51a311be40b0c6d2f44b1886ad232d0a17939293aa6c95f30738988659d20a8c"
INK, MUTED, GRID = "#19283F", "#52657D", "#DCE4EE"
BLUE, TEAL, ORANGE = "#3456C4", "#0C8C85", "#E57741"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "text.color": INK,
    "axes.labelsize": 8, "axes.labelcolor": INK, "axes.spines.right": False,
    "axes.spines.top": False, "axes.linewidth": .65, "axes.edgecolor": "#9AAAC0",
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2, "xtick.major.size": 2, "ytick.major.size": 2,
    "xtick.major.width": .6, "ytick.major.width": .6, "axes.axisbelow": True,
    "axes.formatter.useoffset": False, "legend.frameon": False,
    "figure.facecolor": "white", "savefig.facecolor": "white",
    "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": NAME,
    "lines.solid_capstyle": "round",
})
if "text.parse_math" in plt.rcParams:
    plt.rcParams["text.parse_math"] = False


def options():
    parser = argparse.ArgumentParser(description="Render " + NAME + " as PDF, SVG and PNG.")
    parser.add_argument("input", type=Path, nargs="?")
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--csv", type=Path, help="Custom UTF-8 input CSV.")
    parser.add_argument("--out", type=Path, help="Output directory.")
    parser.add_argument("--simulated", action="store_true", help="Mark custom data as simulated.")
    parser.add_argument("--value-label", default="Value")
    parser.add_argument("--step-label", default="Time step")
    parser.add_argument("--shift", type=int, default=5, help="Signed circular shift in samples.")
    parser.add_argument("--constant", type=float, help="Constant level, defaults to the sample mean.")
    args = parser.parse_args()
    if (args.input and args.csv) or (args.destination and args.out):
        parser.error("Choose positional arguments or named options for each path.")
    args.csv = args.csv or args.input or ROOT / (NAME + ".csv")
    args.out = args.out or args.destination or ROOT
    return args


def load(path, required):
    raw = path.read_text(encoding="utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    header = reader.fieldnames or []
    if not set(required).issubset(header) or len(set(header)) != len(header):
        raise ValueError("Expected unique headers including " + ", ".join(required))
    rows = list(reader)
    if len(rows) < 2 or any(None in row or None in row.values() for row in rows):
        raise ValueError("Expected a rectangular CSV with at least two data rows.")
    demo = hashlib.sha256(raw.strip().encode()).hexdigest() == EXAMPLE
    return rows, demo


def columns(rows, names):
    a = np.array([[row[k] for k in names] for row in rows], dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("Expected finite numeric values for " + ", ".join(names))
    return a.T


def axes(fig, name, x, y, w, h):
    fw, fh = fig.get_size_inches() * 72
    ax = fig.add_axes([x/fw, y/fh, w/fw, h/fh])
    ax.set_gid(name)
    return ax


def label(fig, x, y, text, size=8, color=INK, bold=False, align="left"):
    w, h = fig.get_size_inches() * 72
    return fig.text(x/w, y/h, text, ha=align, va="center", fontsize=size,
                    fontweight="bold" if bold else "normal", color=color)


def heading(fig, x, y, letter, text):
    label(fig, x, y, letter, 9.3, BLUE, True)
    label(fig, x+14, y, text, 9.3, INK, True)


def save(fig, out, demo):
    if demo:
        label(fig, 462, 11, "Simulated data", 6.6, MUTED, align="right")
    out.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "svg", "pdf"):
        filename = out / (NAME + "." + suffix)
        fig.savefig(filename, dpi=300)
        print(filename)
    plt.close(fig)


def scores(actual, pred):
    gap = np.abs(actual - pred)
    n = actual.size
    observed = np.abs(np.fft.rfft(actual)) / n
    predicted = np.abs(np.fft.rfft(pred)) / n
    spectral = np.mean(np.abs(observed-predicted))
    if spectral <= 16*np.finfo(float).eps*max(observed.max(),predicted.max()):
        spectral = 0.0
    return np.sqrt(np.mean(gap**2)), gap.mean(), spectral


def display(v, precision):
    if v == 0:
        return "0"
    return f"{v:.{precision}f}" if .0001 <= v < 1e4 else f"{v:.2g}"


def main():
    args = options()
    rows, demo = load(args.csv, ["step", "actual"])
    step, actual = columns(rows, ["step", "actual"])
    dt = np.diff(step)
    if dt.min() <= 0 or not np.allclose(dt, dt[0], atol=1e-10):
        raise ValueError("Use strictly increasing, equally spaced steps.")
    if not 0 < abs(args.shift) < len(step):
        raise ValueError("Choose a nonzero --shift smaller than the number of rows.")
    level = actual.mean() if args.constant is None else args.constant
    if not np.isfinite(level):
        raise ValueError("The constant level must be finite.")
    flat = np.full_like(actual, level)
    shifted = np.roll(actual, args.shift)
    values = np.array([scores(actual, flat), scores(actual, shifted)]).T
    fig = plt.figure(figsize=(480/72, 274/72))
    heading(fig, 20, 255, "A", "Controlled forecasts")
    ax = axes(fig, "waveforms", 44, 151, 417, 86)
    ax.grid(axis="y", color=GRID, lw=.5)
    ax.plot(step, actual, c=INK, lw=1.6, label="Observed")
    ax.plot(step, flat, c=ORANGE, lw=1.5, ls=(0, (4, 2)), label="Constant")
    ax.plot(step, shifted, c=TEAL, lw=1.35, label=f"Shifted ({args.shift:+d} steps)")
    ax.set_xlim(step[0], step[-1])
    ax.margins(y=.12)
    ax.set_ylabel(args.value_label)
    ax.set_xlabel(args.step_label, labelpad=2)
    ax.xaxis.set_major_locator(MaxNLocator(8))
    ax.yaxis.set_major_locator(MaxNLocator(4))
    fig.legend(*ax.get_legend_handles_labels(), loc="center right",
               bbox_to_anchor=(466/480, 255/274), borderaxespad=0, ncol=3,
               handlelength=2.1, handletextpad=.55, columnspacing=1.6, fontsize=7.6)
    titles = ["Point RMSE", "Point MAE", "Spectrum MAE"]
    for j, (title, vals) in enumerate(zip(titles, values)):
        left = 20 + 151*j
        heading(fig, left, 109, "BCD"[j], title + "  ↓")
        chart = axes(fig, title.replace(" ", "-"), left+24, 37, 112, 59)
        scale = max(vals)
        scale = scale if scale > 0 else 1
        chart.set_ylim(0, 1.33*scale)
        chart.set_xlim(-.48, 1.48)
        chart.set_yticks([0, scale/2, scale])
        digits = min(6, max(0, 2-int(np.floor(np.log10(scale)))))
        chart.set_yticklabels([f"{v:.2g}" for v in [0, scale/2, scale]], fontsize=6.7)
        chart.grid(axis="y", color=GRID, lw=.5)
        chart.bar([0, 1], vals, color=[ORANGE, TEAL], width=.59, zorder=2)
        chart.set_xticks([0, 1])
        chart.set_xticklabels(["Constant", "Shifted"])
        chart.tick_params(axis="x", length=0, pad=3.2)
        for x, v in enumerate(vals):
            if v == 0:
                chart.plot([x-.295, x+.295], [0, 0], color=[ORANGE, TEAL][x], lw=1.65, clip_on=False)
            chart.text(x, v+.075*scale, display(v,digits), color=INK, fontsize=7.25,
                       ha="center", va="bottom", fontweight="bold")
    save(fig, args.out, args.simulated or demo)


if __name__ == "__main__":
    main()

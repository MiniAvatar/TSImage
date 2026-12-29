import argparse
import csv
import hashlib
import io
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parent
NAME = "cost"
DEMO = "32b9564e1b47b3f8c9a479034b49e1d8b4597dc3ed295c71c9fbe204632f655f"
INK, SUB, RULE = "#19283F", "#52667F", "#DCE4EC"
BLUE, TEAL, ORANGE = "#3456C4", "#0C8C85", "#E57741"
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 8, "text.color": INK,
    "axes.labelcolor": INK, "axes.edgecolor": "#9BA9BC", "axes.linewidth": 0.65,
    "axes.spines.right": False, "axes.spines.top": False,
    "xtick.color": SUB, "ytick.color": SUB, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "xtick.major.size": 2.6, "ytick.major.size": 2.6, "axes.axisbelow": True,
    "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": NAME,
    "figure.facecolor": "white", "savefig.facecolor": "white", "savefig.bbox": None
}


def arguments():
    p = argparse.ArgumentParser(description="Draw cost from a paired experiment table.")
    p.add_argument("input_path", nargs="?", type=Path)
    p.add_argument("output_dir", nargs="?", type=Path)
    p.add_argument("--csv", type=Path, help="Input CSV, UTF-8")
    p.add_argument("--out", type=Path, help="Output directory")
    p.add_argument("--simulated", action="store_true", help="Label other synthetic input")
    p.add_argument("--cost-label", default="Inference latency (ms)")
    p.add_argument("--loss-label", default="MASE")
    p.add_argument("--size-label", default="Peak memory (GiB)")
    p.add_argument("--log-x", action="store_true", help="Use a logarithmic cost axis")
    a = p.parse_args()
    if a.csv and a.input_path or a.out and a.output_dir:
        p.error("Supply each path only once, either positionally or by flag.")
    a.csv = a.csv or a.input_path or ROOT / (NAME + ".csv")
    a.out = a.out or a.output_dir or ROOT
    return a


def rows_from(a, columns):
    raw = a.csv.read_text(encoding="utf-8-sig")
    a.simulated = a.simulated or hashlib.sha256(raw.strip().encode()).hexdigest() == DEMO
    reader = csv.DictReader(io.StringIO(raw))
    fields = reader.fieldnames or []
    if len(set(fields)) != len(fields) or not set(columns).issubset(fields):
        raise ValueError("Expected unique headers including " + ", ".join(columns))
    rows = []
    for row in reader:
        if None in row or any(not (row.get(c) or "").strip() for c in columns):
            raise ValueError(f"Missing or extra field at CSV line {reader.line_num}")
        rows.append([row[c].strip() for c in columns])
    if not rows:
        raise ValueError("The input must contain at least one observation.")
    return rows


def save(fig, a):
    if a.simulated:
        fig.text(0.982, 0.017, "Simulated data", fontsize=6.8, color=SUB, ha="right", va="bottom")
    a.out.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf", "png"):
        fig.savefig(a.out / (NAME + "." + ext), dpi=300)
    plt.close(fig)


PALETTE = [BLUE, TEAL, "#8263B1", ORANGE, "#376786", "#A35270", "#807B44"]


def padded(v, frac, positive=False):
    lo, hi = np.min(v), np.max(v)
    margin = frac * (hi - lo if hi > lo else abs(hi) or 1)
    return max(0, lo - margin) if positive else lo - margin, hi + margin


def draw(a):
    columns = ("model", "cost_before", "cost_after", "loss_before", "loss_after",
               "size_before", "size_after")
    rows = rows_from(a, columns)
    models = [row[0] for row in rows]
    if len(set(models)) != len(models):
        raise ValueError("Provide one row per model, with a unique model name.")
    data = np.array([row[1:] for row in rows], dtype=float)
    if not np.isfinite(data).all() or (data < 0).any() or (data[:, [0, 1, 2, 4, 5]] == 0).any():
        raise ValueError("All values must be finite and positive, except loss_after may be zero.")
    x, y, size = data[:, :2], data[:, 2:4], data[:, 4:]
    areas = 240 * size / size.max()
    labels = [textwrap.fill(m, 11, break_on_hyphens=False) for m in models]
    row_heights = [max(23, 11 + 9 * (n.count("\n") + 1)) for n in labels]
    height = max(231, 84 + sum(row_heights))
    width = 480
    fig = plt.figure(figsize=(width / 72, height / 72))
    def label(xp, yp, t, **kw):
        return fig.text(xp / width, 1 - yp / height, t, va="center", **kw)
    def rule(yt):
        fig.add_artist(Line2D([293 / width, 471 / width], [1 - yt / height] * 2,
                              transform=fig.transFigure, linewidth=0.6, color=RULE))
    ax = fig.add_axes([43 / width, 42 / height, 231 / width, (height - 88) / height])
    if a.log_x:
        ax.set_xscale("log")
        ax.set_xlim(*np.exp(padded(np.log(x), 0.14)))
    else:
        ax.set_xlim(*padded(x, 0.13, True))
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6))
    ax.set_ylim(*padded(y, 0.13, True))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.grid(True, color=RULE, linewidth=0.5)
    ax.set_xlabel(a.cost_label, labelpad=4)
    ax.set_ylabel(a.loss_label, labelpad=4)
    label(10, 12, "A", color=BLUE, fontsize=10, fontweight="bold")
    label(24, 12, "Cost and error", fontsize=10, fontweight="bold")
    label(293, 12, "B", color=BLUE, fontsize=10, fontweight="bold")
    label(308, 12, "Change from baseline", fontsize=10, fontweight="bold")
    for pos, color, word in [(26, "white", "Baseline"), (79, INK, "Variant")]:
        fig.add_artist(Line2D([pos / width], [1 - 30 / height], marker="o", markersize=6.2,
                              markerfacecolor=color, markeredgecolor=INK, markeredgewidth=1,
                              transform=fig.transFigure))
        label(pos + 7, 30, word, fontsize=7.3)
    label(129, 30, textwrap.fill("Area  ·  " + a.size_label, 25), fontsize=7.3, color=SUB)
    for xp, scale in [(241, 0.33), (265, 1)]:
        fig.add_artist(Line2D([xp / width], [1 - 26 / height], marker="o",
                              markersize=np.sqrt(240 * scale), markeredgewidth=0,
                              markerfacecolor="#B6C3D4", transform=fig.transFigure))
        label(xp, 38.5, f"{size.max() * scale:.2g}", fontsize=6.2, color=SUB, ha="center")
    label(293, 30, "Negative values indicate a reduction", fontsize=7.1, color=SUB)
    top = 48
    step = (height - 31 - top - 14) / sum(row_heights)
    right_edges = [395, 433, 471]
    label(293, top + 6, "Model", fontsize=7.3, color=SUB)
    headers = ["Latency" if a.cost_label == "Inference latency (ms)" else "Cost",
               "Error", "Memory" if a.size_label == "Peak memory (GiB)" else "Size"]
    for edge, word in zip(right_edges, headers):
        label(edge, top + 6, word, ha="right", fontsize=7.3, color=SUB)
    top += 14
    rule(top)
    for i, model in enumerate(labels):
        color = PALETTE[i % len(PALETTE)]
        d = np.sqrt(areas[i])
        ax.annotate("", xy=(x[i, 1], y[i, 1]), xytext=(x[i, 0], y[i, 0]),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.15,
                                    shrinkA=d[0] / 2 + 1, shrinkB=d[1] / 2 + 1.2,
                                    mutation_scale=8.5), zorder=2)
        ax.scatter(x[i], y[i], s=areas[i], facecolors=["white", color], edgecolors=color,
                   linewidths=[1.05, 0.8], zorder=3)
        large = d[0] >= (8 if i < 9 else 11)
        ax.annotate(str(i + 1), xy=(x[i, 0], y[i, 0]), textcoords="offset points",
                    xytext=(0, 0 if large else d[0] / 2 + 5.5), ha="center", va="center",
                    fontweight="bold", fontsize=6.2, color=color, zorder=4)
        rh = row_heights[i] * step
        yc = top + rh / 2
        label(298, yc, str(i + 1), color=color, fontsize=7.2, fontweight="bold", ha="center")
        label(307, yc, model, fontsize=7.1, linespacing=1.1)
        changes = 100 * (data[i, 1::2] / data[i, ::2] - 1)
        for col, (edge, delta) in enumerate(zip(right_edges, changes)):
            value = f"{delta:+.1f}%" if abs(delta) < 100 else f"{delta:+.0f}%"
            if abs(delta) < 0.05:
                value = "0.0%"
            ink = (TEAL if delta < 0 else ORANGE) if col == 1 and value != "0.0%" else INK
            label(edge, yc, value, ha="right", fontsize=min(7.2, 53 / len(value)),
                  color=ink, fontweight="bold" if col == 1 else "normal")
        top += rh
        rule(top)
    save(fig, a)


if __name__ == "__main__":
    args = arguments()
    try:
        with plt.rc_context(STYLE):
            draw(args)
    except (ValueError, OSError, csv.Error) as err:
        raise SystemExit(f"{NAME}: {err}")

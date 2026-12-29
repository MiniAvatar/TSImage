import argparse
import csv
import hashlib
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

NAME = Path(__file__).stem
HERE = Path(__file__).resolve().parent
EXAMPLE = HERE / (NAME + ".csv")
INK, BLUE, TEAL, ORANGE = "#19283F", "#3456C4", "#0C8C85", "#E57741"
MUTED, GRID = "#526580", "#DEE5F0"


def options():
    parser = argparse.ArgumentParser(description=NAME.capitalize() + " diagnostic")
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--csv", "--input", type=Path)
    parser.add_argument("--out", "--outdir", "--output-dir", type=Path)
    parser.add_argument("--simulated", action="store_true")
    args = parser.parse_args()
    if args.csv and args.source or args.out and args.destination:
        parser.error("Pass each path only once.")
    source = (args.csv or args.source or EXAMPLE).expanduser().resolve()
    out = (args.out or args.destination or HERE).expanduser().resolve()
    return source, out, args.simulated


def read_rows(source):
    with source.open("r", encoding="utf-8-sig", newline="") as inp:
        rows = [[s.strip() for s in row] for row in csv.reader(inp) if any(s.strip() for s in row)]
    if not rows or len(rows) < 2 or not all(rows[0]) or len(set(rows[0])) != len(rows[0]):
        raise ValueError("Expected a header with unique column names and at least one data row.")
    if any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Every row must have the same number of columns.")
    return rows[0], rows[1:]


def canvas(h):
    mpl.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8, "text.color": INK,
        "axes.labelcolor": INK, "axes.labelsize": 8, "axes.edgecolor": GRID,
        "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 7.2,
        "ytick.labelsize": 7.2, "xtick.major.size": 2.2, "ytick.major.size": 2.2,
        "xtick.major.width": 0.55, "ytick.major.width": 0.55,
        "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True,
        "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": NAME,
        "savefig.facecolor": "white", "figure.facecolor": "white"
    })
    fig = plt.figure(figsize=(480 / 72, h / 72))
    return fig


def axes(fig, x, y, w, h):
    height = 72 * fig.get_figheight()
    return fig.add_axes([x / 480, y / height, w / 480, h / height])


def label(fig, x, y, text, size=8, color=INK, weight="normal", ha="left"):
    return fig.text(x / 480, y / (72 * fig.get_figheight()), text, va="center",
                    ha=ha, fontsize=size, color=color, fontweight=weight)


def heading(fig, x, y, letter, title):
    label(fig, x, y, letter, 9.5, BLUE, "bold")
    label(fig, x + 14, y, title, 9, INK, "bold")


def save(fig, source, out, simulated):
    if simulated or hashlib.sha256(source.read_bytes()).hexdigest() == "349629717549c0aa459320de1463f3e41a14bcfb5d7c6911f0ba9d22ddb286fe":
        label(fig, 471, 7, "Simulated data", 6.5, MUTED, ha="right")
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf", "png"):
        fig.savefig(out / (NAME + "." + ext), dpi=300)
    plt.close(fig)


def load_routes(source):
    header, rows = read_rows(source)
    if header[:3] != ["step", "value", "token"] or len(rows) < 2:
        raise ValueError("Expected step,value,token,[highlight], then expert columns.")
    n_col = 4 if header[3:4] == ["highlight"] else 3
    experts = header[n_col:]
    if not experts or any(len(e) > 7 for e in experts):
        raise ValueError("Use at least one expert and short expert names (up to 7 characters).")
    xy = np.asarray([row[:2] for row in rows], dtype=float)
    if not np.isfinite(xy).all() or not np.array_equal(xy[:, 0], np.arange(len(rows))):
        raise ValueError("Expected finite values and ordered step indices starting at zero.")
    ids = np.array([row[2] for row in rows])
    start = np.flatnonzero(np.r_[True, ids[1:] != ids[:-1]])
    edges = np.r_[start, len(ids)]
    if not all(ids) or len(set(ids[start])) != len(start):
        raise ValueError("Token IDs must be nonempty and form contiguous blocks.")
    data = np.asarray([row[3:] for row in rows], dtype=float)
    if not np.isfinite(data).all() or (data < 0).any():
        raise ValueError("Expert weights must be finite and nonnegative.")
    if not np.array_equal(data, np.repeat(data[start], np.diff(edges), axis=0)):
        raise ValueError("All rows for the same token must have identical weights and highlight.")
    chosen = np.zeros(len(start))
    if n_col == 4:
        chosen = data[start, 0]
        if not np.isin(chosen, [0, 1]).all():
            raise ValueError("Highlight must be 0 or 1.")
    weights = data[start, n_col - 3:]
    total = weights.sum(axis=1, keepdims=True)
    if np.any(total <= 0):
        raise ValueError("Each token must have at least one positive weight.")
    return xy, experts, edges - 0.5, chosen, weights / total


def main():
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle

    source, out, simulated = options()
    xy, experts, bounds, chosen, weights = load_routes(source)
    e, t = len(experts), len(chosen)
    mh = max(96, 11.4 * e)
    fig = canvas(mh + 151)
    left = max(37, 9 + 5.5 * max(map(len, experts)))
    width = 365 - left
    series = axes(fig, left, mh + 71, width, 55)
    route = axes(fig, left, 38, width, mh)
    load = axes(fig, 388, 38, 78, mh)
    heading(fig, left, mh + 139, "a", "Input waveform")
    heading(fig, left, mh + 51, "b", "Expert routing")
    heading(fig, 388, mh + 51, "c", "Mean load")
    series.plot(xy[:, 0], xy[:, 1], color=INK, lw=1.05)
    series.set_ylabel("Signal")
    series.tick_params(axis="x", bottom=False, labelbottom=False)
    series.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=3, min_n_ticks=2))
    series.grid(axis="y")
    centers = np.arange(e) + 0.5
    cmap = LinearSegmentedColormap.from_list("gate", ["#F6F8FD", "#B1CBFF", BLUE, INK])
    mesh = route.pcolormesh(bounds, np.arange(e + 1), weights.T, cmap=cmap, vmin=0, vmax=1,
                            edgecolors="white" if t < 90 else "none", linewidth=0.35,
                            rasterized=t * e > 10000)
    for ax in (series, route):
        ax.set_xlim(bounds[0], bounds[-1])
    route.set(ylim=(e, 0), yticks=centers, yticklabels=experts, xlabel="Sample index")
    route.tick_params(axis="y", pad=4, length=0)
    route.xaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=9, integer=True))
    if t <= 70:
        series.vlines(bounds[1:-1], 0, 1, transform=series.get_xaxis_transform(),
                      colors=GRID, lw=0.45, zorder=0)
    starts = np.flatnonzero(np.diff(np.r_[0, chosen]) > 0)
    stops = np.flatnonzero(np.diff(np.r_[chosen, 0]) < 0) + 1
    for a, b in zip(starts, stops):
        lo, hi = bounds[a], bounds[b]
        series.axvspan(lo, hi, color=ORANGE, alpha=0.12, lw=0)
        for ax in (series, route):
            ax.add_patch(Rectangle((lo, 0), hi - lo, 1, transform=ax.get_xaxis_transform(),
                                   ec=ORANGE, fc="none", lw=1, clip_on=False, zorder=5))
    for ax in (route, load):
        for spine in ax.spines.values():
            spine.set_visible(False)
    avg = weights.mean(axis=0)
    load.set(ylim=(e, 0), xlim=(0, avg.max() * 1.58), yticks=[], xticks=[])
    load.barh(centers, avg, color=TEAL, height=0.50)
    for y, v in zip(centers, avg):
        load.annotate("{:.1%}".format(v), (v, y), xytext=(3, 0), textcoords="offset points",
                      va="center", ha="left", fontsize=7.2)
    bar = fig.colorbar(mesh, cax=axes(fig, 388, mh + 94, 76, 6), orientation="horizontal",
                       ticks=[0, 0.5, 1])
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, pad=3)
    label(fig, 388, mh + 112, "Gate weight", 8, INK)
    save(fig, source, out, simulated)


if __name__ == "__main__":
    main()

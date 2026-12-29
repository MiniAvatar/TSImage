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
    parser.add_argument("--window", type=int, help="Number of final steps to enlarge")
    parser.add_argument("--simulated", action="store_true")
    args = parser.parse_args()
    if args.csv and args.source or args.out and args.destination:
        parser.error("Pass each path only once.")
    source = (args.csv or args.source or EXAMPLE).expanduser().resolve()
    out = (args.out or args.destination or HERE).expanduser().resolve()
    return source, out, args.window, args.simulated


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
    if simulated or hashlib.sha256(source.read_bytes()).hexdigest() == "7781157588e41c232c952b86b80fcc64e236b6ed39230bbff28f02dd0448170d":
        label(fig, 471, 7, "Simulated data", 6.5, MUTED, ha="right")
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf", "png"):
        fig.savefig(out / (NAME + "." + ext), dpi=300)
    plt.close(fig)


def load_attention(source, window):
    header, rows = read_rows(source)
    n = len(rows)
    if n < 8 or header != ["step", "value"] + ["k%d" % i for i in range(n)]:
        raise ValueError("Expected at least 8 rows and columns step,value,k0,...,k(n-1).")
    data = np.asarray(rows, dtype=float)
    if not np.isfinite(data).all() or not np.array_equal(data[:, 0], np.arange(n)):
        raise ValueError("Steps must be 0,...,n-1 in order and all fields must be finite.")
    weights = data[:, 2:]
    total = weights.sum(axis=1, keepdims=True)
    if np.any(weights < 0) or np.any(total <= 0):
        raise ValueError("Expected nonnegative attention with positive row sums, not logits.")
    if window is None:
        window = min(n - 1, max(8, n // 2))
    if not 6 <= window < n:
        raise ValueError("Window size must be between 6 and n-1.")
    signal = data[-window:, 1]
    signal = signal - signal.mean()
    energy = np.dot(signal, signal)
    if energy <= 0:
        raise ValueError("The selected signal window must have nonzero variance.")
    acf = np.correlate(signal, signal, mode="full")[window - 1:] / energy
    return weights / total, acf


def lag_peaks(weights):
    candidate = [i for i in range(1, len(weights)-1)
                 if weights[i] > weights[i-1] and weights[i] >= weights[i+1]
                 and weights[i] > 1.5 * weights.mean()]
    return sorted(candidate, key=lambda i: weights[i], reverse=True)[:2]


def main():
    from matplotlib.colors import LinearSegmentedColormap, PowerNorm
    from matplotlib.patches import ConnectionPatch, Rectangle

    source, out, window, simulated = options()
    weights, acf = load_attention(source, window)
    n, m = len(weights), len(acf)
    start = n - m
    lags = np.arange(m)
    last = weights[-1, start:][::-1]
    fig = canvas(217)
    full = axes(fig, 36, 68, 112, 112)
    zoom = axes(fig, 170, 68, 112, 112)
    top = axes(fig, 343, 136, 123, 44)
    low = axes(fig, 343, 68, 123, 44)
    heading(fig, 36, 201, "a", "Attention map")
    heading(fig, 170, 201, "b", "Last %d steps" % m)
    heading(fig, 327, 201, "c", "Lag comparison")
    cmap = LinearSegmentedColormap.from_list("ink", ["#F6F9FD", "#ADC8F6", BLUE, INK])
    norm = PowerNorm(gamma=0.5, vmin=0, vmax=1)
    for ax, first in [(full, 0), (zoom, start)]:
        ticks = np.rint(np.linspace(first, n - 1, 4)).astype(int)
        mesh = ax.pcolormesh(np.arange(first, n + 1) - 0.5, np.arange(first, n + 1) - 0.5,
                             weights[first:, first:], cmap=cmap, norm=norm,
                             edgecolors="none", rasterized=(n - first > 150))
        ax.set(xticks=ticks, yticks=ticks, xlabel="Key step")
        ax.set_ylim(n - 0.5, first - 0.5)
        for spine in ax.spines.values():
            spine.set_visible(False)
    full.set_ylabel("Query step")
    zoom.yaxis.tick_right()
    for ax in (full, zoom):
        ax.add_patch(Rectangle((start - 0.5, start - 0.5), m, m, lw=1, ec=ORANGE,
                               fc="none", zorder=4, clip_on=False))
    for y in (start - 0.5, n - 0.5):
        fig.add_artist(ConnectionPatch((n - 0.5, y), (start - 0.5, y), "data",
                       axesA=full, axesB=zoom, lw=0.75, color=ORANGE, alpha=0.85))
    zoom.add_patch(Rectangle((start - 0.5, n - 1.5), m, 1, fc="none", ec=ORANGE, lw=0.85))
    bar = fig.colorbar(mesh, cax=axes(fig, 124, 19, 158, 6), orientation="horizontal",
                       ticks=[0, 0.04, 0.16, 0.36, 0.64, 1])
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, pad=3)
    label(fig, 36, 22, "Attention weight", 7.8)
    for ax in (top, low):
        ax.set_xlim(-0.5, m - 0.5)
        ax.grid(axis="y")
        for peak in lag_peaks(last):
            ax.axvspan(peak - 0.55, peak + 0.55, color=ORANGE, alpha=0.18, lw=0)
    top.set_ylim(0, max(last.max() * 1.12, 1e-6))
    top.bar(lags, last, width=0.62, color=ORANGE)
    top.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=2, min_n_ticks=2))
    top.tick_params(axis="x", bottom=False, labelbottom=False)
    low.axhline(0, color=MUTED, lw=0.55)
    low.plot(lags, acf, color=TEAL, lw=1.3, marker="o" if m <= 42 else None, ms=2.1)
    low.set(ylim=(-1.08, 1.08), yticks=[-1, 0, 1], xlabel="Lag (steps)")
    low.xaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=6, integer=True))
    label(fig, 343, 187, "Last query weight", 7.6, INK)
    label(fig, 343, 119, "Signal autocorrelation", 7.6)
    save(fig, source, out, simulated)


if __name__ == "__main__":
    main()

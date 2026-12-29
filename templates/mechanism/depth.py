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
    parser.add_argument("--step", type=int)
    args = parser.parse_args()
    if args.csv and args.source or args.out and args.destination:
        parser.error("Pass each path only once.")
    source = (args.csv or args.source or EXAMPLE).expanduser().resolve()
    out = (args.out or args.destination or HERE).expanduser().resolve()
    return source, out, args.simulated, args.step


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
    text = source.read_text(encoding="utf-8-sig").strip()
    if simulated or hashlib.sha256(text.encode("utf-8")).hexdigest() == "2e6c755148f3df9522901e63d631926b8b0a194b96162c5890ff23be79475b49":
        label(fig, 471, 7, "Simulated data", 6.5, MUTED, ha="right")
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf", "png"):
        fig.savefig(out / (NAME + "." + ext), dpi=300)
    plt.close(fig)


def load_data(source):
    header, rows = read_rows(source)
    if header[:3] != ["step", "truth", "layer"] or len(header) < 6:
        raise ValueError("Expected step,truth,layer and at least 3 ordered numerical bin centers.")
    bins = np.asarray(header[3:], dtype=float)
    data = np.asarray(rows, dtype=float)
    if not np.isfinite(bins).all() or not np.isfinite(data).all() or np.any(np.diff(bins) <= 0):
        raise ValueError("Inputs must be finite. Bin centers must be strictly increasing.")
    layers = np.unique(data[:, 2])
    t = np.unique(data[:, 0])
    if len(layers) < 2 or not np.all(layers.astype(int) == layers):
        raise ValueError("Use at least two layers, identified by integers.")
    if len(t) < 4 or not np.array_equal(t, np.arange(len(t))):
        raise ValueError("Include at least four consecutive forecast steps starting at 0.")
    if len(rows) != len(t) * len(layers):
        raise ValueError("Expected one row per layer and forecast step.")
    order = np.lexsort((data[:, 0], data[:, 2]))
    data = data[order].reshape(len(layers), len(t), -1)
    if np.any(data[:, :, 0] != t) or np.any(data[:, :, 2] != layers[:, None]):
        raise ValueError("Duplicate or missing step/layer pair.")
    if np.any(data[:, :, 1] != data[0, :, 1]):
        raise ValueError("The ground truth must agree across layers.")
    return t, data[0, :, 1], layers.astype(int), bins, data[:, :, 3:]


def readouts(logits, bins):
    rel = logits - logits.max(axis=-1, keepdims=True)
    exp = np.exp(rel)
    total = exp.sum(axis=-1, keepdims=True)
    probs = exp / total
    mu = probs @ bins
    entropy = -(probs * (rel - np.log(total))).sum(axis=-1)
    return rel, mu, entropy


def edges(x):
    half = np.diff(x) / 2
    return np.r_[x[0] - half[0], x[:-1] + half, x[-1] + half[-1]]


def main():
    from matplotlib.colors import LinearSegmentedColormap

    source, out, simulated, step = options()
    t, truth, layers, bins, logits = load_data(source)
    rel, mean, entropy = readouts(logits, bins)
    if step is None:
        step = int(np.argmax(np.abs(mean[-1] - mean[0])))
    if not 0 <= step < len(t):
        raise ValueError("Selected step is outside the forecast.")
    cols = min(len(layers), 4)
    rows = (len(layers) + cols - 1) // cols
    top = 37 + rows * 76
    height = top + 169
    fig = canvas(height)
    heading(fig, 14, height - 14, "a", "Forecast readout")
    heading(fig, 274, height - 14, "b", "Predictive entropy")
    series = axes(fig, 37, top + 54, 218, 71)
    curve = axes(fig, 311, top + 54, 151, 71)
    series.plot(t, truth, color=INK, lw=1.2, label="Truth")
    series.plot(t, mean[0], color=BLUE, lw=1.1, ls="--", label="Layer %d" % layers[0])
    series.plot(t, mean[-1], color=TEAL, lw=1.3, label="Layer %d" % layers[-1])
    series.axvline(step, color=ORANGE, lw=0.9, ls=(0, (3, 2)))
    for row, color in ((0, BLUE), (-1, TEAL)):
        series.plot(step, mean[row, step], "o", ms=4.6, mew=0.7, mfc=color, mec="white",
                    clip_on=False, zorder=4)
    series.set(xlim=(t[0], t[-1]), ylabel="Value", xlabel="Forecast step")
    tick = np.unique(np.rint(np.linspace(t[0], t[-1], 4)).astype(int))
    series.xaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=6, integer=True))
    idx = np.arange(len(layers))
    low, high = np.percentile(entropy, [10, 90], axis=1)
    curve.fill_between(idx, low, high, color=BLUE, alpha=0.11, lw=0)
    curve.plot(idx, entropy.mean(axis=1), color=BLUE, lw=1.25, marker="o", ms=2.9,
               label="All steps")
    curve.plot(idx, entropy[:, step], color=ORANGE, lw=1.2, marker="o", ms=2.8,
               label="Step %d" % step)
    shown = idx[::max(1, int(np.ceil(len(idx)/9)))]
    curve.set(xticks=shown, xticklabels=layers[shown], xlabel="Layer", ylabel="Entropy (nats)")
    for ax in (series, curve):
        ax.grid(axis="y")
        ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=4, min_n_ticks=2))
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.055), frameon=False,
                  ncol=3, fontsize=7.3, borderaxespad=0, borderpad=0,
                  handlelength=1.65, handletextpad=0.55, columnspacing=1.35)
    heading(fig, 14, top + 12, "c", "Relative logits")
    label(fig, 119, top + 12, "Mean at step %d" % step, 7.4, MUTED)
    fig.add_artist(mpl.lines.Line2D([112/480], [(top+12)/height], marker="o", ms=3.9,
                   color=ORANGE, lw=0, transform=fig.transFigure))
    label(fig, 249, top + 12, "Logit minus peak", 7.3, MUTED)
    cmap = LinearSegmentedColormap.from_list("logit", ["#F8FAFE", "#CEDFF7", "#83ABE2", BLUE, INK])
    norm = mpl.colors.Normalize(-8, 0, clip=True)
    width = (425 - 10 * (cols - 1)) / cols
    for i, layer in enumerate(layers):
        r, col = divmod(i, cols)
        x = 37 + (width + 10) * col
        y = 37 + (rows - r - 1) * 76
        ax = axes(fig, x, y, width, 51)
        mesh = ax.pcolormesh(edges(t), edges(bins), rel[i].T, cmap=cmap, norm=norm,
                             edgecolors="none", rasterized=rel[i].size > 1500)
        ax.plot(t, mean[i], color="white", lw=0.72)
        ax.axvline(step, color=ORANGE, ls=(0, (2, 1.5)), lw=0.8)
        ax.plot(step, mean[i, step], "o", ms=3.9, mfc=ORANGE, mec="white", mew=0.68,
                clip_on=False, zorder=6)
        ax.set(xticks=tick, yticks=[bins[0], bins[len(bins)//2], bins[-1]])
        if col > 0:
            ax.tick_params(axis="y", left=False, labelleft=False)
        if i + cols < len(layers):
            ax.tick_params(axis="x", bottom=False, labelbottom=False)
        ax.tick_params(labelsize=6.8, length=1.8, pad=2)
        tone = BLUE if i == 0 else TEAL if i == len(layers)-1 else INK
        label(fig, x, y + 59, "Layer %d" % layer, 7.8, tone, "bold")
        label(fig, x + width, y + 59, "μ = %.3g" % mean[i, step], 7.3, MUTED, ha="right")
    bar = fig.colorbar(mesh, cax=axes(fig, 325, top + 12, 137, 5),
                       orientation="horizontal", ticks=[-8, -6, -4, -2, 0])
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, pad=1.8, labelsize=6.8)
    label(fig, 249.5, 13, "Forecast step", ha="center")
    fig.text(9 / 480, (25 + 38 * rows) / height, "Bin center", va="center",
             ha="center", rotation=90, fontsize=8)
    save(fig, source, out, simulated)


if __name__ == "__main__":
    main()

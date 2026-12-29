import argparse
import csv
import hashlib
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parent
NAME = "field"
DEMO = "83e42d76c8e4f0286b3a42c96469e4f69c28da70eab54aba4e482267ee587e32"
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
    p = argparse.ArgumentParser(description="Draw field from a time series table.")
    p.add_argument("input_path", nargs="?", type=Path)
    p.add_argument("output_dir", nargs="?", type=Path)
    p.add_argument("--csv", type=Path, help="Input CSV, UTF-8")
    p.add_argument("--out", type=Path, help="Output directory")
    p.add_argument("--simulated", action="store_true", help="Label other synthetic input")
    p.add_argument("--slices", type=float, nargs=2, help="Two time coordinates on the grid")
    p.add_argument("--time-label", default="Time step")
    p.add_argument("--position-label", default="Position")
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
        if None in row or any(row.get(c) is None or (c != "pair" and not row[c].strip()) for c in columns):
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



WIDTH = 480


def canvas(height):
    fig = plt.figure(figsize=(WIDTH / 72, height / 72))

    def label(x, top, text, **kw):
        return fig.text(x / WIDTH, 1 - top / height, text, va="center", **kw)

    def panel(x, top, w, h):
        return fig.add_axes([x / WIDTH, 1 - (top + h) / height, w / WIDTH, h / height])

    return fig, label, panel


def grid_from(a):
    values = np.asarray(rows_from(a, ("time", "position", "truth", "prediction")), dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("All coordinates, targets, and predictions must be finite.")
    t, ti = np.unique(values[:, 0], return_inverse=True)
    x, xi = np.unique(values[:, 1], return_inverse=True)
    for coords in (x, t):
        diffs = np.diff(coords)
        if len(coords) < 3 or not np.allclose(diffs, diffs.mean(), atol=1e-9 * diffs.mean(), rtol=1e-5):
            raise ValueError("Both grid axes need at least three evenly spaced coordinates.")
    if len(values) != len(x) * len(t) or len(np.unique(xi * len(t) + ti)) != len(values):
        raise ValueError("Each time and position pair must occur exactly once.")
    truth = np.empty((len(x), len(t)))
    pred = np.empty_like(truth)
    truth[xi, ti] = values[:, 2]
    pred[xi, ti] = values[:, 3]
    if a.slices is not None:
        ids = [np.argmin(abs(t - value)) for value in a.slices]
        if not np.allclose(t[ids], a.slices, atol=(t[1] - t[0]) * 1e-6, rtol=0) or ids[0] == ids[1]:
            raise ValueError("--slices requires two distinct time coordinates on the grid.")
        ids.sort()
    else:
        ids = [int(round((len(t) - 1) * f)) for f in (0.25, 0.85)]
    return t, x, truth, pred, ids


def draw(a):
    t, x, truth, pred, ids = grid_from(a)
    error = pred - truth
    mae = np.mean(np.abs(error), axis=0)
    low, high = min(truth.min(), pred.min()), max(truth.max(), pred.max())
    if low == high:
        low, high = low - 0.5, high + 0.5
    if low < 0 < high:
        high = max(abs(low), high)
        low = -high
        levels = ["#203D93", "#779ADC", "#F7FAFC", "#F7AB77", "#AE3D22"]
    else:
        levels = ["#F5F9FC", "#ACDED8", "#138D8A", "#244480", "#152438"]
    lim = np.max(np.abs(error)) or 1
    main = LinearSegmentedColormap.from_list("values", levels)
    residual = LinearSegmentedColormap.from_list("errors", ["#203D93", "#779ADC", "#F7FAFC", "#F7AB77", "#AE3D22"])
    dt, dx = (t[1] - t[0]) / 2, (x[1] - x[0]) / 2
    extent = [t[0] - dt, t[-1] + dt, x[0] - dx, x[-1] + dx]
    height = 327
    fig, label, panel = canvas(height)
    for xp, yp, letter, title in [(10, 13, "A", "Space–time fields"), (286, 13, "B", "Spatial profiles"),
                                   (286, 216, "C", "Mean absolute error")]:
        label(xp, yp, letter, fontsize=10, fontweight="bold", color=BLUE)
        label(xp + 14, yp, title, fontsize=10, fontweight="bold")
    label(266, 13, f"{len(x)} positions   ×   {len(t)} steps", fontsize=7.1, ha="right", color=SUB)
    for pos, col, style, name in [(402, INK, "-", "Truth"), (438, TEAL, "--", "Model")]:
        fig.add_artist(Line2D([pos / WIDTH, (pos + 10) / WIDTH], [1 - 13 / height] * 2,
                              color=col, linestyle=style, lw=1.3, transform=fig.transFigure))
        label(pos + 13, 13, name, fontsize=7.1, color=col)
    tops = [45, 133, 228]
    details = [("Ground truth", truth, main, low, high),
               ("Prediction", pred, main, low, high),
               ("Signed error", error, residual, -lim, lim)]
    for j, (title, values, cmap, lo, hi) in enumerate(details):
        top = tops[j]
        ax = panel(37, top, 228, 59)
        ax.imshow(values, origin="lower", extent=extent, interpolation="nearest", aspect="auto",
                  vmin=lo, vmax=hi, cmap=cmap)
        ax.set_ylabel(a.position_label, fontsize=7.3, labelpad=2)
        ax.yaxis.set_major_locator(MaxNLocator(4))
        ax.tick_params(axis="both", length=2, pad=2)
        for sp in ax.spines.values():
            sp.set_visible(False)
        if j == 2:
            ax.set_xlabel(a.time_label, labelpad=2, fontsize=7.5)
            ax.xaxis.set_major_locator(MaxNLocator(5))
        else:
            ax.set_xticks([])
        label(37, top - 11, title, fontsize=8.5, fontweight="bold")
        cb = panel(176, top - 13.3, 61, 5)
        cb.imshow(np.linspace(0, 1, 256)[None, :], cmap=cmap, aspect="auto")
        cb.set_axis_off()
        label(172, top - 11, f"{lo:.3g}", color=SUB, fontsize=6.7, ha="right")
        label(241, top - 11, f"{hi:.3g}", color=SUB, fontsize=6.7)
        for k, idx in enumerate(ids):
            ax.axvline(t[idx], color="white", lw=1.65)
            ax.axvline(t[idx], color=INK, linestyle=(0, (3, 2.3)), lw=0.88)
            if j == 0:
                ax.annotate(str(k + 1), (t[idx], extent[3]), xytext=(0, 0), textcoords="offset points",
                            ha="center", va="center", color="white", fontsize=6.6, weight="bold",
                            bbox=dict(boxstyle="circle,pad=0.23", fc=INK, ec="white", lw=0.55))
    for k, idx in enumerate(ids):
        top = tops[k]
        label(306, top - 11, str(k + 1), color="white", fontsize=6.8, ha="center", weight="bold",
              bbox=dict(boxstyle="circle,pad=0.23", fc=INK, ec="none"))
        label(316, top - 11, f"t = {t[idx]:g}", fontsize=8, weight="bold")
        label(465, top - 11, a.position_label + " →", color=SUB, fontsize=7.3, ha="right")
        ax = panel(310, top, 155, 59)
        ax.set_xlim(x[0], x[-1])
        pad = 0.06 * (high - low)
        ax.set_ylim(low - pad, high + pad)
        ax.plot(x, truth[:, idx], lw=1.1, color=INK)
        ax.plot(x, pred[:, idx], lw=1.25, ls=(0, (3, 1.7)), color=TEAL)
        for sign, color in [(1, ORANGE), (-1, BLUE)]:
            ax.fill_between(x, truth[:, idx], pred[:, idx], where=sign * error[:, idx] > 0,
                            lw=0, color=color, alpha=0.24, interpolate=True)
        ax.yaxis.set_major_locator(MaxNLocator(3))
        ax.xaxis.set_major_locator(MaxNLocator(5))
        ax.grid(axis="y", color=RULE, lw=0.5)
        ax.tick_params(axis="both", length=2, pad=2)
    ax = panel(310, tops[2], 155, 59)
    ax.set_xlim(t[0], t[-1])
    ax.set_ylim(0, (mae.max() or 1) * 1.13)
    ax.set_xlabel(a.time_label, fontsize=7.5, labelpad=2)
    ax.yaxis.set_major_locator(MaxNLocator(3))
    ax.xaxis.set_major_locator(MaxNLocator(5))
    ax.grid(axis="y", color=RULE, lw=0.5)
    ax.tick_params(axis="both", length=2, pad=2)
    ax.plot(t, mae, color=BLUE, lw=1.4)
    ax.fill_between(t, 0, mae, color=BLUE, alpha=0.095)
    for k, idx in enumerate(ids):
        ax.axvline(t[idx], color=SUB, linestyle=(0, (3, 2.3)), lw=0.7)
        ax.scatter(t[idx], mae[idx], s=18, color=INK, edgecolors="white", linewidth=0.7, zorder=4,
                   clip_on=False)
        dy = -10 if mae[idx] > 0.74 * ax.get_ylim()[1] else 10
        ax.annotate(str(k + 1), (t[idx], mae[idx]), xytext=(0, dy), textcoords="offset points",
                    ha="center", va="center", fontsize=6.7, color="white", weight="bold",
                    bbox=dict(boxstyle="circle,pad=0.2", fc=INK, ec="none"))
    label(10, 319, "Signed error = prediction − truth. MAE averages absolute errors over positions.",
          fontsize=6.8, color=SUB)
    save(fig, a)


if __name__ == "__main__":
    args = arguments()
    try:
        with plt.rc_context(STYLE):
            draw(args)
    except (ValueError, OSError, csv.Error) as err:
        raise SystemExit(f"{NAME}: {err}")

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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import ConnectionPatch, Rectangle
import numpy as np


ROOT = Path(__file__).resolve().parent
NAME = Path(__file__).stem
EXAMPLE = "0f800025f2916011a8f6e954affc4ba8d07a0c248a0588629773bef0817ba880"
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


def main():
    args = options()
    rows, demo = load(args.csv, ["step", "history", "delta"])
    step, history, delta = columns(rows, ["step", "history", "delta"])
    dt = np.diff(step)
    if dt.min() <= 0 or not np.allclose(dt, dt[0], atol=1e-10):
        raise ValueError("Use strictly increasing, equally spaced steps.")
    changed = np.flatnonzero(delta)
    if changed.size != 1:
        raise ValueError("Exactly one row must contain a nonzero delta.")
    j = changed[0]
    names = [k for k in rows[0] if k.startswith("w") and k[1:].isdigit()]
    horizon = len(names)
    ordered = ["w"+str(i+1) for i in range(horizon)]
    if horizon < 1 or set(ordered) != set(names):
        raise ValueError("Use consecutive weight columns w1, w2, ...")
    weights = columns(rows, ordered)
    clean = weights @ history
    perturbed = history + delta
    after = weights @ perturbed
    response = weights[:, j] * delta[j]
    future = step[-1] + dt[0]*np.arange(1, horizon+1)
    n = len(history)
    fig = plt.figure(figsize=(480/72, 313/72))
    heading(fig, 20, 294, "A", f"Step {step[j]:.4g}   ·   Δx = {delta[j]:+.3g}")
    ax = axes(fig, "intervention", 44, 190, 417, 86)
    ax.grid(axis="y", color=GRID, lw=.52)
    origin = step[-1]+dt[0]/2
    ax.axvspan(origin, future[-1]+dt[0]*.5, color="#F1F5FC", lw=0, zorder=-1)
    ax.axvline(origin, c=MUTED, ls=(0,(2.5,2.5)), lw=.7)
    ax.plot(step, history, c=INK, lw=1.3, label="History")
    marker = "o" if horizon == 1 else None
    ax.plot(future, clean, c=BLUE, lw=1.6, marker=marker, ms=3, label="Clean forecast")
    ax.plot(future, after, c=ORANGE, lw=1.6, marker=marker, ms=3, label="After perturbation")
    ax.annotate("", xy=(step[j], perturbed[j]), xytext=(step[j], history[j]),
                arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.15, shrinkB=3.2, shrinkA=2.3))
    ax.scatter(step[j], history[j], s=19, facecolor="white", edgecolor=INK, lw=1.1, zorder=5)
    ax.scatter(step[j], perturbed[j], s=21, facecolor=ORANGE, edgecolor="white", lw=.7, zorder=5)
    ax.set_xlim(step[0]-.5*dt[0], future[-1]+dt[0]*.5)
    ax.margins(y=.13)
    ax.set_ylabel(args.value_label)
    ax.set_xlabel(args.step_label, labelpad=2)
    ax.xaxis.set_major_locator(MaxNLocator(9))
    ax.yaxis.set_major_locator(MaxNLocator(4))
    fig.legend(*ax.get_legend_handles_labels(), loc="center right",
               bbox_to_anchor=(466/480, 294/313), borderaxespad=0, ncol=3,
               handlelength=1.9, handletextpad=.5, columnspacing=1.45, fontsize=7.6)
    heading(fig, 20, 148, "B", "Linear weights")
    heading(fig, 274, 148, "C", "Change by horizon")
    bottom, height = 43, 89
    heat = axes(fig, "weights", 44, bottom, 172, height)
    amp = np.abs(weights).max() or 1.0
    palette = LinearSegmentedColormap.from_list("signed", ["#CA5425", "#FFF0DF", "#F7F9FD", "#B2C6FA", BLUE], 257)
    image = heat.imshow(weights, cmap=palette, aspect="auto", interpolation="nearest",
                        origin="upper", vmin=-amp, vmax=amp)
    heat.add_patch(Rectangle((j-.5,-.5), 1, horizon, edgecolor=INK, facecolor="none", lw=1.1, clip_on=False))
    xt = np.unique(np.rint(np.linspace(0, n-1, min(5,n))).astype(int))
    yt = np.unique(np.rint(np.linspace(0, horizon-1, min(5,horizon))).astype(int))
    heat.set_xticks(xt)
    heat.set_xticklabels([f"{item:.4g}" for item in step[xt]])
    heat.set_yticks(yt)
    heat.set_yticklabels(yt+1)
    heat.set_xlabel("History step", labelpad=2)
    heat.set_ylabel("Horizon")
    bar = axes(fig, "weight-scale", 140, 146, 53, 4.5)
    fig.colorbar(image, cax=bar, orientation="horizontal", ticks=[])
    label(fig, 136, 148, f"{-amp:.2g}", 6.7, MUTED, align="right")
    label(fig, 197, 148, f"{amp:.2g}", 6.7, MUTED)
    zoom = axes(fig, "input-weight-column", 230, bottom, 13, height)
    zoom.imshow(weights[:,j:j+1], aspect="auto", cmap=palette, vmin=-amp, vmax=amp,
                interpolation="nearest", origin="upper")
    zoom.set_xticks([])
    zoom.set_yticks([])
    for spine in zoom.spines.values():
        spine.set_visible(True)
        spine.set_edgecolor(INK)
    label(fig, 236.5, 32, f"{step[j]:.4g}", 7.2, INK, True, "center")
    for edge in (0,1):
        line = ConnectionPatch(xyA=((j+1)/n,edge), coordsA=heat.transAxes,
                               xyB=(0,edge), coordsB=zoom.transAxes, lw=.64,
                               linestyle=(0,(2,2)), color=MUTED, zorder=1)
        fig.add_artist(line)
    effect = axes(fig, "step-response", 275, bottom, 186, height)
    y = np.arange(horizon)
    effect.set_ylim(horizon-.5,-.5)
    effect.set_yticks(yt)
    effect.set_yticklabels(yt+1)
    effect.xaxis.set_major_locator(MaxNLocator(5))
    effect.grid(axis="x", color=GRID, lw=.52)
    effect.vlines(0,-.5,horizon-.5,color=MUTED,lw=.7)
    effect.hlines(y, 0, response, lw=min(1.35, 57/horizon), color=ORANGE)
    effect.scatter(response, y, color=ORANGE, s=min(12,310/horizon), zorder=4, linewidths=0)
    pad = .08*(np.max(np.abs(response)) or 1)
    effect.set_xlim(min(0, response.min())-pad, max(0, response.max())+pad)
    effect.set_xlabel("Forecast change  (after − clean)",labelpad=2)
    for spine in ("left","right","top"):
        effect.spines[spine].set_visible(False)
    effect.tick_params(axis="y",length=0)
    save(fig, args.out, args.simulated or demo)


if __name__ == "__main__":
    main()

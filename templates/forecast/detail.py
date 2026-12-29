import argparse
import csv
import hashlib
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np


ROOT = Path(__file__).resolve().parent
NAME = Path(__file__).stem
EXAMPLE = "e4ee0152159952428ba91673b4890245f216dfdcedfa8d1cae330c4d5322a774"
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
    parser.add_argument("--value-label", default="Value")
    parser.add_argument("--step-label", default="Time step")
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


def read_series(path):
    header, rows, demo = load(path)
    if not {"step", "actual", "model", "median", "lower", "upper"}.issubset(header):
        raise ValueError("Expected step, actual, model, median, lower and upper.")
    history, truth, forecasts = {}, {}, {}
    for row in rows:
        t, y = float(row["step"]), float(row["actual"])
        if not (np.isfinite(t) and np.isfinite(y)):
            raise ValueError("Steps and observations must be finite.")
        model = row["model"].strip()
        numbers = [row[name].strip() for name in ("lower", "median", "upper")]
        if not model:
            if any(numbers) or t in history:
                raise ValueError("Use one history row per step with all forecast fields empty.")
            history[t] = y
            continue
        values = list(map(float, numbers))
        if not np.isfinite(values).all() or not values[0] <= values[1] <= values[2]:
            raise ValueError(f"Require finite lower <= median <= upper at step {t:g}.")
        if t in truth and truth[t] != y:
            raise ValueError(f"Models have different observations at step {t:g}.")
        truth[t] = y
        curve = forecasts.setdefault(model, {})
        if t in curve:
            raise ValueError(f"Duplicate row for {model} at step {t:g}.")
        curve[t] = values
    if min(len(history), len(truth)) < 2 or max(history) >= min(truth):
        raise ValueError("Use at least two history steps followed by at least two forecast steps.")
    if any(curve.keys() != truth.keys() for curve in forecasts.values()):
        raise ValueError("All models must cover the same forecast steps.")
    x = np.array(sorted(truth))
    y = np.array([truth[t] for t in x])
    full = np.array(sorted({**history, **truth}.items()))
    predictions = {m: np.array([curve[t] for t in x]).T for m, curve in forecasts.items()}
    return full, x, y, predictions, demo


def draw(args):
    full, x, y, predictions, demo = read_series(args.csv)
    size = len(predictions)
    columns = min(3, size) if size != 4 else 2
    nrows = (size + columns - 1)//columns
    height = 275 + (nrows-1)*126
    fig = plt.figure(figsize=(480/72, height/72))
    left, right = 51, 460
    top = rectangle(fig, "full-series", left, height-114, right-left, 76)
    top.set_xlim(full[0, 0], full[-1, 0])
    top.margins(y=.15)
    top.set_ylabel(args.value_label)
    top.grid(axis="y", linewidth=.5, color=GRID)
    top.yaxis.set_major_locator(MaxNLocator(nbins=4))
    top.xaxis.set_major_locator(MaxNLocator(nbins=8))
    top.axvspan(x[0], x[-1], lw=0, color="#FFF0E6")
    top.axvline(x[0], color=ORANGE, linestyle=(0, (3, 2)), lw=1)
    top.plot(*full.T, color=INK, lw=.8)
    label(fig, left, height-21, "a", 9.5, BLUE, True)
    label(fig, left+12, height-21, "Full series", 9, INK, True)
    fig.legend([Line2D([], [], color=INK, lw=1.1), Line2D([], [], color=BLUE, lw=1.35),
                Patch(facecolor="#C4D6FF"), Patch(facecolor="#FFF0E6", edgecolor=ORANGE, lw=.7)],
               ["Observed", "Median", "Prediction interval", "Forecast window"],
               ncol=4, loc="center right", bbox_to_anchor=(right/480, (height-21)/height),
               handlelength=1.6, handletextpad=.5, columnspacing=1.3,
               fontsize=7.3, borderaxespad=0)
    low = min(y.min(), min(a.min() for a in predictions.values()))
    high = max(y.max(), max(a.max() for a in predictions.values()))
    pad = (high-low)*.085 if high > low else max(1, abs(high)*.05)
    gap = 26
    width = (right-left-(columns-1)*gap)/columns
    for idx, (model, (lower, median, upper)) in enumerate(predictions.items()):
        row, col = divmod(idx, columns)
        count = min(columns, size-row*columns)
        span = width
        x0 = left + (span+gap)*(col+(columns-count)/2)
        y0 = height-232-126*row
        panel = rectangle(fig, f"window-{idx+1}", x0, y0, span, 79)
        panel.set_xlim(x[0], x[-1])
        panel.set_ylim(low-pad, high+pad)
        ticks = np.unique(np.round(np.linspace(0, len(x)-1, min(3, len(x)))).astype(int))
        panel.set_xticks(x[ticks])
        panel.yaxis.set_major_locator(MaxNLocator(nbins=4))
        panel.grid(axis="y", linewidth=.5, color=GRID)
        if col == 0:
            panel.set_ylabel(args.value_label)
        else:
            panel.tick_params(axis="y", labelleft=False, left=False)
        panel.fill_between(x, lower, upper, color="#C4D6FF", lw=0)
        panel.plot(x, median, color=BLUE, lw=1.25)
        panel.plot(x, y, color=INK, lw=.93)
        tag = chr(98+idx) if idx < 25 else str(idx+2)
        label(fig, x0, y0+91, tag, 9, BLUE, True)
        label(fig, x0+11, y0+91, model, min(8.4, 1.55*(span-66)/max(1, len(model))), INK, True)
        mae = np.mean(np.abs(y-median))
        label(fig, x0+span, y0+91, f"MAE {mae:.3g}", 7.1, MUTED, align="right")
    label(fig, (left+right)/2, 19, args.step_label)
    save(fig, args.out, demo or args.simulated)


if __name__ == "__main__":
    try:
        draw(options())
    except (ValueError, OSError, csv.Error) as error:
        raise SystemExit(str(error))

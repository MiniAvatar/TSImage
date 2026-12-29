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
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parent
NAME = "gain"
DEMO = "309d1aeb33cd117cb678423f955a11df8ef00e9490b0e82b279f51a3176f4e06"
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
    p = argparse.ArgumentParser(description="Draw gain from a paired experiment table.")
    p.add_argument("input_path", nargs="?", type=Path)
    p.add_argument("output_dir", nargs="?", type=Path)
    p.add_argument("--csv", type=Path, help="Input CSV, UTF-8")
    p.add_argument("--out", type=Path, help="Output directory")
    p.add_argument("--simulated", action="store_true", help="Label other synthetic input")
    p.add_argument("--bandwidth", type=float, help="Gaussian kernel bandwidth in percentage points")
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



def data_from(a):
    rows = rows_from(a, ("sample", "group", "component", "loss_without", "loss_full"))
    groups = list(dict.fromkeys(r[1] for r in rows))
    components = list(dict.fromkeys(r[2] for r in rows))
    if len(groups) != 2:
        raise ValueError("Split violins require exactly two groups.")
    gains, full = {}, {group: {} for group in groups}
    for sample, group, component, missing, complete in rows:
        baseline, loss = float(missing), float(complete)
        if not np.isfinite([baseline, loss]).all() or baseline <= 0 or loss < 0:
            raise ValueError("Expected finite loss_without > 0 and loss_full >= 0.")
        if full[group].setdefault(sample, loss) != loss:
            raise ValueError(f"Inconsistent full loss for {group!r}, sample {sample!r}.")
        if (component, group, sample) in gains:
            raise ValueError(f"Duplicate {component!r} for {group!r}, sample {sample!r}.")
        gains[component, group, sample] = 100 * (1 - loss / baseline)
    if any(len(samples) < 2 for samples in full.values()):
        raise ValueError("Provide at least two samples per group.")
    series = []
    for component in components:
        for group in groups:
            for sample in full[group]:
                if (component, group, sample) not in gains:
                    raise ValueError(f"Missing {component!r} for {group!r}, sample {sample!r}.")
            series.append(np.array([gains[component, group, s] for s in full[group]]))
    if not np.isfinite(np.concatenate(series)).all():
        raise ValueError("Relative changes must be finite.")
    return components, groups, series


def density(grid, values, h):
    z = np.zeros_like(grid)
    for start in range(0, len(values), 1024):
        u = (grid[:, None] - values[None, start:start + 1024]) / h
        z += np.exp(-0.5 * u ** 2).sum(axis=1)
    return z / (len(values) * h * np.sqrt(2 * np.pi))


def draw(a):
    components, groups, series = data_from(a)
    values = np.concatenate(series)
    h = a.bandwidth
    if h is None:
        std = values.std(ddof=1)
        robust = np.diff(np.percentile(values, [25, 75]))[0] / 1.349
        scale = min(std, robust) if robust > 0 else std
        h = 0.9 * scale * np.median([len(v) for v in series]) ** (-0.2)
        if h < np.finfo(float).eps * max(1.0, np.abs(values).max()):
            h = max(0.1, 0.02 * abs(values[0]))
    if not np.isfinite(h) or h <= 0:
        raise ValueError("--bandwidth must be a positive finite number.")
    lo, hi = values.min() - 2.5 * h, values.max() + 2.5 * h
    points = max(400, int((hi - lo) * 6 / h))
    if points > 6000:
        raise ValueError("The bandwidth is too small for this range. Increase --bandwidth.")
    grid = np.linspace(lo, hi, points)
    densities = np.stack([density(grid, v, h) for v in series])
    widths = 0.395 * densities / densities.max()
    labels = [textwrap.fill(c, 13, break_on_hyphens=False) for c in components]
    group_names = [textwrap.fill(g, 19, break_on_hyphens=False) for g in groups]
    group_lines = max(t.count("\n") for t in group_names)
    tick_lines = max(t.count("\n") for t in labels)
    base = 66 + 9 * tick_lines
    width, height = max(480, 68 + 80 * len(components)), base + 200 + 8 * group_lines
    fig = plt.figure(figsize=(width / 72, height / 72))
    ax = fig.add_axes([49 / width, base / height, (width - 62) / width, 163 / height])
    ax.set_xlim(-0.5, len(labels) - 0.5)
    margin = 0.025 * (max(hi, 0) - min(lo, 0))
    ax.set_ylim(min(lo, 0) - margin, max(hi, 0) + margin)
    ax.set_ylabel("Error reduction (%)", labelpad=4)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
    ax.set_xticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, fontsize=8.1, color=INK, fontweight="bold")
    ax.tick_params(axis="x", length=0, pad=6)
    ax.grid(axis="y", color=RULE, linewidth=0.5)
    ax.axhline(0, color=SUB, linewidth=0.8, dashes=(4, 3))
    colors = [BLUE, TEAL]
    legend = [Patch(facecolor=color, label=f"{name}  (n={len(series[k])})")
              for k, (name, color) in enumerate(zip(group_names, colors))]
    legend += [Line2D([], [], color=INK, linestyle="none", marker="o", markersize=4.4, label="Mean"),
               Line2D([], [], color=INK, linewidth=1.7, label="Median")]
    fig.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.517, 1 - 10 / height),
               frameon=False, ncol=4, fontsize=7.6, handlelength=1.25, columnspacing=2.2)
    for y, title in [(41, "Mean"), (27, "Median")]:
        fig.text(46 / width, y / height, title, va="center", ha="right", fontsize=7.4, color=SUB)
    fig.add_artist(Line2D([11 / width, 1 - 13 / width], [50 / height] * 2,
                          transform=fig.transFigure, linewidth=0.6, color=RULE))
    rng = np.random.default_rng(2026)
    show_samples = max(map(len, series)) <= 70
    for k, v in enumerate(series):
        i, side = divmod(k, 2)
        direction = 2 * side - 1
        color = colors[side]
        keep = (grid >= v.min() - 2.5 * h) & (grid <= v.max() + 2.5 * h)
        edge = i + direction * widths[k, keep]
        ax.fill_betweenx(grid[keep], i, edge, color=color, linewidth=0, alpha=0.22)
        ax.plot(edge, grid[keep], color=color, linewidth=0.95)
        if show_samples:
            local = np.interp(v, grid, widths[k])
            ax.scatter(i + direction * local * rng.uniform(0.1, 0.89, len(v)), v,
                       color=color, s=4.6, alpha=0.45, linewidths=0, zorder=3)
        mean, median = np.mean(v), np.median(v)
        x = i + 0.125 * direction
        ax.plot([x - 0.072, x + 0.072], [median] * 2, linewidth=1.75, color=color, zorder=4)
        ax.scatter(x, mean, s=26, color=color, edgecolor="white", linewidth=0.8, zorder=5)
        xp = (49 + (i + 0.5) * (width - 62) / len(labels) + 18 * direction) / width
        for y, stat in [(41, mean), (27, median)]:
            label = f"{stat:+.1f}" if abs(stat) >= 0.05 else "0.0"
            if len(label) > 7:
                label = f"{stat:.1e}"
            fig.text(xp, y / height, label, color=color, va="center", ha="center", fontsize=7.7,
                     fontweight="bold")
    note = "Positive values indicate lower loss in the full model."
    if show_samples:
        note += "    Small dots show individual samples."
    fig.text(11 / width, 0.017, note, fontsize=6.8, color=SUB, va="bottom")
    save(fig, a)
if __name__ == "__main__":
    args = arguments()
    try:
        with plt.rc_context(STYLE):
            draw(args)
    except (ValueError, OSError, csv.Error) as err:
        raise SystemExit(f"{NAME}: {err}")

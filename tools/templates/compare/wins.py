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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent
NAME = "wins"
DEMO = "0cca7f50d31e9a0b6e6c026195f714fd956ac8007de93c3b86fb87cdc5aa4caa"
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
    p = argparse.ArgumentParser(description="Draw wins from a paired experiment table.")
    p.add_argument("input_path", nargs="?", type=Path)
    p.add_argument("output_dir", nargs="?", type=Path)
    p.add_argument("--csv", type=Path, help="Input CSV, UTF-8")
    p.add_argument("--out", type=Path, help="Output directory")
    p.add_argument("--simulated", action="store_true", help="Label other synthetic input")
    p.add_argument("--resamples", type=int, default=2000, help="Paired bootstrap draws, or 0 to omit intervals")
    p.add_argument("--seed", type=int, default=17)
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


def paired_scores(loss, draws, seed):
    n, m = loss.shape
    if draws < 0 or draws == 1:
        raise ValueError("--resamples must be 0 or at least 2.")
    if draws and n < 2:
        raise ValueError("At least two tasks are needed for intervals. Use --resamples 0 for one task.")
    left, right = loss[:, :, None], loss[:, None, :]
    rate = (left < right).astype(float) + 0.5 * (left == right)
    gain = 1.0 - left / right
    values = 100 * np.stack((rate, gain), axis=1).reshape(n, -1)
    if not np.isfinite(values).all():
        raise ValueError("Loss ratios must be finite.")
    means = values.mean(axis=0).reshape(2, m, m)
    if not draws:
        return means, None
    rng = np.random.default_rng(seed)
    probs = np.full(n, 1.0 / n)
    draws_out = np.empty((draws, values.shape[1]))
    chunk = max(1, min(256, 1_000_000 // n))
    for start in range(0, draws, chunk):
        stop = min(start + chunk, draws)
        weights = rng.multinomial(n, probs, size=stop - start)
        draws_out[start:stop] = (weights / n) @ values
    bounds = np.percentile(draws_out, [2.5, 97.5], axis=0).reshape(2, 2, m, m)
    return means, bounds


def number(v, digits):
    if abs(v) < 0.5 * 10 ** -digits:
        v = 0
    if abs(v) > 999:
        return f"{v:.1e}"
    return f"{v:.{digits}f}"


def draw(a):
    rows = rows_from(a, ("task", "model", "loss"))
    keyed = {}
    for task, model, value in rows:
        if (task, model) in keyed:
            raise ValueError(f"Duplicate result for task {task!r}, model {model!r}.")
        keyed[task, model] = float(value)
    tasks = list(dict.fromkeys(row[0] for row in rows))
    models = list(dict.fromkeys(row[1] for row in rows))
    n, m = len(tasks), len(models)
    if m < 2:
        raise ValueError("Provide at least two models.")
    for task in tasks:
        for model in models:
            if (task, model) not in keyed:
                raise ValueError(f"No paired loss for task {task!r}, model {model!r}.")
    losses = np.array([[keyed[t, name] for name in models] for t in tasks])
    if not np.isfinite(losses).all() or (losses <= 0).any():
        raise ValueError("Provide strictly positive finite losses for relative comparisons.")
    estimates, intervals = paired_scores(losses, a.resamples, a.seed)
    maxval = max(abs(estimates[1]).max(), 0.1)
    tick = 10.0 ** np.floor(np.log10(maxval))
    limit = np.ceil(2 * maxval / tick) * tick / 2
    labels = [textwrap.fill(t, width=8, break_on_hyphens=False) for t in models]
    lines = max(t.count("\n") + 1 for t in labels)
    left, gap, right = 48, 20, 10
    width = max(480, left + gap + right + 80 * m)
    pw = (width - left - gap - right) / 2
    row_h = max(31 if a.resamples else 24, 8 * lines + 5)
    ph = row_h * m
    top = 33 + 8 * lines
    height = top + ph + 54
    fig = plt.figure(figsize=(width / 72, height / 72))
    cmap = LinearSegmentedColormap.from_list("paired", ["#B65432", "#FBE1D5", "#F7F9FC", "#C1E5E0", "#08736E"], N=257)
    cmap.set_bad("#F0F3F7")
    for k, (title, low, high) in enumerate([("Win rate (%)", 0, 100), ("Mean relative gain (%)", -limit, limit)]):
        x0 = left + k * (pw + gap)
        fig.text(x0 / width, 1 - 14 / height, "AB"[k], color=BLUE, fontsize=10, fontweight="bold", va="center")
        fig.text((x0 + 14) / width, 1 - 14 / height, title, fontsize=10, fontweight="bold", va="center")
        ax = fig.add_axes([x0 / width, 54 / height, pw / width, ph / height])
        mat = np.ma.array(estimates[k], mask=np.eye(m, dtype=bool))
        im = ax.imshow(mat, cmap=cmap, vmin=low, vmax=high, interpolation="nearest", aspect="auto")
        ax.set_xticks(np.arange(m))
        ax.set_xticklabels(labels, fontsize=7.2)
        ax.xaxis.tick_top()
        ax.set_yticks(np.arange(m))
        ax.set_yticklabels(labels if k == 0 else [], fontsize=7.2)
        ax.tick_params(axis="both", length=0, pad=4, colors=INK)
        for sp in ax.spines.values():
            sp.set_visible(False)
        for b in np.arange(0.5, m - 1):
            ax.axvline(b, color="white", linewidth=1.6)
            ax.axhline(b, color="white", linewidth=1.6)
        for i in range(m):
            for j in range(m):
                if i == j:
                    ax.text(j, i, "—", ha="center", va="center", color="#9CAAC0")
                    continue
                score = estimates[k, i, j]
                col = np.array(cmap(im.norm(score))[:3])
                luminance = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
                ink = INK if luminance @ [0.2126, 0.7152, 0.0722] > 0.22 else "white"
                value = number(score, 1)
                ax.text(j, i - (0.15 if intervals is not None else 0), value,
                        va="center", ha="center", fontsize=min(8.6, 52 / len(value)), color=ink, fontweight="bold")
                if intervals is not None:
                    lo, hi = intervals[:, k, i, j]
                    ci = f"[{number(lo, 0)}, {number(hi, 0)}]"
                    ax.text(j, i + 0.18, ci, va="center", ha="center",
                            fontsize=min(6.6, 66 / len(ci)), color=ink)
        bar_ax = fig.add_axes([(x0 + 6) / width, 38 / height, (pw - 12) / width, 4.5 / height])
        cb = fig.colorbar(im, cax=bar_ax, orientation="horizontal", ticks=[low, (low + high) / 2, high],
                          format=FuncFormatter(lambda v, _: f"{v:g}"))
        cb.outline.set_visible(False)
        cb.ax.tick_params(length=0, labelsize=6.9, pad=3)
    note = f"Row versus column   ·   {n} paired tasks   ·   Ties count as half a win"
    if a.resamples:
        note += "   ·   95% bootstrap intervals"
    fig.text(10 / width, 0.017, note, fontsize=6.8, color=SUB, va="bottom")
    save(fig, a)


if __name__ == "__main__":
    args = arguments()
    try:
        with plt.rc_context(STYLE):
            draw(args)
    except (ValueError, OSError, csv.Error) as err:
        raise SystemExit(f"{NAME}: {err}")

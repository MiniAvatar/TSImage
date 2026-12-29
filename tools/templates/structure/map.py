import argparse
import csv
import hashlib
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parent
NAME = "map"
DEMO = "42d3c5074cfc68649c3eb8d319268e5f03ae4d00dc625bc35676e36eb6f51cae"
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
    p = argparse.ArgumentParser(description="Draw map from a time series table.")
    p.add_argument("input_path", nargs="?", type=Path)
    p.add_argument("output_dir", nargs="?", type=Path)
    p.add_argument("--csv", type=Path, help="Input CSV, UTF-8")
    p.add_argument("--out", type=Path, help="Output directory")
    p.add_argument("--simulated", action="store_true", help="Label other synthetic input")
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


STYLES = {"observed": (BLUE, "o"), "generated": (TEAL, "D")}


def records(a):
    rows = rows_from(a, ("sample_id", "source", "x", "y", "pair", "wave"))
    data, pairs = {}, {}
    for key, source, x, y, pair, wave in rows:
        source = source.lower()
        if key in data:
            raise ValueError(f"Duplicate sample_id {key!r}.")
        if source not in STYLES:
            raise ValueError("Use observed or generated in the source column.")
        xy = np.array([x, y], dtype=float)
        values = np.array(wave.split(), dtype=float)
        if not np.isfinite(xy).all() or len(values) < 2 or not np.isfinite(values).all():
            raise ValueError(f"Provide finite coordinates and at least two values for {key!r}.")
        data[key] = (source, xy, values)
        if not pair:
            continue
        if len(pair) > 3 or len(key) > 18:
            raise ValueError("Keep pair codes within 3 characters and highlighted IDs within 18.")
        group = pairs.setdefault(pair, {})
        if source in group:
            raise ValueError(f"Duplicate {source} sample in pair {pair!r}.")
        group[source] = key
    if not 2 <= len(pairs) <= 8:
        raise ValueError("Highlight 2 to 8 pairs by filling in the pair column only for those rows.")
    for name, keys in pairs.items():
        if len(keys) != 2:
            raise ValueError(f"Pair {name!r} requires an observed and a generated sample.")
        if len({len(data[key][2]) for key in keys.values()}) != 1:
            raise ValueError(f"The two waveforms in pair {name!r} must have the same length.")
    return data, pairs


def draw(a):
    data, pairs = records(a)
    nrows = (len(pairs) + 1) // 2
    height = 52 + 79 * max(nrows, 3)
    fig, label, panel = canvas(height)
    label(11, 14, "Joint embedding", fontsize=10, fontweight="bold")
    label(113, 14, f"{len(data):,} series", fontsize=7.4, color=SUB)
    for x, name in [(234, "observed"), (313, "generated"), (398, "selected pair")]:
        col, shape = STYLES.get(name, (ORANGE, "o"))
        fig.add_artist(Line2D([x / WIDTH], [1 - 14 / height], transform=fig.transFigure,
                              linestyle="none", marker=shape, markersize=6 if x == 398 else 4.7,
                              markeredgewidth=1.1 if x == 398 else 0, markeredgecolor=col,
                              markerfacecolor="white" if x == 398 else col))
        label(x + 7, 14, name.capitalize(), fontsize=7.5)
    top, bottom = 28, height - 24
    center = np.array([WIDTH / 2, (top + bottom) / 2])
    xy = np.array([v[1] for v in data.values()])
    mid = (xy.max(axis=0) + xy.min(axis=0)) / 2
    stretch = np.ptp(xy, axis=0)
    if np.any(stretch <= 0):
        raise ValueError("Use a two-dimensional embedding with nonzero span along both axes.")
    scale = min(205 / stretch[0], (bottom - top - 21) / stretch[1])
    loc = {k: center + (v[1] - mid) * [scale, -scale] for k, v in data.items()}
    scatter = panel(0, 0, WIDTH, height)
    scatter.set_xlim(0, WIDTH)
    scatter.set_ylim(height, 0)
    scatter.set_axis_off()
    size = float(np.clip(20 * (500 / len(data)) ** 0.7, 1.6, 22))
    for source, (col, shape) in STYLES.items():
        points = np.stack([loc[key] for key, v in data.items() if v[0] == source])
        scatter.scatter(*points.T, s=size * (0.82 if shape == "D" else 1), c=col, alpha=0.67,
                        marker=shape, edgecolors="white", linewidths=0.25, rasterized=len(data) > 3000)
    anchors = {}
    for code, keys in pairs.items():
        p, q = [loc[key] for key in keys.values()]
        anchors[code] = ((p + q) / 2, max(7, np.linalg.norm(p - q) / 2 + 4))
    ordered = sorted(anchors, key=lambda c: anchors[c][0][0])
    for side, subset in enumerate([ordered[:nrows], ordered[nrows:]]):
        left = 11 if side == 0 else 377
        cx = 114 if side == 0 else 366
        subset.sort(key=lambda c: anchors[c][0][1])
        for j, code in enumerate(subset):
            cy = top + (j + 0.5) * (bottom - top) / len(subset)
            anchor, radius = anchors[code]
            target = np.array([cx, cy])
            distance = np.linalg.norm(anchor - target)
            if radius > distance - 10:
                raise ValueError(f"Select a closer pair in projection space for {code!r}.")
            direction = (target - anchor) / distance
            line = np.stack((anchor + direction * radius, target - direction * 6))
            for stroke, color in [(2.8, "white"), (0.85, "#BD7957")]:
                scatter.plot(*line.T, lw=stroke, color=color, solid_capstyle="round", zorder=3)
            scatter.add_patch(Circle(anchor, radius, edgecolor="white", facecolor=(1, 1, 1, 0.83),
                                     lw=3, zorder=4))
            scatter.add_patch(Circle(anchor, radius, edgecolor=ORANGE, facecolor="none", lw=1.3, zorder=5))
            scatter.add_patch(Circle(target, 6.6, edgecolor="none", facecolor="#FDE9DD", zorder=4))
            scatter.text(cx, cy, code, ha="center", va="center", fontsize=min(7.4, 16 / len(code)),
                         color="#A54A21", weight="bold", zorder=5)
            values = np.concatenate([data[v][2] for v in pairs[code].values()])
            lo, hi = values.min(), values.max()
            pad = (hi - lo or 1.0) * 0.08
            for k, (source, (col, marker)) in enumerate(STYLES.items()):
                key = pairs[code][source]
                px, py = loc[key]
                scatter.scatter(px, py, marker=marker, s=20, c=col, edgecolors="white",
                                linewidths=0.65, zorder=6)
                wave = data[key][2]
                y = cy - 34 + 35 * k
                label(left, y + 4, key, color=col, fontweight="bold", fontsize=min(7, 117 / len(key)))
                ax = panel(left, y + 10, 92, 22.5)
                ax.set_xlim(0, len(wave) - 1)
                ax.set_ylim(lo - pad, hi + pad)
                ax.set_axis_off()
                ax.axhline((lo + hi) / 2, color=RULE, lw=0.6, ls=(0, (2, 2)))
                ax.plot(wave, color=col, lw=1, solid_capstyle="round")
    label(11, height - 8, "Each pair shares a time span and value scale. Dashed lines mark the midrange.",
          fontsize=6.8, color=SUB)
    save(fig, a)


if __name__ == "__main__":
    args = arguments()
    try:
        with plt.rc_context(STYLE):
            draw(args)
    except (ValueError, OSError, csv.Error) as err:
        raise SystemExit(f"{NAME}: {err}")

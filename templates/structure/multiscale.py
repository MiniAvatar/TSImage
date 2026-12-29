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
NAME = "multiscale"
DEMO = "c1da992847c6970e9f1df2bade70c4fabc37b229aef63a7d27f3571a667cbe4f"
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
    p = argparse.ArgumentParser(description="Draw multiscale from a time series table.")
    p.add_argument("input_path", nargs="?", type=Path)
    p.add_argument("output_dir", nargs="?", type=Path)
    p.add_argument("--csv", type=Path, help="Input CSV, UTF-8")
    p.add_argument("--out", type=Path, help="Output directory")
    p.add_argument("--simulated", action="store_true", help="Label other synthetic input")
    p.add_argument("--unit", default="h", help="Unit of the time column")
    p.add_argument("--periods", nargs=3, type=int, help="Three periods in sample counts")
    p.add_argument("--scales", nargs=3, type=int, default=[1, 2, 4], help="Three averaging widths in samples")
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


COLORS = [BLUE, TEAL, ORANGE]


def spectrum(values):
    n = len(values)
    weights = np.hanning(n)
    amplitude = 2 * np.abs(np.fft.rfft((values - values.mean()) * weights)) / weights.sum()
    amplitude[0] = 0.0
    if n % 2 == 0:
        amplitude[-1] /= 2
    return amplitude


def find_periods(amp, n):
    peaks = np.flatnonzero((amp[1:-1] > amp[:-2]) & (amp[1:-1] >= amp[2:])) + 1
    candidates = sorted(peaks, key=lambda j: -amp[j])
    chosen, bins = [], []
    for j in candidates:
        period = int(round(n / j))
        if j >= 2 and period >= 3 and period not in chosen and amp[j] > 1e-10 * amp.max():
            chosen.append(period)
            bins.append(j)
        if len(chosen) == 3:
            return chosen, bins
    raise ValueError("Fewer than three distinct interior peaks. Supply three periods with --periods.")


def folded(z, period, scale):
    count = (len(z) + period - 1) // period
    x = np.append(np.arange(0, period, scale), period)
    padded = np.pad(z, (0, count * period - len(z)), constant_values=np.nan).reshape(count, period)
    valid = np.isfinite(padded)
    sums = np.add.reduceat(np.where(valid, padded, 0.0), x[:-1], axis=1)
    sizes = np.add.reduceat(valid.astype(int), x[:-1], axis=1)
    means = np.divide(sums, sizes, out=np.full_like(sums, np.nan), where=sizes > 0)
    return x / period, np.arange(count + 1), means


def draw(a):
    data = np.asarray(rows_from(a, ("time", "value")), dtype=float)
    time, values = data[data[:, 0].argsort()].T
    n = len(time)
    if n < 16 or not np.isfinite(data).all() or np.ptp(values) == 0:
        raise ValueError("Provide at least 16 finite, nonconstant observations.")
    dt = (time[-1] - time[0]) / (n - 1)
    if dt <= 0 or not np.allclose(np.diff(time), dt, rtol=1e-5, atol=1e-9 * dt):
        raise ValueError("Time values must be unique and evenly spaced.")
    if not a.unit.strip() or len(a.unit) > 10:
        raise ValueError("Use a short time unit such as h, min, or s.")
    amp = spectrum(values)
    periods, bins = (a.periods, None) if a.periods else find_periods(amp, n)
    if len(set(periods)) != 3 or min(periods) < 2 or max(periods) > n // 2:
        raise ValueError("Use three different periods between 2 and half the series length, in samples.")
    if len(set(a.scales)) != 3 or min(a.scales) < 1:
        raise ValueError("Use three distinct, positive averaging widths.")
    freq = np.fft.rfftfreq(n, dt)
    targets = freq[bins] if bins is not None else 1 / (np.array(periods) * dt)
    fmax = min(0.5 / dt, max(1.33 * targets.max(), 6 / (n * dt)))
    z = (values - values.mean()) / values.std()
    vmax = np.ceil(np.max(np.abs(z)) * 2) / 2
    cmap = LinearSegmentedColormap.from_list("level", ["#243F9B", "#8AAEE3", "#F8FAFC", "#F7AD78", "#B74725"])
    cmap.set_bad("#CCD4DD")
    height = 348
    fig, label, panel = canvas(height)
    for x, y, letter, text in [(11, 12, "A", "Signal"), (252, 12, "B", "Amplitude spectrum"),
                               (11, 119, "C", "Period folds")]:
        label(x, y, letter, fontsize=10, color=BLUE, fontweight="bold")
        label(x + 14, y, text, fontsize=10, fontweight="bold")
    label(230, 12, f"{n} samples   ·   Δt = {dt:g} {a.unit}", fontsize=7.1, ha="right", color=SUB)
    sa = panel(35, 26, 195, 54)
    sa.plot(time, values, lw=0.8, color=INK)
    sa.set_xlim(time[0], time[-1])
    sa.margins(y=0.09)
    sa.set_ylabel("Value", fontsize=7.5, labelpad=3)
    sa.set_xlabel(f"Time ({a.unit})", fontsize=7.4, labelpad=2)
    sa.xaxis.set_major_locator(MaxNLocator(5))
    sa.yaxis.set_major_locator(MaxNLocator(3))
    sa.grid(axis="y", color=RULE, lw=0.45)
    for start in range(0, n, 2 * periods[0]):
        sa.axvspan(time[start], time[0] + dt * (start + periods[0]), facecolor=BLUE, alpha=0.08, lw=0)
    fa = panel(271, 26, 192, 54)
    fa.set_xlim(0, fmax * 1.025)
    high = max(amp[freq <= fmax].max(), np.interp(targets, freq, amp).max()) or 1.0
    fa.set_ylim(0, high * 1.33)
    fa.plot(freq, amp, lw=0.85, color=SUB)
    fa.fill_between(freq, 0, amp, color=RULE)
    fa.set_xlabel(f"Frequency (cycles/{a.unit})", fontsize=7.4, labelpad=2)
    fa.xaxis.set_major_locator(MaxNLocator(5))
    fa.yaxis.set_major_locator(MaxNLocator(3))
    fa.grid(axis="y", color=RULE, lw=0.45)
    placed = []
    for index, (f, color) in enumerate(zip(targets, COLORS)):
        peak = np.interp(f, freq, amp)
        fa.vlines(f, 0, peak, color=color, lw=1.35)
        fa.scatter(f, peak, color=color, s=13, zorder=3)
        px = 271 + 192 * f / (fmax * 1.025)
        py = 80 - 54 * peak / (high * 1.33)
        x, y = min(max(px, 277), 462), py - 9.5
        while any(abs(x - xp) < 12 and abs(y - yp) < 12 for xp, yp in placed):
            x += 13 if px < 365 else -13
        placed.append((x, y))
        if abs(x - px) > 1:
            fig.add_artist(Line2D([px / WIDTH, x / WIDTH], [1 - py / height, 1 - y / height],
                                  color=color, lw=0.7, transform=fig.transFigure))
        label(x, y, str(index + 1), color="white", fontsize=6.7, fontweight="bold", ha="center",
              bbox=dict(boxstyle="circle,pad=0.21", fc=color, ec="none"))
    label(314, 119, "Signal (z)", fontsize=7.2, color=SUB, ha="right")
    ca = panel(340, 116, 97, 5.5)
    ca.imshow(np.linspace(-1, 1, 256)[None, :], aspect="auto", cmap=cmap)
    ca.set_axis_off()
    label(335, 119, f"−{vmax:g}", ha="right", color=SUB, fontsize=6.7)
    label(442, 119, f"+{vmax:g}", color=SUB, fontsize=6.7)
    label(11, 139, "Period", fontsize=7.6, color=SUB, fontweight="bold")
    for j, scale in enumerate(a.scales):
        text = f"{scale}×    ·    {scale * dt:g} {a.unit} per bin"
        label(134 + 134 * j, 139, text, fontsize=7.5, color=INK, ha="center", fontweight="bold")
    for i, (p, color) in enumerate(zip(periods, COLORS)):
        y = 149 + 51 * i
        label(16, y + 15, str(i + 1), color="white", ha="center", fontsize=7, weight="bold",
              bbox=dict(boxstyle="circle,pad=0.21", fc=color, ec="none"))
        period_label = f"{p * dt:.4g} {a.unit}"
        label(26, y + 15, period_label, fontsize=min(8.2, 64 / len(period_label)), color=INK, weight="bold")
        label(26, y + 28, f"{p} steps", fontsize=7, color=SUB)
        for j, scale in enumerate(a.scales):
            ax = panel(73 + j * 134, y, 122, 43)
            if p < scale * 2:
                ax.set_facecolor("#F3F5F9")
                ax.text(0.5, 0.5, "Below resolution", ha="center", va="center", fontsize=7, color=SUB)
            else:
                x, cycles, folded_z = folded(z, p, scale)
                ax.pcolormesh(x, cycles, folded_z, vmin=-vmax, vmax=vmax, cmap=cmap,
                              shading="flat", rasterized=folded_z.size > 15000)
                ax.set_ylim(cycles[-1], 0)
            ax.set_xlim(0, 1)
            ax.set_yticks([])
            ax.set_xticks([0, 0.5, 1] if i == 2 else [])
            if i == 2:
                ax.set_xticklabels(["0", "0.5", "1"])
                ax.tick_params(axis="x", length=2, pad=2)
            for sp in ax.spines.values():
                sp.set_visible(False)
    label(268, 317, "Phase within a cycle", fontsize=7.5, ha="center")
    label(11, 338, "Rows run from earlier to later cycles. Signal shading alternates by period 1.",
          fontsize=6.8, color=SUB)
    save(fig, a)


if __name__ == "__main__":
    args = arguments()
    try:
        with plt.rc_context(STYLE):
            draw(args)
    except (ValueError, OSError, csv.Error) as err:
        raise SystemExit(f"{NAME}: {err}")

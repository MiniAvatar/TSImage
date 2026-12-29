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
    parser.add_argument("--period", type=float, help="Highlight the nearest period in samples")
    parser.add_argument("--simulated", action="store_true")
    args = parser.parse_args()
    if args.csv and args.source or args.out and args.destination:
        parser.error("Pass each path only once.")
    source = (args.csv or args.source or EXAMPLE).expanduser().resolve()
    out = (args.out or args.destination or HERE).expanduser().resolve()
    return source, out, args.period, args.simulated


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
    if simulated or hashlib.sha256(source.read_bytes()).hexdigest() == "651a48e173e1da1cc4ba1410dd8b197261f5abadb051fd84aceecaf106233ee4":
        label(fig, 471, 7, "Simulated data", 6.5, MUTED, ha="right")
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf", "png"):
        fig.savefig(out / (NAME + "." + ext), dpi=300)
    plt.close(fig)


def load_forecasts(source):
    header, rows = read_rows(source)
    if header[:2] != ["step", "truth"] or len(header) < 3 or len(rows) < 8:
        raise ValueError("Expected step,truth and one or more forecast columns with at least 8 rows.")
    values = np.asarray(rows, dtype=float)
    if not np.isfinite(values).all() or not np.array_equal(values[:, 0], np.arange(len(values))):
        raise ValueError("Expected ordered steps 0,...,n-1 and finite values.")
    return header[2:], values[:, 0], values[:, 1:]


def spectrum(series):
    n = len(series)
    freq = np.fft.rfftfreq(n, d=1.0)
    centered = series - series.mean(axis=0)
    amplitude = np.abs(np.fft.rfft(centered, axis=0)) / n
    amplitude[1:(n + 1) // 2] *= 2
    amplitude[0] = 0
    return freq, amplitude


def target_bin(freq, amplitude, period):
    if period is not None:
        if not np.isfinite(period) or not 2 <= period <= 1 / freq[1]:
            raise ValueError("Period must be between 2 samples and the input length.")
        return int(np.argmin(np.abs(freq[1:] - 1 / period))) + 1
    delta = np.abs(amplitude[1:, 0] - amplitude[1:, 1])
    if np.allclose(delta, 0):
        return None
    return 1 + int(np.argmax(delta))


def key(ax, x, text, color, dashed=False):
    ax.plot([x, x + 0.068], [1.155, 1.155], transform=ax.transAxes, clip_on=False,
            lw=1.2, color=color, linestyle=(0, (3, 1.5)) if dashed else "-")
    ax.text(x + 0.084, 1.155, text, transform=ax.transAxes, fontsize=7.8, va="center")


def main():
    source, out, period, simulated = options()
    names, t, series = load_forecasts(source)
    freq, amp = spectrum(series)
    k = target_bin(freq, amp, period)
    height = 61 + len(names) * 97
    fig = canvas(height)
    heading(fig, 39, height - 14, "a", "Time domain")
    heading(fig, 308, height - 14, "b", "Amplitude spectrum")
    padding = np.ptp(series) * 0.08 if np.ptp(series) else 1
    lo, hi = series.min() - padding, series.max() + padding
    ceiling = 1.13 * amp.max() if amp.max() > 0 else 1.0
    colors = (BLUE, TEAL, ORANGE, "#775DA7")
    for i, name in enumerate(names):
        y = 40 + (len(names) - 1 - i) * 97
        time = axes(fig, 39, y, 218, 67)
        spec = axes(fig, 308, y, 157, 67)
        color = colors[i % len(colors)]
        for ax in (time, spec):
            ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=3, min_n_ticks=2))
            ax.grid(axis="y")
            if i < len(names) - 1:
                ax.tick_params(axis="x", labelbottom=False)
        time.plot(t, series[:, 0], color=INK, lw=1.15)
        time.plot(t, series[:, i + 1], ls=(0, (3, 1.5)), color=color, lw=1.2)
        time.xaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=6, integer=True))
        time.set(xlim=(t[0], t[-1]), ylim=(lo, hi), ylabel="Value")
        key(time, 0, "Truth", INK)
        key(time, 0.32, name, color, dashed=True)
        spec.plot(freq, amp[:, 0], color=INK, lw=1.15)
        spec.plot(freq, amp[:, i + 1], ls=(0, (3, 1.5)), color=color, lw=1.2)
        spec.set(xlim=(0, 0.5), ylim=(0, ceiling), xticks=np.linspace(0, 0.5, 6),
                 ylabel="Amplitude")
        if k is not None:
            radius = max(0.008, 0.5 * freq[1])
            spec.axvspan(freq[k] - radius, freq[k] + radius, color=ORANGE, alpha=0.15, lw=0)
            for col, c, marker in [(0, INK, "o"), (i + 1, color, "D")]:
                spec.plot(freq[k], amp[k, col], marker=marker, ms=4.6, lw=0,
                          mec="white", mew=0.65, mfc=c, zorder=5, clip_on=False)
            label(fig, 308, y + 77.4, "{:.4g}-step cycle".format(1 / freq[k]), 7.8)
            label(fig, 465, y + 77.4, "{:.3g}  →  {:.3g}".format(amp[k, 0], amp[k, i + 1]),
                  7.8, color, "bold", "right")
        if i == len(names) - 1:
            time.set_xlabel("Sample index")
            spec.set_xlabel("Frequency (cycles / sample)")
    save(fig, source, out, simulated)


if __name__ == "__main__":
    main()

import argparse
import csv
import hashlib
import io
from pathlib import Path
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
from matplotlib.patches import Patch
import numpy as np


ROOT = Path(__file__).resolve().parent
NAME = Path(__file__).stem
EXAMPLE = "4a7c75441a1b9682bcbf3af53cbcf9c55c5c2c9d65cd390d9372936073495b3f"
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


def unique(rows, name):
    values = {row.get(name,"").strip() for row in rows if row.get(name,"").strip()}
    if len(values) > 1:
        raise ValueError("Expected one shared value for " + name)
    return next(iter(values),"")


def scores(y, quantiles):
    lo, _, mid, _, hi = quantiles
    interval = hi-lo + 20*np.maximum(lo-y,0) + 20*np.maximum(y-hi,0)
    return np.abs(y-mid).mean(), interval.mean()


def main():
    args = options()
    levels = ["q05", "q25", "q50", "q75", "q95"]
    names = [prefix+"_"+q for prefix in ("base","text") for q in levels]
    rows, demo = load(args.csv, ["step", "actual", "prompt"] + names)
    step, actual = columns(rows, ["step", "actual"])
    if not (np.diff(step)>0).all():
        raise ValueError("Time steps must be strictly increasing.")
    states = np.array([sum(bool(row[k].strip()) for k in names) for row in rows])
    cut = np.sum(states == 0)
    if cut<2 or cut>len(rows)-2 or states[:cut].any() or not (states[cut:]==len(names)).all():
        raise ValueError("Use at least two historical rows with empty quantiles, followed by at least two complete forecast rows.")
    blocks = np.split(columns(rows[cut:], names), 2)
    if any(np.any(np.diff(block,axis=0)<0) for block in blocks):
        raise ValueError("Each sequence of quantiles must be nondecreasing.")
    prompt = " ".join(unique(rows,"prompt").split())
    if not prompt:
        raise ValueError("Supply a shared text condition in the prompt column.")
    cue = textwrap.wrap(prompt, width=73)
    event = unique(rows,"event_step")
    tag = unique(rows,"event_label") or "Event"
    if event and not step[cut]<=float(event)<=step[-1]:
        raise ValueError("event_step must lie in the forecast period.")
    h = 268 + (len(cue)-1)*11
    fig = plt.figure(figsize=(480/72, h/72))
    label(fig, 20, h-19, "Text for B", 8.8, TEAL, True)
    for i, line in enumerate(cue):
        label(fig, 83, h-19-i*11, line, 8.6, INK)
    legends = [Line2D([],[],color=INK,lw=1.5,label="History"),
               Line2D([],[],color=ORANGE,lw=1.4,label="Observed future"),
               Line2D([],[],color=BLUE,lw=1.5,label="Median"),
               Patch(facecolor="#99B1ED",label="50% interval"),
               Patch(facecolor="#DCE6FC",label="90% interval")]
    fig.legend(handles=legends, loc="center", bbox_to_anchor=(.5,227/h),
               ncol=5, handlelength=1.65, handletextpad=.55, columnspacing=1.85, fontsize=7.6)
    span = np.concatenate([actual,blocks[0].ravel(),blocks[1].ravel()])
    pad = .07*(np.ptp(span) or 1.)
    for j, quantiles in enumerate(blocks):
        x = 44+218*j
        heading(fig,x-1,201,"AB"[j],["History only","History + text"][j])
        ax = axes(fig,("base","conditioned")[j],x,74,199,112)
        history = slice(0,cut)
        future = step[cut:]
        ax.grid(axis="y", color=GRID, lw=.52)
        ax.axvline(step[cut-1], color=MUTED, ls=(0,(2.2,2.2)), lw=.7)
        ax.fill_between(future,quantiles[0],quantiles[4],color="#DCE6FC",lw=0)
        ax.fill_between(future,quantiles[1],quantiles[3],color="#99B1ED",lw=0)
        ax.plot(step[history],actual[history],color=INK,lw=1.55)
        ax.plot(future,quantiles[2],color=BLUE,lw=1.5)
        ax.plot(step[cut-1:],actual[cut-1:],color=ORANGE,lw=1.35)
        ax.set_xlim(step[0],step[-1])
        ax.set_ylim(span.min()-pad,span.max()+1.35*pad)
        ax.xaxis.set_major_locator(MaxNLocator(6))
        ax.yaxis.set_major_locator(MaxNLocator(4))
        ax.set_xlabel(args.step_label,labelpad=2)
        if j == 0:
            ax.set_ylabel(args.value_label)
        else:
            ax.tick_params(axis="y", labelleft=False)
            if event:
                when=float(event)
                ax.axvline(when,ymax=.83,ls=(0,(3,2)),lw=.8,color=TEAL,zorder=6)
                pos=(when-step[0])/(step[-1]-step[0])
                tx=min(.85,max(.15,pos))
                ax.text(tx,.91,tag,ha="center",va="center",transform=ax.transAxes,
                        fontsize=7.5,color=TEAL,fontweight="bold",zorder=8,
                        bbox=dict(facecolor="white",linewidth=0,alpha=.9,pad=1.8))
        mae, score = scores(actual[cut:],quantiles)
        label(fig,x,35,"Median MAE",7.4,MUTED)
        label(fig,x+51,35,f"{mae:.3g}",8.2,INK,True)
        label(fig,x+90,35,"90% interval score",7.4,MUTED)
        label(fig,x+199,35,f"{score:.3g}",8.2,INK,True,"right")
    save(fig,args.out,args.simulated or demo)


if __name__ == "__main__":
    main()

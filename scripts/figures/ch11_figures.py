"""Figures for Chapter 11, The Same Pipeline at Scale.

Writes three figures to assets/, as PNG and SVG:

- scale-architecture: each stage of Gem Garden's pipeline on a laptop
  beside the managed service that does the same job on Google Cloud
- scale-window: how much bronze a daily run reads when it rebuilds
  everything, against a run that reads a window of recent days
  (out/ch11/scale_lake_ref.json)
- scale-model-pipelines: a model pipeline that prepares data in Spark
  and scores on GPU machines, and the same pipeline with preparation and
  scoring moved into the warehouse

    python code/ch11/scale.py lake_ref
    python scripts/figures/ch11_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "assets"
RESULTS = ROOT / "out" / "ch11"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
FS = 9.0


def tint(hex_color, amount):
    rgb = np.array([int(hex_color[i:i + 2], 16) for i in (1, 3, 5)])
    mixed = 255 - (255 - rgb) * amount
    return "#" + "".join(f"{int(round(v)):02x}" for v in mixed)


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.0,
        "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False,
        "svg.fonttype": "none"})


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, text, color, fill=0.14, fs=FS, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=tint(color, fill), ec=color, lw=1.2, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK,
            zorder=3, fontweight="bold" if bold else "normal", linespacing=1.2)


def arrow(ax, a, b, color=INK2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, lw=1.0,
                                 color=color, shrinkA=0, shrinkB=0, zorder=1))


# 1. The same stages, laptop and cloud.
STAGES = [
    ("1. Collect",
     "Gem Garden's collector\nchecks each batch\n(Chapter 7)",
     "A collector service\nchecks each batch\nand publishes it"),
    ("2. Queue",
     "None: the collector\nwrites files directly",
     "Pub/Sub holds events\nuntil the pipeline\nreads them"),
    ("3. Land\nbronze",
     "A folder of Parquet\nfiles, one folder\nper event",
     "Dataflow, or a\nBigQuery subscription,\nwrites bronze"),
    ("4. Build silver\nand gold",
     "SQL in DuckDB, as\nscripts (Chapters 8\nand 9) or dbt models",
     "The same SQL as\ndbt models, or\nSpark jobs"),
    ("5. Query",
     "DuckDB reads\nthe files in place",
     "BigQuery, billed by\nthe bytes each\nquery reads"),
    ("6. Run and\nrecord",
     "One command runs\nit all",
     "An orchestrator runs\nit; a catalog keeps\nlineage and access"),
    ("7. Train and\nscore",
     "scikit-learn on\na laptop",
     "Vertex AI Pipelines\ntrains; BigQuery ML\ncan score in SQL"),
]


def architecture():
    fig = plt.figure(figsize=(6.6, 8.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 6.6)
    ax.set_ylim(0, 8.4)
    ax.axis("off")
    lab_w, col_w, gap = 1.2, 2.55, 0.25
    x_local = lab_w
    x_cloud = x_local + col_w + gap
    top = 7.85
    ax.text(x_local + col_w / 2, top + 0.28, "Gem Garden on a laptop", ha="center",
            fontsize=10, fontweight="bold", color=BLUE)
    ax.text(x_cloud + col_w / 2, top + 0.28, "At a studio's scale on GCP",
            ha="center", fontsize=10, fontweight="bold", color=ORANGE)
    h, step = 0.82, 1.08
    for i, (stage, local, cloud) in enumerate(STAGES):
        y = top - h - i * step
        ax.text(0.08, y + h / 2, stage, ha="left", va="center", fontsize=FS,
                fontweight="bold", color=INK, linespacing=1.15)
        box(ax, x_local, y, col_w, h, local, BLUE)
        box(ax, x_cloud, y, col_w, h, cloud, ORANGE)
        if i:
            for x in (x_local, x_cloud):
                arrow(ax, (x + col_w / 2, y + step), (x + col_w / 2, y + h))
    ax.text(3.3, 0.18, "Same layers, same SQL, same checks. What changes is where each piece runs.",
            ha="center", fontsize=FS, color=INK2, style="italic")
    save(fig, "scale-architecture")


# 2. Rebuilding everything, or a window.
def window():
    s = json.loads((RESULTS / "scale_lake_ref.json").read_text())
    runs = s["runs"]
    x = np.arange(1, len(runs) + 1)
    full = np.array([r["full_bytes"] for r in runs]) / 1e9
    win = np.array([r["window_bytes"] for r in runs]) / 1e9
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    ax.plot(x, full, color=ORANGE, lw=2.0)
    ax.plot(x, win, color=BLUE, lw=2.0)
    ax.text(x[-1] - 0.5, full[-1], "Rebuild everything", ha="right", va="bottom",
            fontsize=FS, color=ORANGE)
    ax.text(x[-1] - 0.5, win[-1] + 0.12, f"Read the last {s['window_days'] + 1} days of arrivals",
            ha="right", va="bottom", fontsize=FS, color=BLUE)
    ax.set_xlabel("Day of the simulation (the daily run on that day)", fontsize=FS)
    ax.set_ylabel("Bronze read by the run (GB)", fontsize=FS)
    ax.set_xlim(1, len(runs))
    ax.set_ylim(0, full.max() * 1.08)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.tick_params(labelsize=FS)
    ax.text(0.02, 0.97, f"Over {len(runs)} days: {s['run_bytes_full'] / 1e9:.0f} GB read against "
            f"{s['run_bytes_window'] / 1e9:.1f} GB, {s['full_to_window']:.1f} times as much",
            transform=ax.transAxes, va="top", fontsize=FS, color=INK)
    ax.text(0.02, 0.89, "Simulated data: 100,000 installs", transform=ax.transAxes, va="top",
            fontsize=FS, color=INK2)
    fig.tight_layout()
    save(fig, "scale-window")


# 3. Moving work into the warehouse.
def model_pipelines():
    fig = plt.figure(figsize=(6.6, 4.9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 6.6)
    ax.set_ylim(0, 4.9)
    ax.axis("off")
    rows = [
        ("1. Prepare in Spark, score on GPU machines", 4.62,
         [("Spark reads the\nraw tables and\nprepares the\ntraining set", ORANGE),
          ("Train on\nGPU machines", ORANGE),
          ("Model registry:\nchampion and\nchallenger", BLUE),
          ("Score every\nrow on GPU\nmachines", ORANGE)]),
        ("2. Prepare and score in the warehouse", 2.47,
         [("BigQuery SQL\nprepares the\ntraining set", AQUA),
          ("Train on\nGPU machines", ORANGE),
          ("Model registry;\nexport the\nmodel as ONNX", BLUE),
          ("BigQuery ML\nscores every\nrow in SQL", AQUA)]),
    ]
    w, h, gap, x0 = 1.44, 1.12, 0.24, 0.04
    for title, ytop, steps in rows:
        ax.text(x0, ytop, title, fontsize=10, fontweight="bold", color=INK, va="center")
        y = ytop - 0.28 - h
        for i, (text, color) in enumerate(steps):
            x = x0 + i * (w + gap)
            box(ax, x, y, w, h, text, color)
            if i:
                arrow(ax, (x - gap, y + h / 2), (x, y + h / 2))
        ax.text(3.3, y - 0.22, "Vertex AI Pipelines runs the steps in order, on a schedule",
                ha="center", va="center", fontsize=FS, color=INK2, style="italic")
    ax.text(3.3, 0.14, "Orange steps run on machines the pipeline starts; aqua steps run "
            "inside the warehouse.", ha="center", va="center", fontsize=FS, color=INK2)
    save(fig, "scale-model-pipelines")


if __name__ == "__main__":
    style()
    architecture()
    window()
    model_pipelines()

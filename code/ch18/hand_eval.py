"""Chapter 18: a hand-weighted evaluation of the starting board, the way a
Tetris agent's first evaluation function is written, against the moves each
level needs.

    python code/ch18/evaluation.py          # plays the levels first
    python code/ch18/hand_eval.py           # reads out/ch18/evaluation_levels.csv
    python code/ch18/hand_eval.py --levels evaluation_try_levels.csv --out hand_eval_try.json

evaluation.py learns its weights from simulated play. Here the weights are
fixed in advance, a designer's guess, with nothing fit to moves:

- each hit the goals need counts 1;
- a hit only a power-up can deliver counts 2 more, since a power-up takes
  several matches to make;
- each color beyond four counts 15, since more colors mean fewer matches;
- each valid swap on the starting board counts -1, since more choices make
  a board easier.

Because nothing here was fit to moves, any curve in the plot of this score
against moves needed comes from the game, not from the fit. Results go to
out/ch18/hand_eval.json (or --out), and the score is added to the levels
table for the figure.
"""
import argparse
import json
import pathlib

import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out" / "ch18"
WEIGHTS = {"hit": 1.0, "powerup_only_extra": 2.0, "color_beyond_four": 15.0, "valid_swap": -1.0}
BANDS = [-20, 0, 20, 40, 60, 80, 100, 140, 200]


def hand_score(d):
    hits = np.expm1(d.log_work)              # evaluation.py stores log(1 + x)
    pu = np.expm1(d.powerup_only)
    swaps = np.expm1(d.log_swaps)
    return (WEIGHTS["hit"] * hits + WEIGHTS["powerup_only_extra"] * pu
            + WEIGHTS["color_beyond_four"] * (d.colors - 4) + WEIGHTS["valid_swap"] * swaps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", default="evaluation_levels.csv")
    ap.add_argument("--out", default="hand_eval.json")
    a = ap.parse_args()
    d = pd.read_csv(OUT / a.levels)
    d["hand_score"] = hand_score(d)
    d.to_csv(OUT / a.levels, index=False)
    isl = d.kind == "island"
    o = d[~isl]
    band = pd.cut(o.hand_score, BANDS)
    by_band = o.groupby(band, observed=True).mean_moves.agg(["mean", "count"])
    by_band = by_band[by_band["count"] >= 5]
    # Islands against ordinary levels with about the same score.
    mids = np.array([b.mid for b in by_band.index])
    means = by_band["mean"].values
    island_vs = float(np.mean(d[isl].mean_moves.values / np.interp(d[isl].hand_score.values, mids, means)))
    lo, hi = by_band.iloc[0], by_band.iloc[-1]
    out = {
        "weights": WEIGHTS,
        "levels": int(len(d)),
        "spearman_moves": float(stats.spearmanr(d.hand_score, d.mean_moves).statistic),
        "spearman_moves_no_islands": float(stats.spearmanr(o.hand_score, o.mean_moves).statistic),
        "pearson_moves_no_islands": float(np.corrcoef(o.hand_score, o.mean_moves)[0, 1]),
        "pearson_log_moves_no_islands": float(np.corrcoef(o.hand_score, np.log(o.mean_moves))[0, 1]),
        "score_range": [float(d.hand_score.min()), float(d.hand_score.max())],
        "bands": [{"band": str(b), "mean_moves": float(r["mean"]), "n": int(r["count"])}
                  for b, r in by_band.iterrows()],
        "first_band_moves": float(lo["mean"]), "last_band_moves": float(hi["mean"]),
        "island_vs_same_score": island_vs,
    }
    (OUT / a.out).write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

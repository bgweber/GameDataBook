"""Chapter 4: the played attempts against the win-rate table, on two skill grids.

The bot measures each level's win rate at a grid of skills, and the
simulator draws straight lines between grid points for the skills in
between. Win rate rises steeply and then flattens with skill, so a straight
line between two grid points sits below the curve. This script compares the
attempts the bot actually played (lake/replays) with the table's prediction,
using the full grid and a coarser one (every 0.2), by skill. Its z counts
both sources of noise: the played attempts and the table's own 100 games
per level and skill.

    python code/ch04/grid_check.py lake
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
LAKE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "lake")
OUT = ROOT / "out" / "ch04"
COARSE = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
BINS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.6, 1.0]


def predict(rates: pd.DataFrame, skills: list[float], replays: pd.DataFrame):
    """The table's win rate for each played attempt (straight lines between
    grid points), and the variance of their mean that comes from the table's
    own sampling noise (each grid point is 100 games)."""
    r = rates[rates.skill.round(3).isin([round(s, 3) for s in skills])]
    grid = {lvl: (g.skill.values, (g.wins / g.games).values, g.games.values)
            for lvl, g in r.sort_values("skill").groupby("level")}
    pred, weight = [], {}
    for lvl, s in zip(replays.plays_like, replays.bot_skill):
        x, y, _ = grid[lvl]
        j = int(np.clip(np.searchsorted(x, s) - 1, 0, len(x) - 2))
        t = (s - x[j]) / (x[j + 1] - x[j])
        pred.append(y[j] * (1 - t) + y[j + 1] * t)
        weight[(lvl, j)] = weight.get((lvl, j), 0.0) + 1 - t
        weight[(lvl, j + 1)] = weight.get((lvl, j + 1), 0.0) + t
    n = len(replays)
    var_table = sum((w / n) ** 2 * grid[l][1][j] * (1 - grid[l][1][j]) / grid[l][2][j] for (l, j), w in weight.items())
    return np.array(pred), var_table


def main() -> None:
    rates = pd.read_csv(ROOT / "sim" / "data" / "skill_rates.csv")
    full = sorted(rates.skill.unique())
    rp = pd.read_parquet(LAKE / "replays" / "replays.parquet")
    out = {"played": len(rp), "full_grid": [float(s) for s in full], "coarse_grid": COARSE, "grids": {}}
    for name, skills in [("coarse", COARSE), ("full", full)]:
        pred, var_table = predict(rates, skills, rp)
        won = rp.won.values.astype(float)
        var_played = (pred * (1 - pred)).sum() / len(rp) ** 2
        se = np.sqrt(var_played + var_table)
        by = (pd.DataFrame({"won": won, "pred": pred, "bin": pd.cut(rp.bot_skill, BINS, include_lowest=True)})
              .groupby("bin", observed=True).agg(n=("won", "size"), played=("won", "mean"), table=("pred", "mean")))
        out["grids"][name] = {
            "played_win_rate": round(float(won.mean()), 4), "table_win_rate": round(float(pred.mean()), 4),
            "gap_points": round(100 * float(won.mean() - pred.mean()), 2),
            "z": round(float((won.mean() - pred.mean()) / se), 2),
            "z_played_noise_only": round(float((won.mean() - pred.mean()) / np.sqrt(var_played)), 2),
            "table_se_points": round(100 * float(np.sqrt(var_table)), 2),
            "by_skill": [{"skill": str(k), "n": int(v.n), "played": round(float(v.played), 4),
                          "table": round(float(v.table), 4)} for k, v in by.iterrows()],
        }
    curve = (rates.assign(win=rates.wins / rates.games).groupby("skill").win.mean().round(4))
    out["mean_win_by_skill"] = {str(k): float(v) for k, v in curve.items()}
    # How much levels differ: win rates at skill 0.2, and the skill at which
    # each level is won two times in three (straight lines between grid points).
    win = rates.assign(win=rates.wins / rates.games).pivot(index="skill", columns="level", values="win").sort_index()
    at02 = win.loc[0.2]
    need = {int(lvl): float(np.interp(2 / 3, np.maximum.accumulate(w.values), w.index.values))
            for lvl, w in win.items()}
    out["levels"] = {
        "win_at_0.2": {"easiest": int(at02.idxmax()), "easiest_win": round(float(at02.max()), 4),
                       "hardest": int(at02.idxmin()), "hardest_win": round(float(at02.min()), 4)},
        "skill_for_two_in_three": {"min_level": min(need, key=need.get), "min": round(min(need.values()), 3),
                                   "max_level": max(need, key=need.get), "max": round(max(need.values()), 3),
                                   "median": round(float(np.median(list(need.values()))), 3)},
    }
    out["table_games"] = int(rates.games.sum())
    out["table_levels"] = int(rates.level.nunique())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "grid_check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

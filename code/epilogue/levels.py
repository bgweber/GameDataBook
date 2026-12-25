"""The epilogue: 15 new levels, 905 to 919, written by a language model and
tuned with the methods of this book by automated playtesting.

    python code/epilogue/levels.py                 # every tier with drafts
    python code/epilogue/levels.py --tier hard     # one tier

The briefs are in code/epilogue/llm/briefs.json, one design idea a level.
Claude, the model that helped draft this book, wrote each level from its
brief, and revised it after each failed check; every version is kept in
code/epilogue/llm/drafts/ (level_<id>_v<n>.json), with the reason for each
revision in code/epilogue/llm/revisions.json. The latest version of each
level goes through these steps, in order:

1. It loads in the engine (Chapter 2).
2. Chapter 23's basic rules: mirrored, at least half its cells playable,
   at most three goals, a goal for every piece on the board, and a quarter
   of its cells different from every shipped level, playtest island, and
   other new level with the same number of rows.
3. Uniqueness within its tier: no two levels in a tier share the same set
   of mechanics and goals.
4. Chapter 21's greedy bot finishes it in 15 of 16 games with no move
   limit.
5. Tuning (Chapters 20 and 21): the playtesting bot plays it GAMES times
   with no limit. It's one of Chapter 21's bots, the planner (setup moves
   on), at the skill whose win rate on the author's 27 playtest games from
   Chapter 22 matches his: he won 24 of 27, and at skill SKILL the planner
   wins 88.5% of the same levels and seeds. Nothing else about his play is
   modeled. The bot and the move
   limit is set where its win rate is closest to the tier's target. The
   bot doesn't look at the moves left, so one set of games gives the win
   rate at every limit. The level passes if that is within TOL of the
   target, and if the bot finishes at least FINISH of its games with no
   limit, so the limit, not luck, decides who wins. Two more bots from
   Chapter 21's ladder, the greedy bot (skill 1) and a typical player
   (skill 0.2), are measured at the tuned limit as a second opinion.

Passing levels are written to engine/levels/epilogue/level_<id>.json with
the tuned limit, and the web game lists them after the playtest islands.
Results go to out/epilogue/levels.json.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import time

import numpy as np

import match3

ROOT = pathlib.Path(__file__).resolve().parents[2]
LLM = ROOT / "code" / "epilogue" / "llm"
SHIP = ROOT / "engine" / "levels" / "epilogue"
OUT = ROOT / "out" / "epilogue"
TIERS = {"medium": (range(905, 915), 0.40), "hard": (range(915, 920), 0.20)}   # Ben, Dec 24
GAMES = 200          # playtesting-bot games per level, with no limit
SKILL, SETUP = 0.7, 1.0   # the planner at the author's playtest win rate (88.5% to his 88.9%)
TOL = 0.03           # within 3 points of the target, Chapter 20's quality check
FINISH = 0.9         # share of no-limit games the playtesting bot must finish
LIMITS = range(15, 41)    # the shipped levels run 19 to 30; keep new limits near them
BOT_GAMES = 16       # greedy-bot games with no limit (Chapter 23's check)
NOVEL = 0.25
MECHANICS = {"J": "moss", "K": "moss", "1": "log", "2": "log", "3": "log", "4": "stone", "5": "stone",
             "6": "stone", "7": "seed_pod", "8": "seed_pod", "9": "seed_pod", "F": "flower", "P": "planter",
             "W": "weed", "V": "vines", "A": "acorn", "H": "bird", "S": "storm"}


def latest(level_id: int) -> tuple[int, dict] | None:
    vs = sorted((int(m.group(1)), f) for f in LLM.glob(f"drafts/level_{level_id}_v*.json")
                if (m := re.search(r"_v(\d+)\.json$", f.name)))
    if not vs:
        return None
    v, f = vs[-1]
    return v, json.loads(f.read_text())


def others() -> dict[int, dict]:
    """Every level a new one must differ from: shipped 1 to 50 and the islands."""
    out = {}
    for f in list((ROOT / "engine" / "levels").glob("level_0*.json")) + \
            list((ROOT / "engine" / "levels" / "playtest").glob("level_*.json")):
        L = json.loads(f.read_text())
        out[L["id"]] = L
    return out


def mirrored(L):
    return all(r == r[::-1] for r in (row.replace("A", ".").replace("H", ".") for row in L["layout"]))


def differs(a, b):
    cells = a["rows"] * a["cols"]
    return 1 - sum(x == y for ra, rb in zip(a["layout"], b["layout"]) for x, y in zip(ra, rb)) / cells


def goals_cover(L):
    """Every piece on the board has a goal (Chapter 23's llm_levels check)."""
    lay = "".join(L["layout"])
    kinds = {g["type"]: g for g in L["goals"]}
    if any(ch in "JK" for ch in lay) and "clear_jelly" not in kinds:
        return "moss without a moss goal"
    if any(ch in "123456789FPWV" for ch in lay) and "break_blockers" not in kinds:
        return "obstacles without an obstacle goal"
    acorns = lay.count("A") + int(L.get("acorn_drops", 0))
    if acorns and kinds.get("collect_acorns", {}).get("count") != acorns:
        return f"acorn goal counts {kinds.get('collect_acorns', {}).get('count')}, board has {acorns}"
    birds = lay.count("H")
    if birds and kinds.get("catch_hummingbirds", {}).get("count") != birds:
        return f"hummingbird goal counts {kinds.get('catch_hummingbirds', {}).get('count')}, board has {birds}"
    return None


def rules(L, against):
    lay = L["layout"]
    cells = L["rows"] * L["cols"]
    if L["cols"] != 9 or len(lay) != L["rows"] or any(len(r) != 9 for r in lay):
        return "layout isn't rows x 9"
    if not mirrored(L):
        return "not mirrored"
    if sum(ch in ".JKVAH" for r in lay for ch in r) < 0.5 * cells:
        return "under half playable"
    if len(L["goals"]) > 3:
        return "more than three goals"
    g = goals_cover(L)
    if g:
        return g
    for i, S in against.items():
        if i != L["id"] and S["rows"] == L["rows"] and differs(L, S) < NOVEL:
            return f"too close to level {i} ({differs(L, S):.0%} of cells differ)"
    return None


def signature(L):
    lay = "".join(L["layout"])
    mech = sorted({MECHANICS[c] for c in lay if c in MECHANICS} | ({"acorn"} if L.get("acorn_drops") else set()))
    goals = sorted(g["type"] + (f":{g['color']}" if "color" in g else "") for g in L["goals"])
    return "+".join(mech) or "none", "+".join(goals)


def greedy(L):
    free = json.dumps(dict(L, moves=400))
    return sum(json.loads(match3.bot_play_json(free, 50_000 + k, 1.0, 60_000 + k, 0.0, 0.0))["status"] == "won"
               for k in range(BOT_GAMES))


def playtest(L):
    """The playtesting bot's games with no limit: moves used in each game it
    won (10**6 for a game it didn't finish)."""
    free = json.dumps(dict(L, moves=400))
    used = []
    for k in range(GAMES):
        r = json.loads(match3.bot_play_json(free, 70_000 + k, SKILL, 80_000 + k, 0.0, SETUP))
        used.append(r["moves_used"] if r["status"] == "won" else 10**6)
    return np.array(used)


def at_limit(L, skill, setup, limit, games=64):
    s = json.dumps(dict(L, moves=limit))
    return float(np.mean([json.loads(match3.bot_play_json(s, 90_000 + k, skill, 91_000 + k, 0.0, setup))["status"]
                          == "won" for k in range(games)]))


def calibration(games=20):
    """The author's win rate on his 27 playtest games (Chapter 22's replays)
    and the playtesting bot's on the same levels and game seeds."""
    reps = [json.loads(f.read_text()) for f in sorted((ROOT / "playtest" / "ch22").glob("*.json"))]
    def level(i):
        d = ROOT / "engine" / "levels" / ("playtest" if i > 900 else "")
        return json.loads((d / (f"level_{i}.json" if i > 900 else f"level_{i:03d}.json")).read_text())
    won, bot = [], []
    for r in reps:
        L = level(r["level"])
        g = match3.Game(L, r["seed"])
        for m in r["moves"]:
            g.step(m)
        won.append(g.status == "won")
        s = json.dumps(L)
        bot += [json.loads(match3.bot_play_json(s, r["seed"], SKILL, b, 0.0, SETUP))["status"] == "won"
                for b in range(games)]
    return {"games": len(reps), "author_won": int(sum(won)), "author_win": float(np.mean(won)),
            "bot_win": float(np.mean(bot))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=list(TIERS), action="append")
    ap.add_argument("--ids", type=int, nargs="*", help="only these levels (others keep their last results)")
    ap.add_argument("--out", default="levels.json")
    ap.add_argument("--no-ship", action="store_true", help="don't write the passing levels to engine/levels/epilogue/")
    a = ap.parse_args()
    t0 = time.time()
    tiers = a.tier or list(TIERS)
    briefs = {b["id"]: b for b in json.loads((LLM / "briefs.json").read_text())}
    revisions = json.loads((LLM / "revisions.json").read_text()) if (LLM / "revisions.json").exists() else []
    against = others()
    drafts = {}
    for t in TIERS:
        for i in TIERS[t][0]:
            d = latest(i)
            if d:
                drafts[i] = d
    OUT.mkdir(parents=True, exist_ok=True)
    prev = json.loads((OUT / a.out).read_text()) if (OUT / a.out).exists() else {"levels": {}}
    rows = dict(prev["levels"])
    if True:
        for t in tiers:
            ids, target = TIERS[t]
            seen = {}
            for i in ids:
                if i not in drafts or (a.ids and i not in a.ids):
                    if i in drafts and str(i) in rows and rows[str(i)].get("signature"):
                        seen.setdefault(tuple(rows[str(i)]["signature"]), i)
                    continue
                v, L = drafts[i]
                row = {"id": i, "tier": t, "name": briefs[i]["name"], "brief": briefs[i]["brief"], "version": v,
                       "revisions": sum(1 for r in revisions if r["id"] == i), "target": target}
                try:
                    match3.Game(L, 1)
                except Exception as e:  # noqa: BLE001
                    rows[str(i)] = dict(row, stage="load", reason=str(e)[:160])
                    continue
                newer = {j: drafts[j][1] for j in drafts if j != i}
                broke = rules(L, {**against, **newer})
                sig = signature(L)
                row.update(rows=L["rows"], colors=L["colors"], mechanics=sig[0], goals=sig[1])
                if not broke and sig in seen:
                    broke = f"same mechanics and goals as level {seen[sig]}"
                seen.setdefault(sig, i)
                row["signature"] = list(sig)
                if broke:
                    rows[str(i)] = dict(row, stage="rules", reason=broke)
                    continue
                g = greedy(L)
                row["greedy_finished"] = g
                if g < BOT_GAMES - 1:
                    rows[str(i)] = dict(row, stage="greedy", reason=f"greedy bot finished {g} of {BOT_GAMES}")
                    continue
                used = playtest(L)
                finished = float((used < 10**6).mean())
                curve = {m: float((used <= m).mean()) for m in LIMITS}
                best = min(LIMITS, key=lambda m: (abs(curve[m] - target), m))
                row.update(bot_finished=finished, limit=best, bot_win=curve[best],
                           bot_median_moves=float(np.median(used[used < 10**6])) if finished else None,
                           curve={m: round(curve[m], 4) for m in LIMITS if abs(m - best) <= 6})
                if finished < FINISH:
                    rows[str(i)] = dict(row, stage="tuning", reason=f"playtesting bot finished only {finished:.0%}")
                    continue
                if abs(curve[best] - target) > TOL:
                    rows[str(i)] = dict(row, stage="tuning",
                                        reason=f"closest limit {best} gives {curve[best]:.0%}, target {target:.0%}")
                    continue
                T = dict(L, moves=best)
                row.update(greedy_win=at_limit(T, 1.0, 0.0, best), typical_win=at_limit(T, 0.2, 0.0, best),
                           stage="passed", reason="passed")
                rows[str(i)] = row
                if not a.no_ship:
                    SHIP.mkdir(parents=True, exist_ok=True)
                    (SHIP / f"level_{i}.json").write_text(json.dumps(T, indent=1) + "\n")
            for i in ids:
                r = rows.get(str(i))
                if r:
                    print(f"{i} {r['name']:<22} v{r['version']} {r['stage']:<8} {r['reason']}"
                          + (f"  limit {r['limit']}, bot {r['bot_win']:.0%}, greedy {r['greedy_win']:.0%},"
                             f" typical {r['typical_win']:.0%}" if r.get("stage") == "passed" else
                             (f"  (best limit {r['limit']}: {r['bot_win']:.0%})" if "limit" in r else "")))
    res = {"playtester": {"bot": "planner", "skill": SKILL, "setup": SETUP}, "calibration": calibration(),
           "revisions": len(revisions), "games": GAMES, "tol": TOL, "finish": FINISH,
           "targets": {t: TIERS[t][1] for t in TIERS}, "levels": rows,
           "passed": sum(1 for r in rows.values() if r["stage"] == "passed"),
           "seconds": round(time.time() - t0, 1)}
    (OUT / a.out).write_text(json.dumps(res, indent=1))
    print(f"{res['passed']} passed; {res['seconds']:.0f} s")


if __name__ == "__main__":
    main()

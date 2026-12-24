"""Chapter 22: how human do the bots play? Compares each bot with a person's
replays, move by move, and counts setup moves the same way for everyone.

    python code/ch22/humanlike.py                       # replays in playtest/ch22/
    python code/ch22/humanlike.py --replays DIR
    python code/ch22/humanlike.py --standin             # no replays yet

Replays are the web game's "download replay" files (level, seed, moves). The
playtest is 27 games: playtest island 1 (Chapter 21's sample island, level
901) 8 times, islands 2 to 4 (902 to 904) 3 times each, and levels 1 to 10
once each (PROTOCOL below). Until the playtest replays exist, --standin
writes stand-in replays from a stand-in player (a softmax over move
features, STANDIN below) on the same protocol, so the code and figures can
be built. Stand-in results are not a person's and are labeled that way.

For every position in a replay it asks the engine for every legal move and
what each bot would make of it (match3.Game.move_options), then measures:

- move matching: how often each bot would have played the person's move
  (top 1, and for bots that rank moves, top 3). Bots that break ties at
  random get credit 1/k for a tie of k moves that includes the person's.
- setup moves: a move that makes no power-up and fires none, after which
  the next move makes a power-up reaching more goal cells than any power-up
  the position before allowed. The same detector runs on the bots' games
  (same levels and game seeds, BOT_SEEDS bot seeds each).
- an imitation model: a conditional logit (softmax over the legal moves)
  on the move features, fit with leave-one-game-out cross-validation.
- disagreements: at every position where the person's move wasn't among
  the greedy bot's best, what each move did (a plain match, made a
  power-up, fired one, combined two, or set one up), and an example for
  the chapter's board figure.

Writes out/ch22/humanlike.json (or the --out name).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
import pathlib
import time

import numpy as np

import match3

ROOT = pathlib.Path(__file__).resolve().parents[2]
LEVEL_DIRS = [ROOT / "engine" / "levels", ROOT / "engine" / "levels" / "playtest"]
PROTOCOL = [(901, 8), (902, 3), (903, 3), (904, 3)] + [(n, 1) for n in range(1, 11)]
ISLANDS = {901, 902, 903, 904}
BOT_SEEDS = 5          # bot games per replay game, for the bots' setup counts
ROLLOUTS, DEPTH = 3, 3  # the search bot, as in Chapter 21
FEATURES = ["regret", "goal_hits", "makes_power_up", "reach", "setup_reach",
            "uses_power_up", "combo", "tap"]
# The stand-in player: a softmax over these feature weights at temperature
# STANDIN_T. It sets up power-ups sometimes, takes most good matches, and
# makes mistakes. Assumptions, made up to exercise the code, not a person.
STANDIN = {"regret": 0.6, "goal_hits": 0.15, "makes_power_up": 1.0, "reach": 0.5,
           "setup_reach": 0.35, "uses_power_up": 0.4, "combo": 1.0, "tap": -0.5}
STANDIN_T = 1.0
STANDIN_SEED = 22


def load_level(level_id: int) -> dict:
    for d in LEVEL_DIRS:
        f = d / f"level_{level_id:03d}.json"
        if f.exists():
            return json.loads(f.read_text())
    raise FileNotFoundError(f"level {level_id}")


def replay_level(rep: dict) -> dict:
    """The level as the replay's game started it. The web game starts a level
    with the hammers the player owns; replays saved since Chapter 22's
    playtest record that count (`hammers_start`), and older ones play with
    the level file's."""
    L = load_level(rep["level"])
    if "hammers_start" in rep:
        L = dict(L, hammers=rep["hammers_start"])
    return L


def seed_for(*parts) -> int:
    h = hashlib.sha256("/".join(map(str, parts)).encode()).hexdigest()
    return int(h[:12], 16)


def features(opts: list[dict]) -> np.ndarray:
    best = max(o["score"] for o in opts)
    rows = []
    for o in opts:
        rows.append([o["score"] - best, o["goal_hits"], float(o["makes_power_up"]), o["reach"],
                     o["setup_reach"], float(o["uses_power_up"]), float(o["combo"]),
                     float(o["move"]["type"] == "tap")])
    return np.array(rows, dtype=float)


def same(a: dict | None, b: dict) -> bool:
    if a is None:
        return False
    if a["type"] != b["type"]:
        return False
    if a["type"] == "swap":
        return {tuple(a["a"]), tuple(a["b"])} == {tuple(b["a"]), tuple(b["b"])}
    return tuple(a["cell"]) == tuple(b["cell"])


def index_of(opts: list[dict], m: dict) -> int | None:
    for i, o in enumerate(opts):
        if same(o["move"], m):
            return i
    return None


# ----------------------------------------------------------- stand-in replays

def standin_replays() -> list[dict]:
    rng = np.random.default_rng(STANDIN_SEED)
    w = np.array([STANDIN[f] for f in FEATURES])
    out = []
    for level_id, plays in PROTOCOL:
        L = load_level(level_id)
        for k in range(plays):
            seed = int(rng.integers(1, 2**31))
            g = match3.Game(L, seed)
            moves = []
            while not g.over:
                opts = g.move_options(seed_for("standin", level_id, seed, len(moves)))["options"]
                if not opts:
                    break
                u = features(opts) @ w / STANDIN_T
                p = np.exp(u - u.max())
                p /= p.sum()
                m = opts[int(rng.choice(len(opts), p=p))]["move"]
                g.step(m)
                moves.append(m)
            out.append({"level": level_id, "seed": seed, "moves": moves, "order": len(out),
                        "final": {"status": g.status, "moves_left": g.moves_left}})
    return out


def read_replays(folder: pathlib.Path) -> list[dict]:
    files = sorted(folder.glob("*.json"))
    reps = []
    for f in files:
        r = json.loads(f.read_text())
        r["file"] = f.name
        reps.append(r)
    # Play order: when each was saved, else the file name.
    reps.sort(key=lambda r: (r.get("saved_at", ""), r["file"]))
    for i, r in enumerate(reps):
        r["order"] = i
    return reps


# --------------------------------------------------------------- the analysis

def positions(rep: dict, rollouts: int) -> list[dict]:
    """Every position of a replay: the options, the bots' choices, and the
    person's move."""
    L = replay_level(rep)
    g = match3.Game(L, rep["seed"])
    out = []
    for t, m in enumerate(rep["moves"]):
        if m["type"] == "hammer":
            out.append({"hammer": True})
            g.step(m)
            continue
        o = g.move_options(seed_for("pos", rep["level"], rep["seed"], t), rollouts, DEPTH)
        out.append({"opts": o["options"], "choices": o["choices"], "move": m,
                    "at": index_of(o["options"], m), "specials": specials(g)})
        g.step(m)
    return out


POWER_UPS = {"line_row": "hose", "line_col": "hose", "bomb": "sprinkler", "rainbow": "rainbow",
             "propeller": "butterfly"}


def specials(g) -> dict:
    """The power-ups on the board before a move, by cell."""
    out = {}
    for r, row in enumerate(g.view()["board"]):
        for c, cell in enumerate(row):
            sp = (cell.get("tile") or {}).get("special", "none")
            if sp in POWER_UPS:
                out[(r, c)] = POWER_UPS[sp]
    return out


def fired(p: dict, o: dict) -> list[str]:
    """Which power-ups a move fires or combines, from the cells it touches."""
    if not (o["uses_power_up"] or o["combo"]):
        return []
    cells = [tuple(o["move"][k]) for k in ("a", "b", "cell") if o["move"].get(k) is not None]
    return sorted(p["specials"][c] for c in cells if c in p["specials"])


def board_summary(reps: list[dict], games: list[list[dict]]) -> dict:
    """How many legal moves each position offered, by group of levels, and
    what the person did with a Rainbow on the board."""
    groups = {"sample_island": lambda l: l == 901, "other_islands": lambda l: l in ISLANDS - {901},
              "first_ten": lambda l: l <= 10}
    out = {}
    for name, pred in groups.items():
        ps = [p for rep, pos in zip(reps, games) if pred(rep["level"]) for p in pos if not p.get("hammer")]
        n = [len(p["opts"]) for p in ps]
        # Moves that do something for the goals in their first cascade.
        h = [sum(o["goal_hits"] > 0 for o in p["opts"]) for p in ps]
        out[name] = {"positions": len(n), "mean_moves": float(np.mean(n)), "median_moves": float(np.median(n)),
                     "few_moves": float(np.mean([k <= 5 for k in n])),
                     "median_goal_moves": float(np.median(h)), "no_goal_move": float(np.mean([k == 0 for k in h])),
                     "goal_share": float(np.sum(h) / np.sum(n))}
    rb = [p for pos in games for p in pos
          if not p.get("hammer") and p["at"] is not None and "rainbow" in p["specials"].values()]
    mine = [fired(p, p["opts"][p["at"]]) for p in rb]
    greedy = []
    for p in rb:
        s = np.array([o["score"] for o in p["opts"]])
        ties = np.flatnonzero(np.abs(s - s.max()) <= 1e-9)
        greedy.append(fired(p, p["opts"][max(ties, key=lambda i: (p["opts"][i]["goal_hits"], -i))]))
    out["rainbow"] = {"positions": len(rb),
                      "fired_alone": sum(1 for f in mine if f == ["rainbow"]),
                      "combined": sum(1 for f in mine if "rainbow" in f and len(f) > 1),
                      "left": sum(1 for f in mine if "rainbow" not in f),
                      "greedy_alone": sum(1 for f in greedy if f == ["rainbow"]),
                      "greedy_combined": sum(1 for f in greedy if "rainbow" in f and len(f) > 1)}
    return out


def setup_flags(pos: list[dict]) -> list[bool]:
    """Which moves were setup moves, by the detector in the docstring."""
    flags = [False] * len(pos)
    for t in range(len(pos) - 1):
        a, b = pos[t], pos[t + 1]
        if a.get("hammer") or b.get("hammer") or a["at"] is None or b["at"] is None:
            continue
        mine = a["opts"][a["at"]]
        if mine["makes_power_up"] or mine["uses_power_up"]:
            continue
        nxt = b["opts"][b["at"]]
        if not nxt["makes_power_up"] or nxt["reach"] == 0:
            continue
        before = max([o["reach"] for o in a["opts"] if o["makes_power_up"]] or [0])
        if nxt["reach"] > before:
            flags[t] = True
    return flags


def match_scores(p: dict) -> dict:
    """Credit for each bot at one position (top 1, and top 3 where ranked)."""
    opts, at, ch = p["opts"], p["at"], p["choices"]
    n = len(opts)
    s = np.array([o["score"] for o in opts])
    best = s.max()
    ties = np.flatnonzero(np.abs(s - best) <= 1e-9)
    greedy1 = (1.0 / len(ties)) if at in ties else 0.0
    rank = 1 + np.sum(s > s[at] + 1e-9)            # 1 = best
    greedy3 = 1.0 if rank <= 3 else 0.0
    planner = 1.0 if same(ch["planner"], p["move"]) else (greedy1 if ch["planner"] is None else 0.0)
    combos = 1.0 if same(ch["combo"], p["move"]) else (greedy1 if ch["combo"] is None else 0.0)
    if ch["combo"] is not None:
        both = combos
    else:
        both = planner
    out = {
        "random": (1.0 / n, min(3, n) / n),
        "greedy": (greedy1, greedy3),
        "typical": (0.2 * greedy1 + 0.8 / n, None),
        "combos": (combos, None),
        "planner": (planner, None),
        "both": (both, None),
    }
    if opts[0]["search"] is not None:
        v = np.array([o["search"] for o in opts])
        out["search"] = (1.0 if same(ch["search"], p["move"]) else 0.0,
                         1.0 if 1 + np.sum(v > v[at] + 1e-9) <= 3 else 0.0)
    return out


def kind(o: dict, setup: bool = False) -> str:
    """What a move does, for the disagreement table."""
    if o["combo"]:
        return "combines power-ups"
    if o["uses_power_up"]:
        return "fires a power-up"
    if o["makes_power_up"]:
        return "makes a power-up"
    if setup:
        return "sets up a power-up"
    return "plain match"


def disagreements(rep: dict, pos: list[dict], flags: list[bool]) -> list[dict]:
    """Every position where the person's move wasn't among the greedy bot's
    best (its ties): what the person's move did, what greedy's did, and how
    much first-cascade score the person gave up."""
    out = []
    for t, p in enumerate(pos):
        if p.get("hammer") or p["at"] is None:
            continue
        opts = p["opts"]
        s = np.array([o["score"] for o in opts])
        ties = np.flatnonzero(np.abs(s - s.max()) <= 1e-9)
        if p["at"] in ties:
            continue
        mine = opts[p["at"]]
        # Greedy's move: among its ties, the one with most goal hits, then first.
        g = opts[max(ties, key=lambda i: (opts[i]["goal_hits"], -i))]
        nxt = pos[t + 1] if t + 1 < len(pos) and not pos[t + 1].get("hammer") else None
        out.append({"level": rep["level"], "seed": rep["seed"], "order": rep["order"], "t": t,
                    "person": kind(mine, flags[t]), "greedy": kind(g), "greedy_fires": fired(p, g),
                    "shortfall": float(s.max() - mine["score"]),
                    "person_move": mine["move"], "greedy_move": g["move"],
                    "next_move": (nxt["move"] if nxt and nxt["at"] is not None else None),
                    "next_reach": (nxt["opts"][nxt["at"]]["reach"]
                                   if nxt and nxt["at"] is not None and nxt["opts"][nxt["at"]]["makes_power_up"]
                                   else 0),
                    "setup": bool(flags[t])})
    return out


def disagreement_summary(rows: list[dict], positions: int) -> dict:
    kinds = ["plain match", "makes a power-up", "fires a power-up", "combines power-ups",
             "sets up a power-up"]
    table = {k: {g: 0 for g in kinds} for k in kinds}
    for r in rows:
        table[r["person"]][r["greedy"]] += 1
    by_person = {k: sum(table[k].values()) for k in kinds}
    by_greedy = {g: sum(table[k][g] for k in kinds) for g in kinds}
    # The figure's example: a setup move on an island that the next move
    # turned into the power-up reaching most goal cells, where greedy would
    # have played something else.
    ex = [r for r in rows if r["setup"] and r["level"] in ISLANDS and r["next_reach"] > 0]
    ex.sort(key=lambda r: (-r["next_reach"], r["order"], r["t"]))
    return {"positions": positions, "disagree": len(rows), "by_person": by_person, "by_greedy": by_greedy,
            "table": table, "mean_shortfall": float(np.mean([r["shortfall"] for r in rows])) if rows else None,
            "plain_vs_plain": table["plain match"]["plain match"],
            "kept_power_up": sum(1 for r in rows if r["greedy"] in ("fires a power-up", "combines power-ups")
                                 and r["person"] not in ("fires a power-up", "combines power-ups")),
            "kept_by_kind": dict(Counter(" + ".join(r["greedy_fires"]) for r in rows
                                         if r["greedy"] in ("fires a power-up", "combines power-ups")
                                         and r["person"] not in ("fires a power-up", "combines power-ups"))),
            "example": ex[0] if ex else None}


def fit_logit(X: list[np.ndarray], y: list[int], l2: float = 0.1, steps: int = 400) -> np.ndarray:
    """A conditional logit: one weight per feature, softmax over each
    position's legal moves, fit by gradient descent."""
    w = np.zeros(X[0].shape[1])
    lr = 0.5
    for _ in range(steps):
        grad = l2 * w
        for x, k in zip(X, y):
            u = x @ w
            p = np.exp(u - u.max())
            p /= p.sum()
            grad -= (x[k] - p @ x) / len(X)
        w -= lr * grad
    return w


def imitation(games: list[list[dict]]) -> dict:
    """Leave-one-game-out top-1 and top-3 accuracy of the conditional logit,
    and the weights fit on every game."""
    data = [[(features(p["opts"]), p["at"]) for p in g if not p.get("hammer") and p["at"] is not None]
            for g in games]
    hit1 = hit3 = n = 0
    for i in range(len(data)):
        train = [d for j, g in enumerate(data) if j != i for d in g]
        if not train or not data[i]:
            continue
        w = fit_logit([d[0] for d in train], [d[1] for d in train])
        for x, k in data[i]:
            u = x @ w
            order = np.argsort(-u, kind="stable")
            hit1 += order[0] == k
            hit3 += k in order[:3]
            n += 1
    allw = fit_logit([d[0] for g in data for d in g], [d[1] for g in data for d in g])
    return {"top1": hit1 / n, "top3": hit3 / n, "positions": n,
            "weights": dict(zip(FEATURES, map(float, allw)))}


def bot_setups(rep: dict) -> dict:
    """The bots on the replay's level and game seed: setup moves a game by
    the same detector, and wins at the level's limit."""
    L = load_level(rep["level"])
    out = {}
    for name, skill, setup in (("greedy", 1.0, 0.0), ("planner", 1.0, 1.0),
                               ("typical", 0.2, 0.0), ("typical_planner", 0.2, 1.0)):
        s, w = [], []
        for b in range(BOT_SEEDS):
            r = match3.bot_play(L, rep["seed"], skill, seed_for("bot", rep["level"], rep["seed"], b), setup=setup)
            pos = positions({"level": rep["level"], "seed": rep["seed"], "moves": r["moves"]}, 0)
            s.append(sum(setup_flags(pos)))
            w.append(r["status"] == "won")
        out[name] = {"setup": float(np.mean(s)), "win": float(np.mean(w))}
    return out


def main() -> None:
    global BOT_SEEDS
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--replays", default=str(ROOT / "playtest" / "ch22"))
    ap.add_argument("--standin", action="store_true", help="use stand-in replays (no person)")
    ap.add_argument("--bot-seeds", type=int, default=BOT_SEEDS)
    ap.add_argument("--out", default="humanlike.json")
    a = ap.parse_args()
    BOT_SEEDS = a.bot_seeds
    t0 = time.time()

    folder = pathlib.Path(a.replays)
    reps = [] if a.standin else (read_replays(folder) if folder.exists() else [])
    standin = not reps
    if standin:
        print("No playtest replays: using stand-in replays (a stand-in player, not a person).", flush=True)
        reps = standin_replays()

    games, per_game, disagree = [], [], []
    totals: dict[str, list] = {}
    for rep in reps:
        pos = positions(rep, ROLLOUTS)
        games.append(pos)
        flags = setup_flags(pos)
        scored = [match_scores(p) for p in pos if not p.get("hammer") and p["at"] is not None]
        for sc in scored:
            for k, (t1, t3) in sc.items():
                totals.setdefault(k, []).append((t1, t3))
        g = match3.Game(replay_level(rep), rep["seed"])
        for m in rep["moves"]:
            g.step(m)
        disagree.extend(disagreements(rep, pos, flags))
        per_game.append({"level": rep["level"], "seed": rep["seed"], "order": rep["order"],
                         "moves": len(rep["moves"]), "won": g.status == "won",
                         "hammers": sum(m["type"] == "hammer" for m in rep["moves"]),
                         "setup": int(sum(flags)), "bots": bot_setups(rep)})
        print(f"  level {rep['level']} seed {rep['seed']}: {len(rep['moves'])} moves, "
              f"{per_game[-1]['setup']} setup", flush=True)

    match = {}
    for k, v in totals.items():
        t1 = [x[0] for x in v]
        t3 = [x[1] for x in v if x[1] is not None]
        match[k] = {"top1": float(np.mean(t1)), "top3": float(np.mean(t3)) if t3 else None,
                    "positions": len(t1)}
    match["imitation"] = imitation(games)

    def group(pred):
        gs = [g for g in per_game if pred(g["level"])]
        res = {"games": len(gs), "person_setup": float(np.mean([g["setup"] for g in gs])),
               "person_win": float(np.mean([g["won"] for g in gs]))}
        for b in ("greedy", "planner", "typical", "typical_planner"):
            res[f"{b}_setup"] = float(np.mean([g["bots"][b]["setup"] for g in gs]))
            res[f"{b}_win"] = float(np.mean([g["bots"][b]["win"] for g in gs]))
        return res

    groups = {"islands": group(lambda l: l in ISLANDS), "first_ten": group(lambda l: l <= 10),
              "sample_island": group(lambda l: l == 901)}
    isl = groups["islands"]
    implied = min(1.0, isl["person_setup"] / isl["typical_planner_setup"]) if isl["typical_planner_setup"] else None
    sample = [g for g in per_game if g["level"] == 901]
    half = len(sample) // 2
    learning = {"first_half_setup": float(np.mean([g["setup"] for g in sample[:half]])) if half else None,
                "second_half_setup": float(np.mean([g["setup"] for g in sample[half:]])) if half else None}

    out = ROOT / "out" / "ch22"
    out.mkdir(parents=True, exist_ok=True)
    result = {"standin": standin, "protocol": PROTOCOL, "bot_seeds": BOT_SEEDS,
              "rollouts": ROLLOUTS, "depth": DEPTH, "standin_weights": STANDIN if standin else None,
              "games": len(per_game), "positions": match["greedy"]["positions"],
              "match": match, "groups": groups, "implied_setup": implied,
              "learning": learning, "per_game": per_game,
              "disagreements": disagreement_summary(disagree, match["greedy"]["positions"]),
              "boards": board_summary(reps, games),
              "seconds": round(time.time() - t0, 1)}
    (out / a.out).write_text(json.dumps(result, indent=1, default=float))
    print(f"wrote {out / a.out} in {result['seconds']} s")
    for k, v in match.items():
        print(f"  {k:<12} top-1 {v['top1']:.1%}" + (f"  top-3 {v['top3']:.1%}" if v.get("top3") is not None else ""))
    print(f"  setup moves a game on islands: person {isl['person_setup']:.2f}, "
          f"planner {isl['planner_setup']:.2f}, typical + planner {isl['typical_planner_setup']:.2f}")


if __name__ == "__main__":
    main()

"""Each chapter's Try it exercise as one command.

    docker compose run --rm try 1                  # one game and the events the engine reports
    docker compose run --rm try 2                  # the engine's tests, and how hard level 2 plays
    docker compose run --rm try 2 --level 7        # the same for another level
    docker compose run --rm try 4                  # simulate 5,000 installs, train the churn model
    docker compose run --rm try 4 --installs 20000 # the same, at a larger sample
    docker compose run --rm try 3                  # break a rule and watch the golden replays catch it
    docker compose run --rm try 5                  # check the events against the contracts
    docker compose run --rm try 5 --break          # break a few events and watch the validator report them
    docker compose run --rm try 6                  # simulate with identity on and measure it
    docker compose run --rm try 6 --identity-scale 2
    docker compose run --rm try 8                  # build the lake's silver and gold, then again on messy events
    docker compose run --rm try 8 --offline 0.2    # the same with a fifth of sessions sent late
    docker compose run --rm try 9                  # the core metrics, the user walk, and the dashboard
    docker compose run --rm try 9 --as-of 2026-01-20
    docker compose run --rm try 10                 # lineage, quality checks, and deletion requests
    docker compose run --rm try 10 --stale-levels 40
    docker compose run --rm try 13                 # the survey and its nonresponse correction
    docker compose run --rm try 27                 # the LTV walkthrough
    docker compose run --rm try 28                 # postbacks, a geo test, and yield curves
    docker compose run --rm try 29                 # a weekend sale and a discount club, graded

Each exercise calls the chapter's own scripts, which WALKTHROUGH.md lists
one by one, and prints a short summary. Their full outputs go to out/try/,
and any figures to out/try/assets/ (the try service mounts them as out/ and
assets/), so the chapters' reference results and figures stay as they are.
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
PY = sys.executable


def run(*args: str, quiet: bool = True, cwd: pathlib.Path = ROOT) -> subprocess.CompletedProcess:
    p = subprocess.run(list(args), cwd=cwd, text=True, capture_output=quiet)
    if p.returncode != 0 and quiet:
        sys.stdout.write(p.stdout or "")
        sys.stderr.write(p.stderr or "")
    return p


def check(p: subprocess.CompletedProcess) -> None:
    if p.returncode != 0:
        raise SystemExit(f"Stopped: {' '.join(p.args[:3])} exited with {p.returncode}.")


def simulate(installs: int, out: str, *extra: str, who: str = "installs") -> dict:
    print(f"Simulating {installs:,} {who} into {out}/ (a few minutes)...", flush=True)
    check(run(PY, "-m", "sim.gemsim", "--installs", str(installs), "--out", out, *extra))
    return json.loads((ROOT / out / "run.json").read_text())


def r3(x: float) -> str:
    """Three places, rounding halves up like the walkthrough (0.6835 is 0.684)."""
    return f"{x + 1e-9:.3f}"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"

LEGEND = {".": "gem", "#": "hole", "J": "moss", "K": "thick moss", "1": "log", "2": "log (2 hits)",
          "3": "log (3 hits)", "4": "stone", "5": "stone (2 hits)", "6": "stone (3 hits)", "7": "seed pod",
          "8": "seed pod (2 hits)", "9": "seed pod (3 hits)", "F": "flower", "P": "planter", "W": "weed",
          "V": "thorny vines", "A": "acorn", "S": "storm cloud", "H": "hummingbird"}

GOALS = {"clear_jelly": "clear the moss", "break_blockers": "break the blockers",
         "collect_acorns": "collect the acorns", "catch_hummingbirds": "catch the hummingbirds"}


# Chapter 1: one game of level 1, played by the engine's bot, and the events the engine reports.
def ch01(a) -> None:
    from collections import Counter
    import match3
    level = match3.load_level(str(ROOT / "engine" / "levels" / "level_001.json"))
    played = match3.bot_play(level, seed=12345, skill=0.3, bot_seed=1)
    game = match3.Game(level, seed=12345)
    counts, shown = Counter(), None
    for k, move in enumerate(played["moves"]):
        events = game.step(move)
        counts.update(e["type"] for e in events)
        if shown is None and any(e["type"] == "special_created" for e in events):
            shown = (k + 1, move, events)
    print(f"The engine's bot played level 1 (seed 12345): {game.status} with {game.score:,} points "
          f"in {game.moves_made} moves.")
    print("Every move returns events. Over the whole game, the engine reported:")
    for name, n in counts.most_common():
        print(f"  {name:18s} {n:>5,}")
    if shown:
        k, move, events = shown
        print(f"Move {k}, the first to make a power-up, as the developer tools show it:")
        print(f"  {json.dumps(move)}")
        for e in events[:12]:
            print("  " + json.dumps({x: y for x, y in e.items() if x != "tiles"}))
        if len(events) > 12:
            print(f"  ... and {len(events) - 12} more")
    print("These describe the board. Who played, when, and on what device come from telemetry (Chapter 5).")


# Chapter 2: the engine's tests, then a level as the engine reads it and how hard it plays.
def ch02(a) -> None:
    import match3
    print("Running the engine's tests...", flush=True)
    t = run("cargo", "test", "-q", cwd=ROOT / "engine")
    import re
    passed = sum(int(n) for n in re.findall(r"(\d+) passed", t.stdout + t.stderr))
    failed = sum(int(n) for n in re.findall(r"(\d+) failed", t.stdout + t.stderr))
    print(f"  {passed} passed, {failed} failed")
    n = a.level
    path = ROOT / "engine" / "levels" / f"level_{n:03d}.json"
    level = match3.load_level(str(path))
    print(f"Level {n} ({path.relative_to(ROOT)}): {level['rows']} x {level['cols']}, "
          f"{level['colors']} colors, {level['moves']} moves; goals: "
          + ", ".join(GOALS.get(g["type"], g["type"]) for g in level["goals"]))
    for row in level["layout"]:
        print("  " + " ".join(row))
    used = sorted({ch for row in level["layout"] for ch in row})
    print("  " + ", ".join(f"{ch} {LEGEND.get(ch, '?')}" for ch in used))
    games = 300
    wins = {}
    for skill in (0.1, 0.3, 0.5):
        wins[skill] = sum(match3.bot_play(level, seed=s, skill=skill, bot_seed=s)["status"] == "won"
                          for s in range(games)) / games
    print(f"The bot's win rate over {games} games at each skill:  "
          + "   ".join(f"{k:.1f}: {pct(v)}" for k, v in wins.items()))
    print(f"Edit {path.relative_to(ROOT)} and run this again to see how the change plays.")


# Chapter 3: break the refill rule in a copy of the engine and run the golden replays.
def ch03(a) -> None:
    work = pathlib.Path(tempfile.mkdtemp(prefix="gg-broken-"))
    shutil.copytree(ROOT / "engine", work / "engine", ignore=shutil.ignore_patterns("target"))
    src = work / "engine" / "core" / "src" / "game.rs"
    text = src.read_text()
    rule, broken = "for r in (0..=low).rev() {", "for r in 0..=low {"
    assert text.count(rule) == 1, "the refill loop moved; update code/try_it.py"
    src.write_text(text.replace(rule, broken))
    env = os.environ | {"CARGO_TARGET_DIR": str(ROOT / "engine" / "target" / "try-broken")}
    print("Golden replays on the engine as it is...", flush=True)
    ok = run("cargo", "test", "-q", "-p", "match3-core", "--test", "rules", "golden", cwd=ROOT / "engine")
    print("  passed" if ok.returncode == 0 else "  FAILED (the engine you have already differs)")
    print(f"Golden replays with tiles refilling top down instead of bottom up\n"
          f"(in engine/core/src/game.rs, `{rule}` becomes `{broken}`)...", flush=True)
    bad = subprocess.run(["cargo", "test", "-q", "-p", "match3-core", "--test", "rules", "golden"],
                         cwd=work / "engine", env=env, text=True, capture_output=True)
    shutil.rmtree(work, ignore_errors=True)
    if bad.returncode == 0:
        print("  passed, which it shouldn't")
        return
    import re
    hit = re.search(r"level_(\d+)\.json move (\d+)", bad.stdout + bad.stderr)
    if hit:
        print(f"  failed, as it should: the golden replay of level {int(hit[1])} stops matching "
              f"at move {int(hit[2]) + 1}")
    else:
        print("  failed, as it should")
    print("Your engine is unchanged; the broken copy is gone.")


# Chapter 4: simulate, train the day-7 churn model, and replay one saved game.
def ch04(a) -> None:
    rep = simulate(a.installs, "lake")
    ev = rep["events"]
    print(f"  {sum(v for k, v in ev.items() if k != 'replays'):,} events in {rep['seconds']:.0f} s; "
          f"{ev.get('replays', 0):,} attempts played move by move")
    print("Training the day-7 churn model on day-1 features...", flush=True)
    check(run(PY, "code/ch04/churn.py", "lake"))
    r = json.loads((OUT / "ch04" / "results.json").read_text())
    m = r["models"]
    print(f"  {r['installs']:,} installs with seven days of data ({r['test']:,} in the test set)")
    print(f"  look gone by day 7 {pct(r['observed_gone_day7'])}, truly quit {pct(r['true_quit_by_day7'])}")
    print("  AUC                      observed label   true quits")
    for name in ("logistic", "boosted trees"):
        print(f"  {name:24s} {r3(m[name]['auc_observed_label']):>14s} {r3(m[name]['auc_true_quit']):>12s}")
    print(f"  {'oracle (hidden traits)':24s} {'':>14s} {r3(r['oracle_auc_true_quit']):>12s}")

    import pandas as pd
    import match3
    g = pd.read_parquet(ROOT / "lake" / "replays" / "replays.parquet").iloc[0]
    level = match3.load_level(str(ROOT / "engine" / "levels" / f"level_{g.plays_like:03d}.json"))
    game = match3.Game(level, seed=int(g.seed))
    for move in json.loads(g.moves):
        game.step(move)
    same = f"{game.state_hash():016x}" == g.state_hash and game.score == g.score
    print(f"Replayed one saved game on the engine: {'same final state and score' if same else 'MISMATCH'} "
          f"({'won' if g.won else 'lost'}, {len(json.loads(g.moves))} moves).")


def ensure_lake() -> None:
    if not (ROOT / "lake" / "run.json").exists():
        print("No lake yet, so first the Chapter 4 run.")
        simulate(5000, "lake")


# Chapter 5: the contracts, the power-up fields, and one event checked against its replay.
def ch05(a) -> None:
    ensure_lake()
    if a.broken:
        return ch05_break()
    print("Checking the events against the contracts...", flush=True)
    p = run(PY, "events/validate.py", "lake")
    check(p)
    print("  " + p.stdout.strip().replace("\n", "\n  "))
    print("Replaying the attempts played move by move to count power-ups...", flush=True)
    check(run(PY, "code/ch05/attempt_summary.py", "lake"))
    s = json.loads((OUT / "ch05" / "powerups.json").read_text())
    c, w = s["mean_created"], s["share_with_combo"]
    print(f"  {s['attempts']:,} attempts: wins make {c['True']:.1f} power-ups and losses {c['False']:.1f};")
    print(f"  {pct(w['True'])} of wins set off a combo, against {pct(w['False'])} of losses")
    check(run(PY, "code/ch05/example_event.py", "lake"))
    k = json.loads((OUT / "ch05" / "level_end_example_check.json").read_text())
    print(f"One level_end event, replayed on the engine: score {k['replayed_score']:,} "
          f"(the event says {k['lake_score']:,}), seq {k['lake_seq']} (counted {k['counted_seq']}).")
    print("The whole event is in out/try/ch05/level_end_example.json.")


def ch05_break() -> None:
    import duckdb
    src = ROOT / "lake" / "bronze" / "level_end"
    day = sorted(src.glob("date=*"))[0]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="gg-break-"))
    dst = tmp / "bronze" / "level_end" / day.name
    dst.mkdir(parents=True)
    con = duckdb.connect()
    con.sql(f"""
        COPY (
          SELECT * EXCLUDE (n) REPLACE (
            CASE WHEN n % 50 = 1 THEN NULL ELSE seq END AS seq,
            CASE WHEN n % 40 = 2 THEN struct_update(payload, result := 'gave_up')
                 WHEN n % 60 = 3 THEN struct_insert(payload, coins_spent := 250)
                 ELSE payload END AS payload)
          FROM (SELECT *, row_number() OVER () AS n
                FROM read_parquet('{day}/*.parquet'))
        ) TO '{dst}/part.parquet' (FORMAT parquet)""")
    n = con.sql(f"SELECT count(*) FROM read_parquet('{dst}/*.parquet')").fetchall()[0][0]
    print(f"Broke three things in a copy of one day's level_end events ({n:,} events): a missing seq,\n"
          f"a result the contract doesn't list, and a field it doesn't have. The validator says:", flush=True)
    p = run(PY, "events/validate.py", str(tmp), "--all")
    print("  " + p.stdout.strip().replace("\n", "\n  "))
    shutil.rmtree(tmp, ignore_errors=True)


# Chapter 6: simulate with identity on, build the identity map, and compare retention.
def ch06(a) -> None:
    extra = ["--identity"] + (["--identity-scale", str(a.identity_scale)] if a.identity_scale != 1 else [])
    simulate(a.installs, "lake_identity", *extra, who="people")
    print("Building the identity map from the events and measuring retention...", flush=True)
    check(run(PY, "code/ch06/identity_metrics.py", "lake_identity"))
    r = json.loads((OUT / "ch06" / "identity.json").read_text())
    made, lv = r["made"], r["levels"]
    print(f"  {made['persons']:,} people made {made['installs']:,} install IDs; "
          f"{pct(made['share_persons_signed_in'])} signed in")
    print(f"  the map: {r['map']['account_mmp']['players']:,} players, "
          f"{r['map']['account_mmp']['false_merges']} false merges")
    print("  counted by           players     D1      D7     D30")
    for key, name in (("install", "install ID"), ("resolved", "identity map"), ("person", "true person")):
        x = lv[key]
        print(f"  {name:16s} {x['players_total']:>11,} {pct(x['d1']):>6} {pct(x['d7']):>7} {pct(x['d30']):>7}")
    print(f"  signed-in players bring in {pct(r['coverage']['signed_in']['revenue'])} of revenue")


# Chapter 7: the simulated players replayed through the game server.
def ch07(a) -> None:
    ensure_lake()
    print(f"Replaying {a.players:,} simulated players (all the payers among them) through the game server...",
          flush=True)
    check(run(PY, "code/ch07/replay_clients.py", "lake", "--players", str(a.players), *(["--flood"] if a.flood else [])))
    r = json.loads((OUT / "ch07" / "server.json").read_text())
    st, g, lk = r["stats"], r["grade"], r["lake"]
    c = st["collector"]
    print(f"  {r['calls']:,} calls; {r['events_sent']:,} client events sent, {r['events_resent']:,} sent twice")
    print(f"  collector: {c.get('accepted', 0):,} accepted, {c.get('duplicate', 0):,} duplicates dropped, "
          f"{c.get('no_consent', 0):,} refused after {r['deletion_requests']} deletion requests")
    end, rv = r["revenue_at_end"], st["revenue"]
    print(f"  revenue: ${end['gross_usd']:,.2f} gross from {end['purchases']} purchases; {end['reversed']} refunds and "
          f"chargebacks by the last day,\n  {r['reversals_after_end']} more in the 60 days after, net ${lk['net_usd']:,.2f}")
    print(f"  the ledger against the simulator: coins agree on {g['coins_match']:,} of {g['graded']:,} installs, "
          f"lives on {g['lives_match']:,}")
    print(f"    (not graded: {g['deleted']} deleted, {g['tangled']} the simulator tangled; see the chapter)")
    print(f"  events by config: " + ", ".join(f"{k} {v:,}" for k, v in lk["events_by_config"].items())
          + "; level 12 exposures: " + ", ".join(f"{k} {v}" for k, v in lk["exposures"].items()))
    if a.flood:
        f = r["flood"]
        fc = f["stats"]["collector"]
        print(f"  the flood: {f['sent']:,} events in {f['seconds']} s; {fc.get('accepted', 0)} accepted, "
              f"{fc.get('over_budget', 0):,} over budget, {len(f['stats']['alerts'])} alert")
        for why, n in f["stats"]["rejected"].items():
            print(f"    rejected: {why}")
    print("The server's lake is in lake_server/; Chapters 8 and 9 run on it too:")
    print("  docker compose run --rm python code/ch08/pipeline.py lake_server")


# Chapter 8: build silver and gold, then again on a messy copy of bronze.
def ch08(a) -> None:
    ensure_lake()
    sys.path.insert(0, str(ROOT / "code" / "ch08"))
    import mess
    import pipeline
    if a.offline is not None:
        mess.OFFLINE_SHARE = a.offline
    print("Building silver and gold from the simulator's bronze...", flush=True)
    check(run(PY, "code/ch08/pipeline.py", "lake"))
    r = json.loads((OUT / "ch08" / "pipeline_lake.json").read_text())
    t = r["truth"]
    print(f"  {t['gold_installs']:,} of {t['truth_installs']:,} installs, {t['gold_attempts']:,} of "
          f"{t['truth_attempts']:,} attempts, and ${t['gold_revenue']:,.2f} of ${t['truth_revenue']:,.2f} "
          f"revenue match the truth;")
    print(f"  {t['cleared_mismatch']} installs with a different count of levels cleared")
    print(f"Adding offline phones ({pct(mess.OFFLINE_SHARE)} of sessions) and retries "
          f"({pct(mess.RETRY_SHARE)} of events) to a copy...", flush=True)
    s = mess.mess(ROOT / "lake", ROOT / "lake_messy")
    print(f"  {s['offline_sessions']:,} sessions sent late, a median of {s['delay_hours_p50']:.1f} hours "
          f"and a 99th percentile of {s['delay_hours_p99'] / 24:.1f} days")
    check(run(PY, "code/ch08/pipeline.py", "lake_messy"))
    m = json.loads((OUT / "ch08" / "pipeline_lake_messy.json").read_text())
    rows = m["rows"]
    extra = sum(rows[e]["bronze"] - rows[e]["silver"] for e in mess.CLIENT_EVENTS)
    print(f"  bronze has {extra:,} repeated events; silver keeps the first copy of each")
    starts = rows["level_start"]
    print(f"  counted from bronze, attempts would be {starts['bronze'] / starts['silver'] - 1:.1%} too high")
    lt = m["lateness"]
    print(f"  {pct(lt['share_late'])} of client events land after their day; closing each day at midnight")
    print(f"  undercounts DAU by {pct(lt['dau_undercount_day0']['mean'])} on average "
          f"({pct(lt['dau_undercount_day0']['max'])} at worst), waiting one day by "
          f"{pct(lt['dau_undercount_day1']['mean'])}, three days by {pct(lt['dau_undercount_day3']['mean'])}")
    same = pipeline.gold_equal(ROOT / "lake", ROOT / "lake_messy")
    print("Gold from the messy copy, rebuilt in full: "
          + ", ".join(f"{k} {'identical' if v else 'DIFFERENT'}" for k, v in same.items()) + ".")


# Chapter 9: the metrics layer, the user walk, golden-metric candidates, and the dashboard.
def ch09(a) -> None:
    ensure_lake()
    if not (ROOT / "lake" / "gold" / "installs.parquet").exists():
        print("Building the lake's silver and gold tables first (Chapter 8)...", flush=True)
        check(run(PY, "code/ch08/pipeline.py", "lake"))
    print("Computing the metrics from their definitions...", flush=True)
    check(run(PY, "code/ch09/metrics.py", "lake"))
    r = json.loads((OUT / "ch09" / "metrics.json").read_text())
    h, c, g = r["headline"], r["checks"], r["golden"]
    d = h["day30"]
    print(f"  day 30: DAU {d['dau']:,.0f}, DAU/MAU {d['stickiness']:.2f}, ARPDAU ${d['arpdau']:.3f} (net), "
          f"conversion {pct(d['conversion'])}, golden metric {d['attempts_per_dau']:.1f} attempts per DAU")
    for p, v in h["retention"].items():
        print(f"  {p:8s} D1 {pct(v['d1'])}, D7 {pct(v['d7'])}, D30 {pct(v['d30'])}")
    w = h["walk_day30"]
    print(f"  user walk into {w['date']}: {w['dau_before']:,} - {w['lapsed']:,} lapsed + {w['new']:,} new "
          f"+ {w['reactivated']:,} reactivated = {w['dau_after']:,} ({'adds up' if c['walk_adds_up'] else 'MISMATCH'})")
    print(f"  revenue ${c['gross_usd']:,.2f}, against ${c['truth_revenue']:,.2f} in the truth")
    print("  golden-metric candidates, first week against still playing at day 30 (AUC):")
    for k, v in sorted(g["auc"].items(), key=lambda kv: -kv[1]):
        print(f"    {g['labels'][k]:16s} {r3(v)}")
    extra = ["--as-of", a.as_of] if a.as_of else []
    check(run(PY, "code/ch09/dashboard.py", "lake", *extra))
    when = f", as of {a.as_of}," if a.as_of else ""
    print(f"The dashboard{when} is out/try/ch09/dashboard.html: open it in a browser.")


# Chapter 10: lineage from the SQL, checks between layers, and deletion requests carried through.
def ch10(a) -> None:
    lake = ROOT / "lake_identity"
    if not (lake / "bronze").exists():
        simulate(a.installs, "lake_identity", "--identity", who="people")
        shutil.rmtree(lake / "requests", ignore_errors=True)
    print("Building silver, gold, and player_days...", flush=True)
    check(run(PY, "code/ch10/build.py", "lake_identity"))
    check(run(PY, "code/ch10/lineage.py", "lake_identity"))
    g = json.loads((OUT / "ch10" / "lineage.json").read_text())["summary"]
    print(f"  lineage from the SQL: {g['jobs']} jobs, {g['datasets']} tables, "
          f"{len(g['with_identifiers'])} of them carrying player IDs")

    def quality(name, *extra):
        check(run(PY, "code/ch10/quality.py", name, *extra))
        tag = name + (f"_stale{extra[-1]}" if extra else "")
        q = json.loads((OUT / "ch10" / f"quality_{tag}.json").read_text())
        print(f"  {q['passed']} checks passed, {q['failed']} failed"
              + "".join(f"\n    FAILED: {c['check']} ({c['observed']:,}) {c['detail']}"
                        for c in q["checks"] if not c["passed"]))
        return q
    check(run(PY, "code/ch10/deletion.py", "lake_identity", "--queue"))
    print("Data quality checks on the lake as built...", flush=True)
    q = quality("lake_identity")
    print(f"  {q['payers_without_client_install']:,} payers never sent a client install event "
          f"(${q['revenue_without_client_install']:,.2f} of ${q['revenue']:,.2f}); all declined analytics")
    if a.stale_levels:
        print(f"The same checks with a level dictionary from a build with {a.stale_levels} levels...", flush=True)
        quality("lake_identity", "--stale-levels", str(a.stale_levels))
    print("Carrying the deletion requests through every layer...", flush=True)
    check(run(PY, "code/ch10/deletion.py", "lake_identity"))
    d = json.loads((OUT / "ch10" / "deletion_lake_identity.json").read_text())
    gr = d["graded"]
    print(f"  {d['requests']['delete']} deletion requests ({d['named'].get('account_id', 0)} named an account, "
          f"{d['named'].get('install_id', 0)} an install); the map found {d['resolved_installs']} installs, "
          f"{d['requests_more_than_one_install']} requests with more than one")
    print(f"  {sum(v for k, v in d['rows_before'].items() if k.startswith('bronze.')):,} bronze rows deleted; "
          f"after the rebuild the scan still found "
          + (", ".join(f"{v:,} in {k}" for k, v in d["scan_after_rebuild"].items()) or "nothing")
          + f"; final scan: {'clean' if not d['scan_final'] else d['scan_final']}")
    print(f"  {d['requests']['withdraw']} consent withdrawals: {d['gameplay_after_withdrawal_removed']:,} "
          f"gameplay events sent after them removed")
    print(f"  graded against the truth: {gr['installs_found']} of {gr['true_installs']} installs found; "
          f"{gr['requests_incomplete']} requests left {gr['installs_missed']} installs behind")
    print("The same checks on the lake after deletion...", flush=True)
    quality("lake_identity_deleted")


def ch11(a) -> None:
    ensure_lake()
    if not (ROOT / "lake_messy" / "bronze").exists():
        sys.path.insert(0, str(ROOT / "code" / "ch08"))
        import mess
        print("Copying the lake with offline phones and retries (Chapter 8)...", flush=True)
        mess.mess(ROOT / "lake", ROOT / "lake_messy")
    if not (ROOT / "lake" / "gold" / "player_days.parquet").exists():
        print("Building the lake's silver, gold, and player_days first (Chapters 8 and 9)...", flush=True)
        check(run(PY, "code/ch10/build.py", "lake"))
    print("Measuring what one player-day weighs, and scaling it up...", flush=True)
    check(run(PY, "code/ch11/scale.py", "lake"))
    s = json.loads((OUT / "ch11" / "scale_lake.json").read_text())
    pd_ = s["per_player_day"]
    print(f"  one active player-day: {pd_['events']:.1f} events, {pd_['json_bytes'] / 1000:.1f} KB as JSON, "
          f"{pd_['parquet_bytes'] / 1000:.1f} KB as Parquet; the busiest minute is "
          f"{s['peak_to_mean']:.2f} times the day's average")
    for r in s["scaled"]:
        print(f"  at {r['dau']:>10,} DAU: {r['events_per_day']:>12,} events a day, "
              f"{r['events_per_second_peak']:>7,} a second at peak, "
              f"{r['parquet_tb_per_year']:>6,.2f} TB of Parquet a year")
    print(f"  a daily run that rebuilds everything reads {s['full_to_window']:.1f} times as much bronze over "
          f"{s['days']} days as one that reads a {s['window_days']}-day window "
          f"({s['last_day_full_to_window']:.0f} times on the last day)")
    print(f"Running the pipeline as dbt models on the messy copy, then {a.replay_days} incremental days...",
          flush=True)
    check(run(PY, "code/ch11/dbt_run.py", "lake_messy", "--replay-days", str(a.replay_days),
              "--window-days", str(a.window_days)))
    d = json.loads((OUT / "ch11" / "dbt_lake_messy.json").read_text())
    for r in d["runs"]:
        failed = f", FAILED: {', '.join(r['failed'])}" if r["failed"] else ""
        if r.get("skipped"):
            failed += f", {r['skipped']} skipped downstream"
        print(f"  {r['kind']:<11} through {r['through']}: {r['models']} models, {r['tests']} tests"
              f"{failed} ({r['seconds']:.0f} s)")
    if d.get("stopped"):
        print("  a test failed, so dbt skipped the models downstream of it; the test names the column.\n"
              "  Put the contract back and run this again for the rest.")
        return
    diff = {k: v for k, v in d["gold_vs_scripts"].items() if v.get("only_dbt") or v.get("only_scripts")}
    print("  gold and silver match Chapter 8 and 9's scripts row for row" if not diff
          else f"  tables that differ from the scripts: {diff}")
    tch = d["touched"]
    print(f"  one day's arrivals reach back into up to {tch['max_event_dates_per_arrival_day']} event dates "
          f"({tch['max_days_late']} days at most); those are the gold days each run rebuilds")
    rr, ln = d["rerun"], d["lineage"]
    print(f"  running the last day again changed {len(rr['changed'])} of {rr['tables']} tables"
          + (f" ({', '.join(rr['changed'])})" if rr["changed"] else ""))
    print(f"  lineage: dbt's graph has {ln['dbt_edges']} edges, Chapter 10's parsed SQL {ln['sql_edges']}, "
          f"{ln['both']} in both")
    print("Simulating a release that adds a field and renames a value, for half the installs...", flush=True)
    check(run(PY, "code/ch11/schema_change.py", "lake_messy"))
    c = json.loads((OUT / "ch11" / "schema_lake_messy.json").read_text())
    k = c["hints_shown_kept"]
    yn = lambda b: "kept" if b else "dropped"
    print(f"  new field hints_shown, from {c['add_day']}: {yn(k['by_name'])} when bronze is read by name, "
          f"{yn(k['first_file'])} with the first file's schema")
    t_, ig, fx = c["win_rate_true"], c["win_rate_ignoring_version"], c["win_rate_by_version"]
    print(f"  'win' renamed 'won' from {c['break_day']}: win rate after it {ig['after']:.1%} ignoring the "
          f"version, {fx['after']:.1%} reading by version, {t_['after']:.1%} true")
    failed = [n.split("__")[0].replace("_level_end_", " on level_end.") for n in c["dbt"]["failed"]]
    print(f"  contract tests on level_end: {len(failed)} of {c['dbt']['tests']} failed"
          + (f" ({', '.join(failed)}; {c['contract_violations']:,} rows outside the contract)" if failed else ""))


# Chapter 14: churn labels, a churn model, a driver analysis, and who to
# target with an offer, graded against the simulator's truth.
def ch14(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} installs four ways, in memory: as they are, with easier and harder "
          "levels, and with and without the offer, `OFFER` in code/ch14/retention.py "
          "(several minutes)...", flush=True)
    check(run(PY, "code/ch14/retention.py", "--installs", str(n), "--out", "retention_try.json"))
    r = json.loads((OUT / "ch14" / "retention_try.json").read_text())
    for row in r["labels"]:
        print(f"  churned after {row['days']:>2} idle days: {pct(row['precision'])} of those labeled "
              f"had really quit ({row['on_a_break']:,} were on a break)")
    c = r["churn"]["boosted trees"]
    print(f"  churn model (boosted trees): AUC {c['auc_label']:.3f} against the label, "
          f"{c['auc_true']:.3f} against who truly quits by day 21")
    arms = r["drivers"]["arms"]
    for k in ("easier", "harder"):
        print(f"  {k} levels: the driver model predicts {arms[k]['model_says']:+.2f} days played, "
              f"the truth is {arms[k]['true_change']:+.2f}")
    t = r["targeting"]
    print(f"  the offer, pilot effect {t['pilot_effect_days']:+.2f} days a player; "
          f"by why players quit: " + ", ".join(f"{k} {v['extra_days']:+.2f}" for k, v in t["by_reason"].items()))
    for name, v in t["rules"].items():
        print(f"  offer to {name}: {v['extra_days_per_player']:+.2f} days a player, "
              f"{v['revenue_change_per_player']:+.2f} dollars a player")


# Chapter 15: personas for the studio, and bad actors found four ways.
def ch15(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} installs in memory, with 0.2% each of bots, double grants, and "
          "tampered clients (about a minute and a half)...", flush=True)
    check(run(PY, "code/ch15/players.py", "--installs", str(n)))
    r = json.loads((OUT / "ch15" / f"players_{n}.json").read_text())
    s = r["segments"]
    print(f"  {s['k']} personas (silhouette by k: " + ", ".join(f"{k} {v}" for k, v in s["silhouette"].items()) + ")")
    for k, z in s["profile_mean"].items():
        print(f"  persona {k}: {pct(s['share'][k])} of players, {pct(s['revenue_share'][k])} of revenue; "
              f"{z['active_days']:.1f} days, {z['levels']:.0f} levels, win rate {pct(z['win_rate'])}")
    print("  hidden traits the personas explain: " + ", ".join(
        f"{k} {pct(v)}" for k, v in s["trait_variance_explained"].items()))
    ae = r["autoencoder"]
    print(f"  autoencoder, worst {pct(ae['flag_share'])}: {ae['flagged']} flagged, {ae['fair_flagged']} of them fair; "
          "caught " + ", ".join(f"{k} {pct(v)}" for k, v in ae["recall_by_kind"].items()))
    for name in ("ledger_check", "speed_check"):
        c = r[name]
        print(f"  {name.replace('_', ' ')}: " + ", ".join(f"{k} {v}" for k, v in c["by_kind"].items())
              + f", fair players {c['fair_flagged']}")
    rp = r["replay_check"]
    print(f"  replay on the engine: honest wins {rp['honest']['replay_says_won']} of {rp['honest']['replayed']} "
          f"replay to wins, tampered {rp['tampered']['replay_says_won']} of {rp['tampered']['replayed']}")


# Chapter 16: features generated from the contracts, a new feature's events,
# the point-in-time leak, and scores published to the game server.
def ch16(a) -> None:
    print("Generating features from the event contracts on a 20,000-install lake with a daily reward "
          "shipped on day 20 (it's simulated the first time, a few minutes)...", flush=True)
    check(run(PY, "code/ch16/features.py"))
    r = json.loads((OUT / "ch16" / "features.json").read_text())
    for day, v in r["snapshots"].items():
        print(f"  {v['date']}: {v['events_with_data']} events with data, {v['features']} features"
              + (f", new: {', '.join(v['new_features'])}" if v["new_features"] else ""))
    for k, v in r["models"].items():
        if "new_event" in k:
            print(f"  {k}: AUC {v['without']:.3f} without the new features, {v['with']:.3f} with them")
        else:
            print(f"  {k}: " + ", ".join(f"{m} AUC {x:.3f}" for m, x in v.items()))
    h = r["hand_built"]
    print(f"  {len(h['features'])} hand-built features: churn AUC {h['churn_auc']:.3f}, "
          f"first purchase AUC {h['first_purchase_auc']:.3f}")
    print("  what the churn model leans on most: " + ", ".join(
        f"{k} ({v:.3f})" for k, v in list(r["importance_churn"].items())[:3]))
    L = r["leak"]
    print(f"  the leak: offline AUC {L['leaky_holdout_auc']:.3f} leaky, {L['honest_holdout_auc']:.3f} point in time; "
          f"live {L['leaky_model_live_auc']:.3f} and {L['honest_model_live_auc']:.3f}")
    p = r["published"]
    print(f"  published {p['rows']:,} first-purchase scores from the {p['champion']} champion to the game server; "
          f"{pct(p['share_below_1pct'])} are below 1%")


# Chapter 18: how hard each level is, for whom, graded against the truth.
def ch18(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} installs in memory and measuring each level's difficulty (under a minute)...",
          flush=True)
    check(run(PY, "code/ch18/difficulty.py", "--installs", str(n), "--out", "difficulty_try.json"))
    r = json.loads((OUT / "ch18" / "difficulty_try.json").read_text())
    S, H = r["selection"], r["hard_vs_easy"]
    print(f"  {r['attempts_levels_1_50']:,} attempts on levels 1 to 50; a typical new player has skill "
          f"{r['reference_skill']}")
    print(f"  practice: players have made {S['mean_practice_level_10']:.0f} attempts by level 10 and "
          f"{S['mean_practice_level_50']:.0f} by level 50")
    print(f"  raw win rates overstate a new player's chance by {100 * S['raw_minus_true_win_early']:.1f} points on "
          f"levels 1 to 10 and {100 * S['raw_minus_true_win_late']:.1f} on levels 31 to 50")
    for k, label in (("raw_win_rate", "raw win rate"), ("irt", "Rasch model"),
                     ("irt_learning", "Rasch model with practice")):
        g = r["grade"][k]
        print(f"  {label:<26} rank correlation with the truth {g['spearman']:.3f}, "
              f"mean error {g['mean_abs_error']:.3f} logits")
    print(f"  hardest quarter of levels: {pct(H['quit_rate_hard'])} of the players who reach one quit there "
          f"(easiest quarter {pct(H['quit_rate_easy'])}), and {pct(H['revenue_share_hard'])} of the revenue")
    print(f"  level 12, tier '{r['level_12']['tier']}' in the level file, is the "
          f"{r['level_12_rank_easiest']}th easiest of 50 for a new player")
    print("Rating levels from their starting boards: 50 levels, 100 variants, and 25 islands, "
          "40 bot plays each with no move limit (about two minutes)...", flush=True)
    check(run(PY, "code/ch18/evaluation.py", "--variants", "2", "--islands", "25", "--plays", "40",
              "--out", "evaluation_try.json"))
    check(run(PY, "code/ch18/hand_eval.py", "--levels", "evaluation_try_levels.csv", "--out", "hand_eval_try.json"))
    e = json.loads((OUT / "ch18" / "evaluation_try.json").read_text())
    h = json.loads((OUT / "ch18" / "hand_eval_try.json").read_text())
    print(f"  {e['levels']} levels, needing {e['mean_moves_range'][0]:.0f} to {e['mean_moves_range'][1]:.0f} "
          f"moves on average")
    print(f"  hand-weighted score, nothing fit: rank correlation with moves needed {h['spearman_moves']:.2f}; "
          f"islands need {h['island_vs_same_score']:.1f}x the moves of other levels with the same score")
    for s in e["steps"]:
        print(f"  {s['step']:<30} rank correlation with moves needed {s['spearman_moves']:.2f}; "
              f"islands take {s['island_ratio']:.2f}x the moves it predicts")
    sp = e["spread"]
    print(f"  {sp['n']} levels average {sp['mean_moves_lo']:.0f} to {sp['mean_moves_hi']:.0f} moves, "
          f"yet {pct(sp['win_lo'])} to {pct(sp['win_hi'])} of their plays finish within {e['common_limit']}")


# Chapter 17: experiments graded against the truth: the level 12 test, A/A
# tests with and without peeking, a staged rollout, and a revenue test.
def ch17(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} installs ten ways in memory (several minutes)...", flush=True)
    check(run(PY, "code/ch17/experiments.py", "--installs", str(n), "--out", "experiments_try.json"))
    r = json.loads((OUT / "ch17" / "experiments_try.json").read_text())
    L = r["level12"]
    print(f"  Level 12, three more moves: {L['exposed']['treatment']:,} treatment and "
          f"{L['exposed']['control']:,} control players exposed")
    for name, label in (("level12_attempts", "attempts on level 12"), ("attempts", "level attempts, 14 days"),
                        ("active_days", "active days, 14 days")):
        m = L["metrics"][name]
        print(f"    {label:<24} estimate {m['estimate']:+.2f} ({m['lo']:+.2f} to {m['hi']:+.2f}), "
              f"true {m['true']:+.2f}")
    P = r["peeking"]
    print(f"  A/A tests: {pct(P['significant_at_end'])} significant at the planned end, "
          f"{pct(P['ever_significant'])} significant at some daily look")
    R = r["rollout"]
    print(f"  Staged rollout: {R['test']:,} updated in the first week, {R['control']:,} control; "
          f"attempts before the release {R['pre_attempts']['test']:.1f} vs {R['pre_attempts']['control']:.1f}")
    print(f"    comparing the groups {pct(R['naive_relative'])}, difference in differences "
          f"{pct(R['did_relative'])} ({pct(R['did_boot_lo'])} to {pct(R['did_boot_hi'])}), "
          f"true {pct(R['true_relative'])}")
    print(f"    by week, true {pct(R['weeks']['week_1']['true_relative'])} then "
          f"{pct(R['weeks']['week_2']['true_relative'])}")
    O = r["offer"]["revenue"]
    print(f"  Booster revenue test: top 1% of players bring {pct(r['offer']['top_1pct_revenue_share'])} of revenue")
    usd = lambda x: f"{'-' if x < 0 else '+'}${abs(x):.3f}"
    print(f"    estimate {usd(O['estimate'])} ({usd(O['lo'])} to {usd(O['hi'])}), with CUPED "
          f"{usd(O['cuped'])} ({usd(O['cuped_lo'])} to {usd(O['cuped_hi'])}), true {usd(O['true'])}")
    print("Planning tests: simulating twice more for sample sizes and interval coverage (about a minute)...",
          flush=True)
    check(run(PY, "code/ch17/planning.py", "--installs", str(n), "--out", "planning_try.json"))
    p = json.loads((OUT / "ch17" / "planning_try.json").read_text())
    for name, label in (("attempts", "level attempts"), ("active_days", "active days"), ("revenue", "revenue")):
        z = p["sample_size"][name]
        print(f"  to detect a 5% change in {label:<15} {z['players_a_group']:>10,} players a group "
              f"(standard deviation {z['cv']:.1f} times the mean)")
    for name in ("attempts", "revenue"):
        for c in p["coverage"][name]["runs"]:
            print(f"  {name:<9} {c['players_a_group']:>5,} a group: 95% intervals contain the truth "
                  f"{pct(c['t_coverage'])} (t-test), {pct(c['bootstrap_coverage'])} (bootstrap)")


# Chapter 12: a first-week funnel with a bug in one build, and a playtest
# that measures whether new players learn to combine power-ups.
def ch12(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} installs and a 100-player playtest in memory (a few minutes)...", flush=True)
    check(run(PY, "code/ch12/ftue.py", "--installs", str(n), "--playtest", "100", "--out", "ftue_try.json"))
    r = json.loads((OUT / "ch12" / "ftue_try.json").read_text())
    print("  First-week funnel, share of installs:")
    for step, v in r["funnel"]["reached"].items():
        print(f"    {step:<20} {pct(v)}")
    print("  Won level 3, of those who started it, by build and phone:")
    for g, v in r["split"].items():
        print(f"    {g:<14} {pct(v['finished level 3 of started']):>6}   "
              f"({v['n']:,} players; level 3 starts with no end: {pct(r['level 3 starts with no end'][g]['with no end'])})")
    b = r["bug cost"]
    print(f"  The bug's {b['players']:,} players, with it and without it (truth): won level 3 "
          f"{pct(b['won level 3 with bug'])} vs {pct(b['won level 3 without'])}, revenue "
          f"${b['revenue with bug']:,.0f} vs ${b['revenue without']:,.0f}")
    p = r["playtest"]
    by = {x["attempt"]: x for x in p["by attempt"]}
    print(f"  Playtest, {p['players']} players: {pct(by[3]['combined'])} had combined two power-ups by attempt 3, "
          f"but {pct(by[3]['learned (truth)'])} had truly learned to plan combos")
    print(f"  Combos per attempt: {p['combos per attempt']['before learning']} before learning, "
          f"{p['combos per attempt']['after learning']} after; a player's own rate finds learners with "
          f"AUC {p['own rate, last 10 attempts, AUC for learned']}")


# Chapter 13: a day-7 survey and a drop-off analysis on simulated players,
# with the truth beside both.
def ch13(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} installs in memory, with a survey on day 7 (under a minute)...", flush=True)
    check(run(PY, "code/ch13/research.py", "--installs", str(n), "--out", "research_try.json"))
    r = json.loads((OUT / "ch13" / "research_try.json").read_text())
    s = r["survey"]
    print(f"  {s['shown']:,} shown the survey, {s['answered']:,} answered ({pct(s['response_rate'])}); "
          f"{pct(s['response_by_days']['1'])} of players with 1 day in week one, "
          f"{pct(s['response_by_days']['7'])} with 7")
    for key, label, f in (("rating", "enjoyment, 1 to 5", "{:.2f}"), ("too_hard", "saying too hard", "{:.1%}")):
        v = s[key]
        print(f"  {label}: truth {f.format(v['truth'])}, survey {f.format(v['raw'])}, "
              f"weighted {f.format(v['weighted'])}, doubly robust {f.format(v['doubly_robust'])}")
    for k, v in r["links"]["by_difficulty_answer"].items():
        print(f"  said {k}: won {pct(v['week_one_win_rate'])} in week one; within 14 days "
              f"{pct(v['quit_from_frustration'])} quit from frustration, {pct(v['quit_from_boredom'])} from boredom")
    for lvl, v in r["dropoff"]["levels"].items():
        print(f"  level {lvl:>2}: {pct(v['drop'])} of those who reached it quit there, win rate "
              f"{pct(v['win_rate'])}, last attempt lost {pct(v['last_attempt_lost'])}; truly "
              f"{pct(v['frustration'])} frustrated, {pct(v['no_game_reason'])} no game reason")


# Chapter 27: a year of simulated installs, LTV models from their first week,
# and each prediction graded against the true year.
def ch27(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} Gem Garden installs for a year each and running the "
          "LTV walkthrough, a few minutes...", flush=True)
    check(run(PY, "code/ch27/ltv.py", "--installs", str(n), "--out", "ltv_try.json"))
    r = json.loads((OUT / "ch27" / "ltv_try.json").read_text())
    b = r["bias"]
    print(f"  true LTV ${r['true_ltv_d365']:.3f} a device by day 365, ${r['true_ltv_d30']:.3f} by day 30")
    print(f"  day-30 bias: single stage {r['bias_d30']['single']:+.1%}, two stage {r['bias_d30']['two']:+.1%}; "
          f"spend AUC {r['clf_auc']}")
    print(f"  day-365 bias: BG/NBD {b['btyd']:+.0%}, two stage with the power curve {b['power']:+.0%}, "
          f"with plateau curves by campaign {b['two']:+.0%}")
    print(f"  scale-or-cut calls right on {r['roas_decisions_agree']} of {r['campaigns']} campaigns")
    print("The whole result is in out/try/ch27/ltv_try.json.")


# Chapter 28: Chapter 27's installs, iOS postbacks, a geo holdout, and yield
# curves for splitting a budget, graded against the truth.
def ch28(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} Gem Garden installs, fitting the LTV model, then postbacks, a geo test, "
          "and yield curves, a few minutes...", flush=True)
    check(run(PY, "code/ch27/ltv.py", "--installs", str(n), "--out", "ltv_try.json"))
    check(run(PY, "code/ch28/ua.py", "--installs", str(n), "--ltv", "ltv_try.json", "--out", "ua_try.json"))
    r = json.loads((OUT / "ch28" / "ua_try.json").read_text())
    m, inc, y = r["measurement"], r["incrementality"], r["yield"]
    lv = m["rev_exp"]["levels"]
    nets = len(m["truth"])
    print(f"  iOS postbacks for {m['ios_installs']:,} installs, {m['opt_in']:.0%} opted in to tracking: "
          f"{m['share_true_spenders_by_d2']:.0%} of eventual spenders paid in the {m['window_days']}-day window; "
          + ", ".join(f"{share:.0%} {level}" for level, share in lv.items()) + " values")
    print(f"  each way of valuing a campaign, against true LTV ({nets} campaigns, "
          f"{m['true_calls_profitable']} truly profitable):")
    names = {"opted_in_only": "opted-in players only", "rev_linear": "two-day revenue, $1 steps",
             "rev_exp": "two-day revenue, exponential", "rev_exp_cal": "  + calibrated on opted-in",
             "pltv_exp": "predicted LTV, exponential", "pltv_exp_cal": "  + calibrated on opted-in"}
    for k, label in names.items():
        g = m[k]
        print(f"    {label:32s} mean error {g['mean_abs_err']:.0%}, calls right {g['calls_right']} of {nets}")
    print(f"  geo holdout tests, incremental ROAS (truth, then {inc['designs']['short']['weeks']} weeks with "
          f"{inc['designs']['short']['holdout']:.0%} held out, then {inc['designs']['long']['weeks']} weeks with "
          f"{inc['designs']['long']['holdout']:.0%}):")
    for net, v in inc.items():
        if net == "designs":
            continue
        s, l = v["short"], v["long"]
        print(f"    {net:7s} attributed {v['roas_attributed']:.2f}, true {v['roas_incremental']:.2f}; "
              f"short {s['estimate']:.2f} ({s['ci'][0]:+.2f} to {s['ci'][1]:+.2f}), "
              f"long {l['estimate']:.2f} ({l['ci'][0]:+.2f} to {l['ci'][1]:+.2f})")
    print(f"  yield curves from {y['weeks']} weeks of spend: {y['viable']} of {len(y['nets'])} networks get a "
          f"usable fit; weekly profit at today's spend {y['profit']['current']:+,.2f}, "
          f"at the best split {y['profit']['best']:+,.2f}")



# Chapter 29: a weekend sale and a discount club on the simulator, with what
# a studio would measure graded against each player's run without them.
def ch29(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Simulating {n:,} Gem Garden installs four ways (no sales, a sale every weekend, with and "
          "without players who wait, and one weekend in four), then a discount club, about two minutes...",
          flush=True)
    check(run(PY, "code/ch29/liveops.py", "--installs", str(n), "--out", "liveops_try.json"))
    r = json.loads((OUT / "ch29" / "liveops_try.json").read_text())
    w, c = r["sales"]["weekly"], r["club"]
    print(f"  weekend sale: the dashboard credits ${w['dashboard_incremental']:,.0f}, it really added "
          f"${w['true_incremental']:,.0f} ({w['true_change']:+.1%})")
    print(f"  without players who wait, it adds ${r['sales']['weekly_no_wait']['true_incremental']:,.0f}")
    print(f"  discount club, {c['members']:,} members: true change {c['true_lift']:+.0%}; members against "
          f"non-members {c['naive']:+.0%}, before and after {c['pre_post']:+.0%}, LTV baseline {c['ltv']:+.0%}")
    print("The whole result is in out/try/ch29/liveops_try.json.")

# Chapter 30: red alerts, scored against the incident log.
def ch30(a) -> None:
    n = a.installs if a.installs != 5000 else 30000
    print(f"Simulating {n:,} Gem Garden installs through a quiet quarter and a quarter with four incidents "
          "(a crash, an outage, a misconfigured sale, and a tracking bug), then scoring four detectors, "
          "under a minute...", flush=True)
    check(run(PY, "code/ch30/redalerts.py", "--installs", str(n), "--out", "redalerts_try.json"))
    r = json.loads((OUT / "ch30" / "redalerts_try.json").read_text())
    for name, v in r["detectors"].items():
        caught = ", ".join(f"{k} {'in %.0fh' % x['hours'] if x['caught'] else 'missed'}"
                           for k, x in v["incidents"].items())
        print(f"  {name}: {caught}; {v['false_alarms']} false alarms")
    L = r["ltv"]
    print(f"  LTV model on the lake: {L['min_ratio'] - 1:+.0%} at worst; low until day {L['last_low_day']}, "
          f"or day {L['last_low_day_quarantined']} with the broken days quarantined")
    print("The whole result is in out/try/ch30/redalerts_try.json.")


# The epilogue: the 15 new levels checked and tuned again from their drafts.
def epilogue(a) -> None:
    print("Checking and tuning the epilogue's 15 levels from their drafts with the playtesting bots, "
          "about eight minutes (the shipped levels in engine/levels/epilogue/ are left as they are)...", flush=True)
    check(run(PY, "code/epilogue/levels.py", "--no-ship", "--out", "levels_try.json"))
    r = json.loads((OUT / "epilogue" / "levels_try.json").read_text())
    for k in sorted(r["levels"], key=int):
        v = r["levels"][k]
        print(f"  {k} {v['name']}: " + (f"{v['limit']} moves, the bot wins {v['bot_win']:.0%}" if v["stage"] == "passed"
                                        else f"{v['stage']}: {v['reason']}"))
    print(f"  {r['passed']} of {len(r['levels'])} passed. The whole result is in out/try/epilogue/levels_try.json.")


# Chapter 31: one event traced from the code that logs it to the metrics that read it.
def ch31(a) -> None:
    lake = ROOT / "lake_ch31"
    if not (lake / "bronze" / "daily_reward_claimed").exists():
        simulate(5000, "lake_ch31", "--daily-reward-day", "20")
    if not (lake / "silver").exists():
        print("Building silver and gold...", flush=True)
        check(run(PY, "code/ch08/pipeline.py", "lake_ch31"))
    p = run(PY, "code/ch31/trace.py", "lake_ch31", *a.events)
    check(p)
    print("  " + p.stdout.strip().replace("\n", "\n  "))

# Chapter 19: fitting the simulator's players to a hidden population.
def ch19(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Fitting the simulator to a hidden population of {n:,} installs with 36 small runs, then "
          "the payer, creative, and booster tests (about two minutes)...", flush=True)
    check(run(PY, "code/ch19/calibrate.py", "--installs", str(n), "--fit-installs", "2000", "--design", "24",
              "--out", "calibrate_try.json"))
    r = json.loads((OUT / "ch19" / "calibrate_try.json").read_text())
    print(f"  typical gap from the real telemetry, in standard errors: default {r['z_default']:.1f}, "
          f"calibrated {r['z_calibrated']:.1f}")
    for p in r["params"]:
        print(f"  {p['name']:<17} default {p['default']:7.3f}   fit {p['fit']:7.3f} (±{p['se']:.3f})   "
              f"real {p['real']:7.3f}")
    s = r["shift"]
    print(f"  new creative: predicted {pct(s['predicted_new'])} pay, actual {pct(s['actual_new'])}; "
          f"earlier campaigns {pct(s['predicted_old'])} against {pct(s['actual_old'])}")
    b = r["booster"]
    print(f"  start booster, days played: default {b['default']['active_days']:+.2f}, calibrated "
          f"{b['calibrated']['active_days']:+.2f}, real {b['real']['active_days']:+.2f}")


# Chapter 20: the sweet spot from telemetry and from an experiment, then
# tuning levels 1 to 10 to a target win rate and a dynamic difficulty rule.
def ch20(a) -> None:
    n = a.installs if a.installs != 5000 else 10000
    print(f"Tuning Gem Garden's difficulty on {n:,} installs: the observed curve, a five-group "
          f"experiment on move limits, levels 1 to 10 tuned to {a.target:.0%}, and a rule for stuck "
          "players (a few minutes)...", flush=True)
    cal = OUT / "ch19" / "calibrate.json"
    if not cal.exists():
        cal = OUT / "ch19" / "calibrate_try.json"
    if not cal.exists():
        print("  Chapter 20 tunes with Chapter 19's calibrated simulator; running try 19 first...", flush=True)
        ch19(a)
    check(run(PY, "code/ch20/tuning.py", "--installs", str(n), "--games", "30", "--target", str(a.target),
              "--calibrated", str(cal), "--out", "tuning_try.json"))
    r = json.loads((OUT / "ch20" / "tuning_try.json").read_text())
    print("  live game, week-5 retention by first-week win rate (skill rises left to right):")
    print("   " + "   ".join(f"{b['bin']}: {pct(b['week5'])}" for b in r["observed"]["bins"]))
    print("  experiment, moves added to every level:")
    for g in r["experiment"]:
        print(f"   {g['offset']:+d}: win {pct(g['week1_win_rate'])}, week 5 {pct(g['week5'])}, "
              f"{g['active_days_30']:.2f} days, ${g['revenue_30']:.2f}, frustration {pct(g['quit_frustration'])}, "
              f"boredom {pct(g['quit_boredom'])}")
    t = r["tuning"]
    print("  levels 1 to 10, moves added: " + ", ".join(f"{k}: {v:+d}" for k, v in t["extra"].items()))
    for key, label in (("predicted_change", "calibrated simulator"), ("predicted_change_real_boredom",
                                                                     "with real boredom"),
                       ("real_change", "real players")):
        c = t[key]
        print(f"   {label:<21} days {c['active_days_30']:+.2f}, week 5 {100 * c['week5']:+.1f} points, "
              f"revenue {c['revenue_30']:+.3f}, boredom quits {100 * c['quit_boredom']:+.1f} points")
    d = r["dda"]
    print(f"  3 more moves after 3 losses: {pct(d['attempts_helped'])} of attempts; days "
          f"{d['change']['active_days_30']:+.2f}, revenue {d['change']['revenue_30']:+.3f}")


# Chapter 21: the bot ladder on the shipped levels and the islands, each
# bot's win rates, and how well it ranks levels like the typical player.
def ch21(a) -> None:
    print("Playing every bot but search on Gem Garden's 50 shipped levels and 40 islands, "
          "4 games a level (a few minutes)...", flush=True)
    check(run(PY, "code/ch21/bots.py", "--games", "4", "--no-search", "--sample-tries", "40",
              "--out", "bots_try.json"))
    r = json.loads((OUT / "ch21" / "bots_try.json").read_text())
    S, K = r["summary"], r["ranking"]
    print(f"  {'bot':<26}{'shipped win':>12}{'island win':>12}{'rank, shipped':>15}{'rank, islands':>15}")
    for bot, label in r["bots"].items():
        k = K.get(bot, {})
        rb = f"{k['spearman_moves_base']:.2f}" if "spearman_moves_base" in k else "-"
        ri = f"{k['spearman_moves_island']:.2f}" if "spearman_moves_island" in k else "-"
        print(f"  {label:<26}{pct(S[bot]['base']['win_at_limit']):>12}"
              f"{pct(S[bot]['island']['win_at_limit']):>12}{rb:>15}{ri:>15}")
    print("  (rank: Spearman correlation with the typical player's moves needed, by level)")


# Chapter 22: how human do the bots play? Move matching and setup moves
# against the playtest replays in playtest/ch22/, or stand-in replays.
def ch22(a) -> None:
    print("Comparing the bots with the playtest replays in playtest/ch22/ "
          "(stand-in replays if there are none), a few minutes...", flush=True)
    check(run(PY, "code/ch22/humanlike.py", "--bot-seeds", "1", "--out", "humanlike_try.json"))
    r = json.loads((OUT / "ch22" / "humanlike_try.json").read_text())
    who = "stand-in player" if r["standin"] else "person"
    print(f"  {r['games']} games, {r['positions']:,} positions; the {who}'s moves matched by:")
    for k, v in r["match"].items():
        t3 = f", top 3 {pct(v['top3'])}" if v.get("top3") is not None else ""
        print(f"    {k:<12} top 1 {pct(v['top1'])}{t3}")
    g = r["groups"]["islands"]
    print(f"  setup moves a game on the islands: {who} {g['person_setup']:.1f}, greedy {g['greedy_setup']:.1f}, "
          f"greedy + planner {g['planner_setup']:.1f}")


# Chapter 23: the design loop against the "Generate level" button, on a
# few new levels after level 50
def ch23(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Generating levels {a.levels} two ways and playing them with {n:,} hidden installs, "
          "a few minutes...", flush=True)
    cal = OUT / "ch19" / "calibrate.json"
    if not cal.exists():
        cal = OUT / "ch19" / "calibrate_try.json"
    if not cal.exists():
        print("  Chapter 23 plays its levels with Chapter 19's calibrated players; running try 19 first...", flush=True)
        ch19(a)
    check(run(PY, "code/ch23/design_loop.py", "--levels", a.levels, "--installs", str(n), "--calibrated", str(cal),
              "--pop", "20", "--gens", "4", "--curve-games", "20", "--final-games", "40",
              "--out", "design_loop_try.json"))
    r = json.loads((OUT / "ch23" / "design_loop_try.json").read_text())
    f = r["funnel"]
    print(f"  the loop generated {f['generated']:,} candidates, {f['generated'] - f['broke_rules']:,} passed "
          f"the rules, {f['to_simulator']} reached the simulator; {sum(r['passed'].values())} of "
          f"{len(r['levels'])} levels passed the quality check")
    print("  level  target  loop (limit)  button (limit)   win rates on the hidden players")
    for l in r["levels"]:
        k = str(l)
        print(f"  {l:>5}  {pct(r['targets'][k]):>6}  {pct(r['rates']['loop'][k]):>5} ({r['loop'][k]['limit']})"
              f"     {pct(r['rates']['button'][k]):>5} ({r['button'][k]['limit']})")
    m = r["mae"]
    print(f"  average miss from the target: loop {pct(m['loop_real'])}, button {pct(m['button_real'])}")


# Chapter 24: Gem Garden's economy on the hidden players: the server's
# life clock, coin hoarding, grinding, one currency against two, the
# out-of-moves offer with Chapter 20's experiment, and a rewarded ad.
def ch24(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Running Gem Garden's economy experiments on {n:,} hidden installs, about five minutes...",
          flush=True)
    check(run(PY, "code/ch24/economy.py", "--installs", str(n), "--out", "economy_try.json"))
    r = json.loads((OUT / "ch24" / "economy_try.json").read_text())

    def line(label, s):
        print(f"  {label:<32} revenue ${s['revenue_30']:.2f}, payers {pct(s['payers_30'])}, "
              f"week 5 {pct(s['week5'])}")
    line("as built (lives back at sessions)", r["as_built"])
    line("lives on the server's clock", r["server"])
    c = r["coins"]
    print("  median coins, still playing in week 4: "
          + ", ".join(f"day {d} {c[d]['median']:,.0f}" for d in sorted(c, key=int))
          + f"; nonpayers short of a refill on day 28: {pct(r['hoard']['nonpayer_dry'])}")
    for g in r["grind"]:
        line(f"grinding, {g['coins']} coins a replay win", g)
    for p in r["prices"]:
        line(f"{'one currency' if p['regen'] == 'none' else 'two currencies'}, refill {p['refill_coins']:,}", p)
    o = r["offer"]
    line("out-of-moves offer", o)
    print(f"   offers taken {pct(o['extra_moves']['take_rate'])} of the time, won {pct(o['extra_moves']['won'])}")
    for s in r["offer_sensitivity"]:
        line(f"   offer, pack setting {s['pack_shift']:+g}", s)
    print("  Chapter 20's experiment, moves added: revenue without / with the offer")
    X = {(e["offer"], e["offset"]): e for e in r["experiment"]}
    for d in sorted({e["offset"] for e in r["experiment"]}):
        print(f"   {d:+d}: ${X[('without', d)]['revenue_30']:.2f} / ${X[('with', d)]['revenue_30']:.2f}, "
              f"week 5 {pct(X[('without', d)]['week5'])} / {pct(X[('with', d)]['week5'])}")
    ad = r["ad"]
    print(f"  rewarded ad: {ad['ads_30']:.2f} views a player, ad revenue ${ad['ad_revenue_30']:.4f}, "
          f"purchases {ad['change']['revenue_30']:+.3f}")


# Chapter 25: buy or build a first-purchase model, then target a personal
# discount over three quarters (a purchase model, a random sample, an uplift
# model), graded against the truth.
def ch25(a) -> None:
    n = a.installs if a.installs != 5000 else 100000
    print(f"Running Gem Garden's offer targeting on {n:,} hidden installs, several minutes...", flush=True)
    check(run(PY, "code/ch25/propensity.py", "--installs", str(n), "--out", "propensity_try.json"))
    r = json.loads((OUT / "ch25" / "propensity_try.json").read_text())
    f = r["first_purchase"]
    print(f"  first purchase, mean AUC over the backtest: vendor {f['vendor_auc']:.3f}, in house {f['in_house_auc']:.3f}")
    p = r["payers"]
    print(f"  payers {p['n']:,}; offer to everyone ${p['uplift_all']:+.3f} a payer (se {p['uplift_all_se']:.3f})")
    q1, q2 = r["quarter1"], r["quarter2"]
    print(f"  quarter one, purchase model with a holdout: estimate ${q1['estimate']:+.2f} "
          f"(se {q1['estimate_se']:.2f}), truth ${q1['true']:+.2f}")
    print(f"  quarter two, random sample: estimate ${q2['estimate']:+.2f} (se {q2['estimate_se']:.2f}), "
          f"truth ${q2['true']:+.2f}")
    for k in ("everyone", "random", "least_likely", "most_likely", "two_stage", "uplift_model", "response"):
        x = r["quarter3"][k]
        print(f"  quarter three, {k:13s} {x['n']:6,} payers, ${x['per_targeted']:+.3f} a targeted payer "
              f"(se {x['per_targeted_se']:.3f}), sure things {pct(x['sure_things'])}")
    c = r["quarter3"]["curve"][-1]
    print(f"  uplift model refit on {r['draws']} random halves: mean ${c['uplift_mean']:+.3f} "
          f"(${c['uplift_min']:+.3f} to ${c['uplift_max']:+.3f}); response model ${c['response_mean']:+.3f}")



# Chapter 26: a store of player-made decorations, three recommenders,
# offline recall, and a live test against a store with no recommendations.
def ch26(a) -> None:
    n = a.installs if a.installs != 5000 else 20000
    print(f"Running Gem Garden's decoration store on {n:,} hidden installs, about two minutes...", flush=True)
    check(run(PY, "code/ch26/recs.py", "--installs", str(n), "--out", "recs_try.json"))
    r = json.loads((OUT / "ch26" / "recs_try.json").read_text())
    t = r["train"]
    print(f"  eight logged weeks: {t['purchases']:,} purchases of {t['items_sold']:,} decorations "
          f"(top 1% of decorations: {pct(t['top1pct_items_share'])} of purchases)")
    for k, name in (("top", "top sellers"), ("cf", "collaborative filtering"), ("tower", "two-tower")):
        o = r["offline"][k]
        print(f"  offline, {name:24s} top 4 {pct(o['at_4'])}, top 20 {pct(o['at_20'])}, "
              f"taste fit of top 4 {r['offline_fit4'][k]:.2f}")
    for k, name in (("top", "top sellers"), ("cf", "collaborative filtering"), ("tower", "two-tower"),
                    ("tower_rank", "two-tower, ranked")):
        x = r["online"][k]
        print(f"  live, {name:24s} {x['inc_purchases']:+7,.0f} purchases, ${x['inc_revenue_per_visitor']:+.3f} "
              f"a visitor (se {x['inc_revenue_se']:.3f})")

CHAPTERS = {1: ch01, 2: ch02, 3: ch03, 4: ch04, 5: ch05, 6: ch06, 7: ch07, 8: ch08, 9: ch09, 10: ch10, 11: ch11, 12: ch12, 13: ch13,
            14: ch14, 15: ch15, 16: ch16, 17: ch17, 18: ch18, 19: ch19, 20: ch20, 21: ch21, 22: ch22, 23: ch23, 24: ch24, 25: ch25, 26: ch26,
            27: ch27, 28: ch28, 29: ch29, 30: ch30, 31: ch31, "epilogue": epilogue}


def check_engine_build() -> None:
    """Stop with one clear line if the image's match3 package is older than engine/."""
    built = pathlib.Path(os.environ.get("VIRTUAL_ENV", "/venv")) / "engine.fingerprint"
    if not built.parent.exists():
        return  # not in the tools image, so the package was built some other way
    sys.path.insert(0, str(ROOT / "tools"))
    from engine_fingerprint import fingerprint
    if built.exists() and built.read_text().strip() == fingerprint(ROOT / "engine"):
        return
    print("The tools image was built from an older version of engine/ than the one in this folder.\n"
          "Rebuild it, which takes a few minutes, and run this again:\n"
          "  docker compose build try")
    sys.exit(1)


def check_sim_lock() -> None:
    """Say so, once, if the simulator isn't the version the book's numbers came from."""
    sys.path.insert(0, str(ROOT))
    from sim.gemsim import lock
    if not lock.LOCK.exists():
        return
    diff = lock.changed()
    if diff:
        print(f"Note: the simulator differs from version {lock.locked()['sim_version']}, the one the book's "
              f"numbers come from ({', '.join(diff)} changed), so results may not match the book's.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Run a chapter's Try it exercise.")
    ap.add_argument("chapter", type=lambda x: int(x) if x.isdigit() else x,
                    choices=sorted(CHAPTERS, key=str), metavar="CHAPTER", help="a chapter number, or epilogue")
    ap.add_argument("--events", nargs="*", default=[],
                    help="Chapter 31: events to trace (default level_end and daily_reward_claimed)")
    ap.add_argument("--installs", type=int, default=5000,
                    help="installs to simulate (Chapter 4, and 12, 13, 14, 23, and 24 where the default is 20,000, and 25 where it is 100,000) or people (Chapters 6 and 10); default 5,000")
    ap.add_argument("--target", type=float, default=0.8,
                    help="Chapter 20: the win rate to tune levels 1 to 10 to (default 0.8)")
    ap.add_argument("--identity-scale", type=float, default=1.0,
                    help="Chapter 6: multiply the reinstall, browser, and storage-reset rates")
    ap.add_argument("--levels", default="51-53",
                    help="Chapter 23: the new levels to generate, such as 51-55 (default 51-53)")
    ap.add_argument("--level", type=int, default=2, help="Chapter 2: the level to show and play (default 2)")
    ap.add_argument("--break", dest="broken", action="store_true",
                    help="Chapter 5: break a few events and run the validator on them")
    ap.add_argument("--players", type=int, default=1000,
                    help="Chapter 7: players to replay through the server, all payers included (default 1,000)")
    ap.add_argument("--flood", action="store_true",
                    help="Chapter 7: also send a runaway client's flood of heartbeats and bad events")
    ap.add_argument("--offline", type=float, default=None,
                    help="Chapter 8: the share of sessions played offline and sent late (default 0.04)")
    ap.add_argument("--as-of", default=None,
                    help="Chapter 9: the dashboard's date, such as 2026-01-20 (default: the last day of installs)")
    ap.add_argument("--stale-levels", type=int, default=None,
                    help="Chapter 10: also check against a level dictionary from an older build with this many levels")
    ap.add_argument("--replay-days", type=int, default=3,
                    help="Chapter 11: days to add one at a time as incremental dbt runs (default 3)")
    ap.add_argument("--window-days", type=int, default=3,
                    help="Chapter 11: how many days back each incremental run reads (default 3)")
    a = ap.parse_args()
    check_engine_build()
    check_sim_lock()
    t = time.time()
    CHAPTERS[a.chapter](a)
    print(f"Done in {time.time() - t:.0f} s.")


if __name__ == "__main__":
    main()

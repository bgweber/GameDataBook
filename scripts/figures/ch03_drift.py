"""Figure 3.2: how fast a rule difference shows up in replays.

Builds three copies of the engine, each with one rule changed, plays the
same random-bot games in the reference engine and in each copy, and records
the first move at which their state hashes differ. Needs cargo.

    python scripts/figures/ch03_drift.py            # about a minute
"""
import pathlib
import shutil
import subprocess
import tempfile

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]
ENGINE = ROOT / "engine"
OUT = ROOT / "assets"
GAMES_PER_LEVEL = 2000

# One rule change per variant: (name, old text, new text) in core/src/game.rs.
VARIANTS = {
    "refill": ("            for r in (0..self.rows).rev() {\n                let i = self.idx(r, c);\n"
               "                if self.cells[i].playable && self.cells[i].tile.is_none() {",
               "            for r in 0..self.rows {\n                let i = self.idx(r, c);\n"
               "                if self.cells[i].playable && self.cells[i].tile.is_none() {"),
    "propeller": ("        let k = self.rng.below(candidates.len() as u32) as usize;\n        Some(candidates[k])",
                  "        Some(candidates[0])"),
    "rainbow": ("counts.iter().position(|&n| n == best)", "counts.iter().rposition(|&n| n == best)"),
}

RUNNER = r'''
macro_rules! drift {
    ($m:ident, $label:expr, $levels:expr, $n:expr, $out:expr) => {{
        for (name, text) in $levels.iter() {
            let lv_ref = match3_core::Level::from_json(text).unwrap();
            let lv_var = $m::Level::from_json(text).unwrap();
            for seed in 0..$n {
                let mut a = match3_core::Game::new(lv_ref.clone(), seed).unwrap();
                let mut b = $m::Game::new(lv_var.clone(), seed).unwrap();
                let mut pick = match3_core::Pcg32::new(seed, 1);
                let mut diverge: i64 = if a.state_hash() == b.state_hash() { -1 } else { 0 };
                let mut k = 0i64;
                while a.status == match3_core::Status::InProgress {
                    let swaps = a.legal_swaps();
                    let mv = swaps[pick.below(swaps.len() as u32) as usize];
                    a.step(&mv).unwrap();
                    k += 1;
                    if diverge < 0 {
                        let mv2: $m::Move = serde_json::from_value(serde_json::to_value(&mv).unwrap()).unwrap();
                        let ok = b.status == $m::Status::InProgress && b.step(&mv2).is_ok();
                        if !ok || a.state_hash() != b.state_hash() { diverge = k; }
                    }
                }
                $out.push(format!("{},{},{},{},{}", $label, name, seed, k, diverge));
            }
        }
    }};
}
fn main() {
    let dir = std::env::args().nth(1).unwrap();
    let out_path = std::env::args().nth(2).unwrap();
    let n: u64 = std::env::args().nth(3).unwrap().parse().unwrap();
    let levels: Vec<(String, String)> = ["level_001.json", "level_002.json", "level_003.json"].iter()
        .map(|f| (f.to_string(), std::fs::read_to_string(format!("{dir}/{f}")).unwrap())).collect();
    let mut out = vec!["variant,level,seed,moves,diverge_at".to_string()];
    drift!(refill, "refill", levels, n, out);
    drift!(propeller, "propeller", levels, n, out);
    drift!(rainbow, "rainbow", levels, n, out);
    std::fs::write(out_path, out.join("\n") + "\n").unwrap();
}
'''


def build_and_run(work: pathlib.Path) -> pd.DataFrame:
    for name, (old, new) in VARIANTS.items():
        shutil.copytree(ENGINE / "core" / "src", work / name / "src")
        src = work / name / "src" / "game.rs"
        text = src.read_text()
        assert text.count(old) == 1, f"{name}: rule text not found; update VARIANTS"
        src.write_text(text.replace(old, new))
        (work / name / "Cargo.toml").write_text(
            f'[package]\nname = "{name}"\nversion = "0.1.0"\nedition = "2021"\n\n'
            '[dependencies]\nserde = { version = "1", features = ["derive"] }\nserde_json = "1"\n')
    (work / "run" / "src").mkdir(parents=True)
    (work / "run" / "src" / "main.rs").write_text(RUNNER)
    deps = "".join(f'{n} = {{ path = "../{n}" }}\n' for n in VARIANTS)
    (work / "run" / "Cargo.toml").write_text(
        '[package]\nname = "run"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\n'
        f'match3-core = {{ path = "{ENGINE / "core"}" }}\n{deps}serde_json = "1"\n')
    (work / "Cargo.toml").write_text(
        '[workspace]\nmembers = ["run", ' + ", ".join(f'"{n}"' for n in VARIANTS) + ']\nresolver = "2"\n')
    shutil.copy(ENGINE / "Cargo.lock", work / "Cargo.lock")
    csv = work / "drift.csv"
    subprocess.run(["cargo", "run", "--release", "-q", "-p", "run", "--",
                    str(ENGINE / "levels"), str(csv), str(GAMES_PER_LEVEL)], cwd=work, check=True)
    return pd.read_csv(csv)


def plot(d: pd.DataFrame) -> None:
    BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
    INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
        "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    labels = {"refill": ("Refill order reversed", ORANGE),
              "propeller": ("Propeller ties: no random draw", BLUE),
              "rainbow": ("Rainbow ties: highest color", AQUA)}
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 3.5), dpi=200,
                               gridspec_kw={"width_ratios": [1.1, 1], "wspace": 0.5})
    max_k = 25
    ks = np.arange(0, max_k + 1)
    sync_share = {}
    for v, (lab, col) in labels.items():
        g = d[d.variant == v]
        div = g.diverge_at.replace(-1, 10**6).to_numpy()
        share = [(div > k).mean() * 100 for k in ks]
        a.step(ks, share, where="post", color=col, lw=2.2)
        sync_share[v] = (g.diverge_at < 0).mean()
        y_end = share[-1]
        a.text(max_k + 0.5, y_end + (5 if v == "propeller" else 0), f"{y_end:.0f}%", color=INK, fontsize=9.5, va="center")
    a.set_xlim(0, max_k); a.set_ylim(-3, 105)
    a.set_xlabel("Moves into the game"); a.set_ylabel("Games still in sync (%)")
    a.grid(axis="y", color=GRID); a.set_axisbelow(True)
    a.set_title("A  When it shows up", loc="left", fontsize=11.5, color=INK, fontweight="bold")

    n = np.logspace(0, 3, 200)
    for v, (lab, col) in labels.items():
        b.plot(n, (1 - sync_share[v] ** n) * 100, color=col, lw=2.2)
    b.set_xscale("log"); b.set_xlim(1, 1000); b.set_ylim(-3, 105)
    b.set_xticks([1, 3, 10, 30, 100, 1000], ["1", "3", "10", "30", "100", "1,000"])
    b.set_xlabel("Golden replays in the test suite"); b.set_ylabel("Chance a test fails (%)")
    b.grid(axis="y", color=GRID); b.set_axisbelow(True)
    b.axvline(3, color=INK2, lw=0.8, ls=":")
    b.text(3.3, 45, "Gem Garden\nhas 3", fontsize=9, color=INK2)
    b.set_title("B  Whether tests catch it", loc="left", fontsize=11.5, color=INK, fontweight="bold")

    handles = [plt.Line2D([], [], color=c, lw=2.2) for _, c in labels.values()]
    fig.legend(handles, [l for l, _ in labels.values()], loc="lower center", ncol=3,
               fontsize=9, frameon=False, bbox_to_anchor=(0.5, -0.01))
    fig.subplots_adjust(left=0.11, right=0.96, top=0.88, bottom=0.27)
    fig.savefig(OUT / "replay-drift.png"); fig.savefig(OUT / "replay-drift.svg")
    for v in labels:
        g = d[d.variant == v]
        print(v, f"in sync at end {sync_share[v]:.1%}",
              f"median first diverging move {g[g.diverge_at > 0].diverge_at.median():.0f}",
              f"caught by 3 replays {1 - sync_share[v] ** 3:.0%}, by 100 {1 - sync_share[v] ** 100:.0%}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        plot(build_and_run(pathlib.Path(tmp)))

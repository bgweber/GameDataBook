//! Looks for gems missing after a move: an empty, open cell with a clear path
//! up to the top of its column (no obstacle or vines above it) should
//! always be refilled. cargo run --release --example gap_check [games]
use match3_core::*;

fn main() {
    let dir = format!("{}/../levels", env!("CARGO_MANIFEST_DIR"));
    let mut names: Vec<String> = std::fs::read_dir(&dir).unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.ends_with(".json")).collect();
    names.sort();
    let n: u64 = std::env::args().nth(1).and_then(|a| a.parse().ok()).unwrap_or(200);
    for name in &names {
        let level = Level::from_json(&std::fs::read_to_string(format!("{dir}/{name}")).unwrap()).unwrap();
        let mut bad = 0;
        for seed in 0..n {
            let mut g = Game::new(level.clone(), seed).unwrap();
            let mut pick = Pcg32::new(seed, 1);
            while g.status == Status::InProgress {
                let moves = g.legal_moves();
                let mv = moves[pick.below(moves.len() as u32) as usize];
                let ev = g.step(&mv).unwrap();
                let v = g.view();
                let b = v["board"].as_array().unwrap();
                for c in 0..b[0].as_array().unwrap().len() {
                    let mut clear = true;
                    for r in 0..b.len() {
                        let cell = &b[r][c];
                        if !cell["playable"].as_bool().unwrap() { continue; }
                        if !cell["blocker"].is_null() || cell["vines"].as_bool().unwrap() { clear = false; continue; }
                        if cell["tile"].is_null() && clear {
                            if bad < 3 {
                                println!("{name} seed {seed} move {} {:?}: empty ({r},{c})", g.moves_made, mv);
                                let kinds: std::collections::BTreeSet<String> = ev.iter().map(|e| format!("{:?}", e).split([' ', '{', '(']).next().unwrap().to_string()).collect();
                                println!("   events: {:?}", kinds);
                            }
                            bad += 1;
                        }
                    }
                }
            }
        }
        println!("{name}: {bad} gaps");
    }
}

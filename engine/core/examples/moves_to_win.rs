//! For each level, how many moves a random bot needs to meet the goals, with
//! no move limit. A level's move limit sets the bot's win rate: the share of
//! games won within that many moves. Used to set play-test move limits.
//! cargo run --release --example moves_to_win [games per level]
use match3_core::*;

fn main() {
    let dir = format!("{}/../levels", env!("CARGO_MANIFEST_DIR"));
    let mut names: Vec<String> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.ends_with(".json"))
        .collect();
    names.sort();
    let n: u64 = std::env::args().nth(1).and_then(|a| a.parse().ok()).unwrap_or(1000);
    println!("level           limit  bot-win   moves for 50% / 75% / 90% of bot wins");
    for name in &names {
        let mut level =
            Level::from_json(&std::fs::read_to_string(format!("{dir}/{name}")).unwrap()).unwrap();
        let limit = level.moves;
        level.moves = 200;
        let mut need: Vec<u32> = Vec::new();
        for seed in 0..n {
            let mut g = Game::new(level.clone(), seed).unwrap();
            let mut pick = Pcg32::new(seed, 1);
            while g.status == Status::InProgress {
                let swaps = g.legal_swaps();
                let mv = swaps[pick.below(swaps.len() as u32) as usize];
                g.step(&mv).unwrap();
            }
            need.push(if g.status == Status::Won { g.moves_made } else { u32::MAX });
        }
        need.sort();
        let q = |p: f64| need[((n as f64 * p) as usize).min(need.len() - 1)];
        let win = need.iter().filter(|&&m| m <= limit).count() as f64 / n as f64;
        println!("{name}  {limit:>5}  {:>6.1}%   {:>3} / {:>3} / {:>3}", 100.0 * win, q(0.5), q(0.75), q(0.9));
    }
}

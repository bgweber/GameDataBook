//! For every level file in a folder, how many moves a random bot needs to
//! win, over many games with no real move limit. Prints one JSON line per
//! level: {"file": ..., "need": [sorted moves; 9999 = no win within 200]}.
//! `engine/levels/make_levels.py` uses it to set each level's move limit from
//! a target bot win rate.
//!     cargo run --release --example level_stats -- <folder> [games]
use match3_core::*;
use std::sync::{Arc, Mutex};

const CAP: u32 = 200;

fn need_for(level: &Level, games: u64) -> Vec<u32> {
    let mut lv = level.clone();
    lv.moves = CAP;
    let mut need: Vec<u32> = (0..games)
        .map(|seed| {
            let mut g = Game::new(lv.clone(), seed).unwrap();
            let mut pick = Pcg32::new(seed, 1);
            while g.status == Status::InProgress {
                // Swaps when there are any; otherwise a power-up tap or a hammer.
                let mut moves = g.legal_swaps();
                if moves.is_empty() {
                    moves = g.legal_moves();
                }
                if moves.is_empty() {
                    break;
                }
                let mv = moves[pick.below(moves.len() as u32) as usize];
                g.step(&mv).unwrap();
            }
            if g.status == Status::Won {
                g.moves_made
            } else {
                9999
            }
        })
        .collect();
    need.sort();
    need
}

fn main() {
    let dir = std::env::args().nth(1).expect("usage: level_stats <folder> [games]");
    let games: u64 = std::env::args().nth(2).and_then(|a| a.parse().ok()).unwrap_or(200);
    let mut names: Vec<String> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.starts_with("level_") && n.ends_with(".json"))
        .collect();
    names.sort();
    let queue = Arc::new(Mutex::new(names));
    let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(2);
    let handles: Vec<_> = (0..threads)
        .map(|_| {
            let queue = Arc::clone(&queue);
            let dir = dir.clone();
            std::thread::spawn(move || loop {
                let Some(name) = queue.lock().unwrap().pop() else { break };
                let text = std::fs::read_to_string(format!("{dir}/{name}")).unwrap();
                let level = Level::from_json(&text).unwrap_or_else(|e| panic!("{name}: {e}"));
                let need = need_for(&level, games);
                println!("{}", serde_json::json!({ "file": name, "need": need }));
            })
        })
        .collect();
    for h in handles {
        h.join().unwrap();
    }
}

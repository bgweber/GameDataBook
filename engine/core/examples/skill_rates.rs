//! Win rates by bot skill, for the player simulator (Chapter 4).
//!
//! The bot is the engine's own (`bot_play`, core/src/bot.rs), the same one the
//! player simulator uses for the attempts it plays move by move.
//!
//! For every level in a folder and every skill, it plays `games` games and
//! prints one CSV row: level, skill, games, wins, mean moves used in wins, and
//! the mean share of goal units left in losses.
//!     cargo run --release --example skill_rates -- <folder> [games] [skills] [start]
//! e.g. skill_rates ../levels 120 0,0.25,0.5,0.75,1
//! With `start`, a comma-separated list such as hose,rainbow, every level
//! starts with those power-ups on the board (a start booster, Chapter 14),
//! played on the same seeds as without them.
//! With `combo` (a fifth argument, 0 to 1; give `-` as `start` for none), the
//! bot plans power-up combos on that share of moves (Chapter 12), again on
//! the same seeds.
//! With `moves` (a sixth argument, an integer; give `-` and `0` for start
//! and combo to leave them out), every level's move limit changes by that
//! many moves, at least 5, again on the same seeds (Chapter 20).
use match3_core::*;
use std::sync::{Arc, Mutex};

/// Goal units left, from the game's view (obstacles, moss, acorns, birds, gems).
fn goal_units(g: &Game) -> f64 {
    let v = g.view();
    let mut left = 0.0;
    for goal in v["goals"].as_array().unwrap() {
        for k in ["left", "jelly_left"] {
            if let Some(x) = goal[k].as_f64() {
                left += x;
            }
        }
        if let (Some(c), Some(d)) = (goal["count"].as_f64(), goal["collected"].as_f64().or(goal["caught"].as_f64())) {
            left += (c - d).max(0.0);
        }
    }
    left
}

fn play(level: &Level, seed: u64, skill: f64, combo: f64) -> (bool, u32, f64) {
    let start = goal_units(&Game::new(level.clone(), seed).unwrap()).max(1.0);
    let (g, _) = bot_play_combo(level, seed, skill, seed, combo);
    let won = g.status == Status::Won;
    let left = if won { 0.0 } else { goal_units(&g) / start };
    (won, g.moves_made, left)
}

fn main() {
    let dir = std::env::args().nth(1).expect("usage: skill_rates <folder> [games] [skills]");
    let games: u64 = std::env::args().nth(2).and_then(|a| a.parse().ok()).unwrap_or(120);
    let skills: Vec<f64> = std::env::args()
        .nth(3)
        .unwrap_or_else(|| "0,0.25,0.5,0.75,1".into())
        .split(',')
        .map(|x| x.parse().unwrap())
        .collect();
    let start: Option<Vec<String>> = std::env::args()
        .nth(4)
        .filter(|a| a != "-")
        .map(|a| a.split(',').map(|s| s.to_string()).collect());
    let combo: f64 = std::env::args().nth(5).and_then(|a| a.parse().ok()).unwrap_or(0.0);
    let delta: i64 = std::env::args().nth(6).and_then(|a| a.parse().ok()).unwrap_or(0);
    let mut names: Vec<String> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.starts_with("level_") && n.ends_with(".json"))
        .collect();
    names.sort();
    let mut jobs = Vec::new();
    for n in &names {
        for &s in &skills {
            jobs.push((n.clone(), s));
        }
    }
    jobs.reverse();
    let queue = Arc::new(Mutex::new(jobs));
    let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(2);
    println!("level,skill,games,wins,mean_moves_won,mean_left_lost");
    let handles: Vec<_> = (0..threads)
        .map(|_| {
            let queue = Arc::clone(&queue);
            let dir = dir.clone();
            let start = start.clone();
            std::thread::spawn(move || loop {
                let Some((name, skill)) = queue.lock().unwrap().pop() else { break };
                let text = std::fs::read_to_string(format!("{dir}/{name}")).unwrap();
                let mut level = Level::from_json(&text).unwrap();
                if delta != 0 {
                    level.moves = ((level.moves as i64) + delta).max(5) as _;
                }
                if start.is_some() {
                    level.start_powerups = start.clone();
                    level.validate().unwrap();
                }
                let (mut wins, mut moves_won, mut left_lost) = (0u64, 0u64, 0.0f64);
                for seed in 0..games {
                    let (won, moves, left) = play(&level, 1000 + seed, skill, combo);
                    if won {
                        wins += 1;
                        moves_won += moves as u64;
                    } else {
                        left_lost += left;
                    }
                }
                let id: u32 = name[6..9].parse().unwrap();
                let mw = if wins > 0 { moves_won as f64 / wins as f64 } else { f64::NAN };
                let ll = if wins < games { left_lost / (games - wins) as f64 } else { f64::NAN };
                println!("{id},{skill},{games},{wins},{mw:.2},{ll:.3}");
            })
        })
        .collect();
    for h in handles {
        h.join().unwrap();
    }
}

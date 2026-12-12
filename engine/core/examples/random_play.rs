//! Plays each level with a random bot and prints win rate and averages.
//! cargo run --release --example random_play [games per level]
use match3_core::*;

fn main() {
    let dir = format!("{}/../levels", env!("CARGO_MANIFEST_DIR"));
    let mut names: Vec<String> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.ends_with(".json"))
        .collect();
    names.sort();
    let n: u64 = std::env::args().nth(1).and_then(|a| a.parse().ok()).unwrap_or(2000);
    for name in &names {
        let path = format!("{dir}/{name}");
        let level = Level::from_json(&std::fs::read_to_string(path).unwrap()).unwrap();
        let (mut wins, mut moves_used, mut specials, mut cascades, mut score) =
            (0, 0u64, 0u64, 0u64, 0u64);
        for seed in 0..n {
            let mut g = Game::new(level.clone(), seed).unwrap();
            let mut pick = Pcg32::new(seed, 1);
            while g.status == Status::InProgress {
                let swaps = g.legal_swaps();
                let mv = swaps[pick.below(swaps.len() as u32) as usize];
                for e in g.step(&mv).unwrap() {
                    match e {
                        Event::SpecialCreated { .. } => specials += 1,
                        Event::CascadeEnd { .. } => cascades += 1,
                        _ => {}
                    }
                }
            }
            if g.status == Status::Won {
                wins += 1;
            }
            moves_used += g.moves_made as u64;
            score += g.score;
        }
        println!("{name}: win {:.1}%  moves {:.1}  score/move {:.0}  specials/move {:.2}  cascades/move {:.2}",
            100.0 * wins as f64 / n as f64, moves_used as f64 / n as f64,
            score as f64 / moves_used as f64, specials as f64 / moves_used as f64, cascades as f64 / moves_used as f64);
    }
}

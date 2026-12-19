//! Looks for power-ups that fire in a later cascade with no match in that
//! cascade, the "fired during refill" symptom.
//! cargo run --release --example orphan_fire [games per level]
use match3_core::*;
use std::collections::BTreeMap;

fn main() {
    let dir = format!("{}/../levels", env!("CARGO_MANIFEST_DIR"));
    let mut names: Vec<String> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.ends_with(".json"))
        .collect();
    names.sort();
    let n: u64 = std::env::args().nth(1).and_then(|a| a.parse().ok()).unwrap_or(200);
    let mut moves = 0u64;
    let mut by_cause: BTreeMap<String, u64> = BTreeMap::new();
    let mut examples: BTreeMap<String, Vec<String>> = BTreeMap::new();
    for name in &names {
        let level = Level::from_json(&std::fs::read_to_string(format!("{dir}/{name}")).unwrap()).unwrap();
        for seed in 0..n {
            let mut g = Game::new(level.clone(), seed).unwrap();
            let mut pick = Pcg32::new(seed, 7);
            let mut k = 0;
            while g.status == Status::InProgress {
                let swaps = g.legal_swaps();
                let mv = swaps[pick.below(swaps.len() as u32) as usize];
                let events = g.step(&mv).unwrap();
                moves += 1;
                k += 1;
                // Per cascade: did it have a match, a seed pod burst, and
                // which specials fired.
                let mut matched: BTreeMap<u32, bool> = BTreeMap::new();
                let mut burst: BTreeMap<u32, bool> = BTreeMap::new();
                let mut fired: Vec<(u32, Special, [u8; 2])> = Vec::new();
                let mut fell_into: std::collections::BTreeSet<(u32, [u8; 2])> = Default::default();
                let mut cur = 1u32;
                for e in &events {
                    match e {
                        Event::Matched { cascade, .. } => {
                            matched.insert(*cascade, true);
                        }
                        Event::BlockerHit { cascade, kind, hp, .. }
                            if *hp == 0 && format!("{kind:?}") == "SeedPod" =>
                        {
                            burst.insert(*cascade, true);
                        }
                        Event::SpecialActivated { cascade, special, cell, .. } => fired.push((*cascade, *special, *cell)),
                        Event::Fell { to, .. } => {
                            fell_into.insert((cur, *to));
                        }
                        Event::CascadeEnd { .. } => cur += 1,
                        _ => {}
                    }
                }
                let mut seen = std::collections::BTreeSet::new();
                for (c, sp, cell) in fired {
                    if c < 2 || matched.contains_key(&c) || !seen.insert(c) {
                        continue;
                    }
                    let cause = if !burst.contains_key(&(c - 1)) {
                        "UNEXPLAINED"
                    } else if fell_into.contains(&(c - 1, cell)) {
                        "burst, power-up FELL INTO the 3x3 during refill"
                    } else {
                        "burst, power-up was already in the 3x3"
                    };
                    let key = format!("{cause} / {sp:?}");
                    *by_cause.entry(key.clone()).or_default() += 1;
                    let ex = examples.entry(key).or_default();
                    if ex.len() < 3 {
                        ex.push(format!("{name} seed {seed} move {k} cascade {c}"));
                    }
                }
            }
        }
    }
    println!("{moves} moves played");
    for (k, v) in &by_cause {
        println!("{k}: {v}  e.g. {:?}", examples[k]);
    }
}

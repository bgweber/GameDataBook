//! Checks that each level in a folder can start: the layout parses and the
//! engine can deal an opening board with a legal swap. Prints one JSON line
//! per level: {"file", "ok", "error"}.
//!
//! cargo run --release --example level_check -- <folder>
use match3_core::*;

fn main() {
    let dir = std::env::args().nth(1).expect("a folder of level JSON files");
    let mut names: Vec<String> = std::fs::read_dir(&dir)
        .unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.ends_with(".json"))
        .collect();
    names.sort();
    for name in names {
        let text = std::fs::read_to_string(format!("{dir}/{name}")).unwrap();
        let result = Level::from_json(&text).map_err(|e| e.to_string()).and_then(|lv| {
            let mut last = String::new();
            for seed in 0..5 {
                match Game::new(lv.clone(), seed) {
                    Ok(g) if !g.legal_swaps().is_empty() => return Ok(()),
                    Ok(_) => last = "no legal swap".into(),
                    Err(e) => last = e.to_string(),
                }
            }
            Err(last)
        });
        let (ok, error) = match result {
            Ok(()) => (true, String::new()),
            Err(e) => (false, e),
        };
        println!("{}", serde_json::json!({"file": name, "ok": ok, "error": error}));
    }
}

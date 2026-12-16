//! A playtesting bot with a skill setting, shared by the tools that measure
//! levels (examples/skill_rates.rs) and the player simulator (through the
//! Python package), so both play exactly the same way.
//!
//! A bot of skill s looks one move ahead with probability s: it tries every
//! legal swap and tap on a copy of the game and plays the one that does the
//! most for the level's goals. Otherwise it plays a random legal move. Skill 0
//! is the random bot; skill 1 always looks ahead. Bots never use hammers.
//!
//! Only the first cascade of a candidate move is scored. It follows from the
//! board a player can see; later cascades depend on gems that haven't fallen
//! in yet. (A copy of the game carries its random number generator, so a bot
//! that scored whole moves would see the future refills, which no player can.)
use crate::game::{Event, Game, Move, Status};
use crate::level::Level;
use crate::rng::Pcg32;

/// How much a move's first cascade did for the goals.
pub fn bot_score(events: &[Event]) -> f64 {
    let mut s = 0.0;
    for e in events {
        s += match e {
            Event::CascadeEnd { .. } => break,
            Event::BlockerHit { .. } => 3.0,
            Event::JellyHit { .. } => 2.0,
            Event::VinesBroken { .. } => 2.0,
            Event::AcornCollected { .. } => 6.0,
            Event::BirdCaught { .. } => 6.0,
            Event::SeedPodBurst { .. } => 2.0,
            Event::SpecialCreated { .. } => 2.5,
            Event::SpecialActivated { .. } => 0.5,
            Event::Cleared { tiles, .. } => 0.1 * tiles.len() as f64,
            _ => 0.0,
        };
    }
    s
}

/// Plays a whole level as a bot of the given skill. Returns the finished game
/// and the moves it played (with the level and seed, a replay).
pub fn bot_play(level: &Level, seed: u64, skill: f64, bot_seed: u64) -> (Game, Vec<Move>) {
    let mut g = Game::new(level.clone(), seed).expect("a valid level");
    let mut pick = Pcg32::new(bot_seed, 7);
    let mut played = Vec::new();
    while g.status == Status::InProgress {
        let mut moves: Vec<Move> = g.legal_moves().into_iter().filter(|m| !matches!(m, Move::Hammer { .. })).collect();
        if moves.is_empty() {
            moves = g.legal_swaps();
        }
        if moves.is_empty() {
            break;
        }
        let look = (pick.below(1_000_000) as f64) < skill * 1_000_000.0;
        let mv = if look {
            let mut best = f64::MIN;
            let mut best_moves = Vec::new();
            for m in &moves {
                let mut h = g.clone();
                if let Ok(ev) = h.step(m) {
                    let s = bot_score(&ev);
                    if s > best + 1e-9 {
                        best = s;
                        best_moves.clear();
                        best_moves.push(*m);
                    } else if (s - best).abs() <= 1e-9 {
                        best_moves.push(*m);
                    }
                }
            }
            if best_moves.is_empty() {
                moves[pick.below(moves.len() as u32) as usize]
            } else {
                best_moves[pick.below(best_moves.len() as u32) as usize]
            }
        } else {
            moves[pick.below(moves.len() as u32) as usize]
        };
        g.step(&mv).expect("a legal move");
        played.push(mv);
    }
    (g, played)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn level1() -> Level {
        Level::from_json(include_str!("../../levels/level_001.json")).unwrap()
    }

    #[test]
    fn bot_is_deterministic() {
        let (a, ma) = bot_play(&level1(), 7, 0.5, 7);
        let (b, mb) = bot_play(&level1(), 7, 0.5, 7);
        assert_eq!(ma, mb);
        assert_eq!(a.state_hash(), b.state_hash());
    }

    #[test]
    fn looking_ahead_beats_random() {
        let wins = |skill: f64| (0..40).filter(|&s| bot_play(&level1(), s, skill, s).0.status == Status::Won).count();
        assert!(wins(1.0) > wins(0.0));
    }
}

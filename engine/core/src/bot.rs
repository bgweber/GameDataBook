//! A playtesting bot with a skill setting, shared by the tools that measure
//! levels (examples/skill_rates.rs) and the player simulator (through the
//! Python package), so both play exactly the same way.
//!
//! A bot of skill s looks one move ahead with probability s: it tries every
//! legal swap and tap on a copy of the game and plays the one that does the
//! most for the level's goals. Otherwise it plays a random legal move. Skill 0
//! is the random bot; skill 1 always looks ahead. Bots never use hammers.
//!
//! A second setting, `combo`, is how often the bot plans power-up combos, a
//! skill players learn separately from matching (Chapter 12). On a move where
//! it plans (probability `combo`), the bot first combines two power-ups that
//! sit side by side, if any do. Otherwise, with two or more power-ups on the
//! board, it plays a gem swap that brings two power-ups closer together,
//! even if the move does little for the goals, and doesn't fire a power-up
//! alone while waiting. Only when no gem swap brings them closer does it play
//! as usual. `bot_play` is `bot_play_combo` with `combo` 0, so it plays
//! exactly as before.
//!
//! The planner judges a setup move by where the power-ups sit after the
//! whole move. That can depend on gems that fall in later in the move, which
//! a player can't see; the cost is small, because power-ups mostly move by
//! falling straight down, which a player can predict.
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
    bot_play_combo(level, seed, skill, bot_seed, 0.0)
}

/// The closest two power-ups on the board, by steps along rows and columns
/// (1: side by side), or None with fewer than two.
pub fn closest_power_ups(g: &Game) -> Option<usize> {
    let cells = g.power_up_cells();
    let mut best: Option<usize> = None;
    for i in 0..cells.len() {
        for j in i + 1..cells.len() {
            let d = cells[i].0.abs_diff(cells[j].0) + cells[i].1.abs_diff(cells[j].1);
            best = Some(best.map_or(d, |b| b.min(d)));
        }
    }
    best
}

fn is_power_up(g: &Game, p: crate::game::Pos) -> bool {
    g.power_up_cells().contains(&(p[0] as usize, p[1] as usize))
}

/// The combo planner's move, or None to play as usual.
fn plan_combo(g: &Game, moves: &[Move], pick: &mut Pcg32) -> Option<Move> {
    let before = closest_power_ups(g)?;
    // Two power-ups side by side: combine them, the best-scoring pair.
    let combos: Vec<Move> = moves
        .iter()
        .copied()
        .filter(|m| matches!(m, Move::Swap { a, b } if is_power_up(g, *a) && is_power_up(g, *b)))
        .collect();
    if !combos.is_empty() {
        let mut best = f64::MIN;
        let mut out = combos[0];
        for m in &combos {
            let mut h = g.clone();
            if let Ok(ev) = h.step(m) {
                let s = bot_score(&ev);
                if s > best {
                    best = s;
                    out = *m;
                }
            }
        }
        return Some(out);
    }
    // Otherwise a gem swap that brings two power-ups closer, nearest first,
    // then the most for the goals.
    let mut best: Option<(usize, f64)> = None;
    let mut best_moves = Vec::new();
    for m in moves {
        let Move::Swap { a, b } = m else { continue };
        if is_power_up(g, *a) || is_power_up(g, *b) {
            continue; // that would fire a power-up alone
        }
        let mut h = g.clone();
        let Ok(ev) = h.step(m) else { continue };
        let Some(d) = closest_power_ups(&h) else { continue };
        if d >= before || h.status != crate::game::Status::InProgress && h.status != crate::game::Status::Won {
            continue;
        }
        let key = (d, bot_score(&ev));
        match best {
            Some((bd, bs)) if key.0 > bd || (key.0 == bd && key.1 < bs - 1e-9) => {}
            Some((bd, bs)) if key.0 == bd && (key.1 - bs).abs() <= 1e-9 => best_moves.push(*m),
            _ => {
                best = Some(key);
                best_moves.clear();
                best_moves.push(*m);
            }
        }
    }
    if best_moves.is_empty() {
        None
    } else {
        Some(best_moves[pick.below(best_moves.len() as u32) as usize])
    }
}

/// `bot_play` with a combo planner used on a share `combo` of moves (0 to
/// 1). The planner draws from its own random stream, so with `combo` 0 the
/// bot's moves are exactly `bot_play`'s.
pub fn bot_play_combo(level: &Level, seed: u64, skill: f64, bot_seed: u64, combo: f64) -> (Game, Vec<Move>) {
    let mut g = Game::new(level.clone(), seed).expect("a valid level");
    let mut pick = Pcg32::new(bot_seed, 7);
    let mut plan = Pcg32::new(bot_seed, 11);
    let mut played = Vec::new();
    while g.status == Status::InProgress {
        let mut moves: Vec<Move> = g.legal_moves().into_iter().filter(|m| !matches!(m, Move::Hammer { .. })).collect();
        if moves.is_empty() {
            moves = g.legal_swaps();
        }
        if moves.is_empty() {
            break;
        }
        let planned = if combo > 0.0 && (plan.below(1_000_000) as f64) < combo * 1_000_000.0 {
            plan_combo(&g, &moves, &mut plan)
        } else {
            None
        };
        let look = (pick.below(1_000_000) as f64) < skill * 1_000_000.0;
        let mv = if let Some(m) = planned {
            m
        } else if look {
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
    fn combo_zero_plays_like_the_plain_bot() {
        for s in 0..5 {
            let (a, ma) = bot_play(&level1(), s, 0.6, s);
            let (b, mb) = bot_play_combo(&level1(), s, 0.6, s, 0.0);
            assert_eq!(ma, mb);
            assert_eq!(a.state_hash(), b.state_hash());
        }
    }

    #[test]
    fn the_planner_combines_power_ups_side_by_side() {
        // Find a board in play with two power-ups side by side; the planner
        // must combine them.
        let level = level1();
        for seed in 0..200u64 {
            let (_, moves) = bot_play(&level, seed, 1.0, seed);
            let mut g = Game::new(level.clone(), seed).unwrap();
            for m in &moves {
                if g.status != Status::InProgress {
                    break;
                }
                if closest_power_ups(&g) == Some(1) {
                    let legal: Vec<Move> = g.legal_swaps();
                    let mut p = Pcg32::new(1, 11);
                    let mv = plan_combo(&g, &legal, &mut p).expect("a combo");
                    let Move::Swap { a, b } = mv else { panic!("not a swap") };
                    assert!(is_power_up(&g, a) && is_power_up(&g, b));
                    return;
                }
                g.step(m).unwrap();
            }
        }
        panic!("no board with two power-ups side by side");
    }

    #[test]
    fn the_planner_combines_more_often() {
        let count = |combo: f64| -> usize {
            (0..30u64)
                .map(|s| {
                    let (_, moves) = bot_play_combo(&level1(), s, 0.6, s, combo);
                    let mut g = Game::new(level1(), s).unwrap();
                    let mut n = 0;
                    for m in &moves {
                        let ev = g.step(m).unwrap();
                        n += ev.iter().filter(|e| matches!(e, crate::game::Event::Combined { .. })).count();
                    }
                    n
                })
                .sum()
        };
        assert!(count(1.0) > count(0.0));
    }

    #[test]
    fn looking_ahead_beats_random() {
        let wins = |skill: f64| (0..40).filter(|&s| bot_play(&level1(), s, skill, s).0.status == Status::Won).count();
        assert!(wins(1.0) > wins(0.0));
    }
}

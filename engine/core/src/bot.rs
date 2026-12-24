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
//! A third setting, `setup`, is how often the bot plans power-ups (Chapter
//! 21). It values a power-up by the goal cells its blast would reach. On a
//! move where it plans, it makes the most useful power-up a gem swap can
//! make now, if that power-up would reach more goal pieces than the best
//! move hits now. Otherwise it plays the gem swap that sets up the most
//! useful power-up for the next move, if that one would reach at least two
//! more, since setting up spends a move. To judge a setup move without seeing the gems
//! that will really fall in, it plays the move on a copy of the game whose
//! random number generator has been reseeded from the bot's own stream, so
//! the refills it imagines are a guess, as a player's would be. With
//! `setup` 0 the bot plays exactly as before.
//!
//! `bot_play_search` is a Monte Carlo search bot (Chapter 21's "perfect
//! player" ceiling): for every legal move it plays a number of short
//! rollouts with the plain bot on reseeded copies and picks the move whose
//! rollouts leave the least goal work, or win with the most moves to spare.
//!
//! Only the first cascade of a candidate move is scored. It follows from the
//! board a player can see; later cascades depend on gems that haven't fallen
//! in yet. (A copy of the game carries its random number generator, so a bot
//! that scored whole moves would see the future refills, which no player can.)
use crate::game::{Event, Game, Move, Special, Status};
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
    let (g, moves, _) = bot_play_plan(level, seed, skill, bot_seed, combo, 0.0);
    (g, moves)
}

/// What the power-up planner did in one game.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct PlanStats {
    /// The move numbers (from 0) of the setup moves.
    pub setup_at: Vec<u32>,
    /// Moves that set up a power-up for the next move.
    pub setup_moves: u32,
    /// Moves the planner chose because they made a power-up.
    pub power_up_moves: u32,
}

/// Swaps of two plain gems: the only moves that can set up a power-up.
fn plain_swaps(g: &Game, moves: &[Move]) -> Vec<Move> {
    moves
        .iter()
        .copied()
        .filter(|m| matches!(m, Move::Swap { a, b } if !is_power_up(g, *a) && !is_power_up(g, *b)))
        .collect()
}

/// The value of one hit on a goal piece in the planner's sums, the same as
/// an obstacle hit in `bot_score`.
const HIT: f64 = 3.0;

/// What a move's first cascade did to goal pieces only.
fn goal_hits(events: &[Event]) -> f64 {
    let mut s = 0.0;
    for e in events {
        s += match e {
            Event::CascadeEnd { .. } => break,
            Event::BlockerHit { .. } => 3.0,
            Event::JellyHit { .. } | Event::VinesBroken { .. } | Event::SeedPodBurst { .. } => 2.0,
            Event::AcornCollected { .. } | Event::BirdCaught { .. } => 6.0,
            _ => 0.0,
        };
    }
    s
}

/// The best goal-only first-cascade score among the moves.
fn best_goal_score(g: &Game, moves: &[Move]) -> f64 {
    let mut best = f64::MIN;
    for m in moves {
        let mut h = g.clone();
        if let Ok(ev) = h.step(m) {
            best = best.max(goal_hits(&ev));
        }
    }
    best
}

/// How many goal cells a power-up of this kind at this cell would reach:
/// a hose's row or column, a Sprinkler's 5x5, and for a Butterfly or a
/// Rainbow, which find their own targets, a fixed 3.
fn reach(special: Special, cell: (usize, usize), goals: &[(usize, usize)]) -> usize {
    let (r, c) = cell;
    let k = crate::game::BOMB_RADIUS;
    match special {
        Special::LineRow => goals.iter().filter(|g| g.0 == r).count(),
        Special::LineCol => goals.iter().filter(|g| g.1 == c).count(),
        Special::Bomb => goals.iter().filter(|g| g.0.abs_diff(r) <= k && g.1.abs_diff(c) <= k).count(),
        Special::Propeller | Special::Rainbow => 3.min(goals.len()),
        _ => 0,
    }
}

/// The most goal cells any power-up made by this move's first cascade would
/// reach (0 if it makes none).
fn power_up_reach(g: &Game, m: &Move, goals: &[(usize, usize)]) -> Option<(usize, f64)> {
    let mut h = g.clone();
    let ev = h.step(m).ok()?;
    let mut best = 0;
    for e in &ev {
        match e {
            Event::CascadeEnd { .. } => break,
            Event::SpecialCreated { cell, special, .. } => {
                best = best.max(reach(*special, (cell[0] as usize, cell[1] as usize), goals));
            }
            _ => {}
        }
    }
    Some((best, bot_score(&ev)))
}

/// The power-up planner's move and whether it was a setup move, or None to
/// play as usual. It values a power-up by the goal cells its blast would
/// reach, so it builds hoses in line with what's left, Sprinklers next to
/// it, and Butterflies anywhere.
fn plan_power_up(g: &Game, moves: &[Move], blind: &mut Pcg32, best_now: f64) -> Option<(Move, bool)> {
    let goals = g.goal_cells();
    if goals.is_empty() {
        return None;
    }
    let swaps = plain_swaps(g, moves);
    // A swap that makes a useful power-up now: the one that reaches most.
    let mut best: Option<(usize, f64, Move)> = None;
    for m in swaps.iter().filter(|m| g.swap_makes_power_up(m)) {
        let Some((n, s)) = power_up_reach(g, m, &goals) else { continue };
        if n > 0 && best.map_or(true, |(bn, bs, _)| n > bn || (n == bn && s > bs + 1e-9)) {
            best = Some((n, s, *m));
        }
    }
    // Worth it when the blast would hit more than the best move hits now.
    if let Some((n, _, m)) = best {
        if HIT * n as f64 > best_now {
            return Some((m, false));
        }
    }
    // Otherwise the swap that sets up the most useful power-up for the next
    // move, judged on a copy that guesses the refills.
    let mut best: Option<(usize, f64, Move)> = None;
    for m in &swaps {
        let mut h = g.clone();
        h.reseed(((blind.next_u32() as u64) << 32) | blind.next_u32() as u64);
        let Ok(ev) = h.step(m) else { continue };
        if h.status != Status::InProgress {
            continue;
        }
        let goals_after = h.goal_cells();
        let mut n = 0;
        for x in h.legal_swaps().iter().filter(|x| h.swap_makes_power_up(x)) {
            if let Some((k, _)) = power_up_reach(&h, x, &goals_after) {
                n = n.max(k);
            }
        }
        if n == 0 {
            continue;
        }
        let s = bot_score(&ev);
        if best.map_or(true, |(bn, bs, _)| n > bn || (n == bn && s > bs + 1e-9)) {
            best = Some((n, s, *m));
        }
    }
    // A setup move spends a move, so the power-up it sets up has to reach
    // more: two hits more than the best move now.
    best.filter(|(n, _, _)| HIT * *n as f64 > best_now + 2.0 * HIT).map(|(_, _, m)| (m, true))
}

/// `bot_play` with the combo planner on a share `combo` of moves and the
/// power-up planner on a share `setup` (each 0 to 1, each from its own
/// random stream). With both at 0 the moves are exactly `bot_play`'s.
pub fn bot_play_plan(
    level: &Level,
    seed: u64,
    skill: f64,
    bot_seed: u64,
    combo: f64,
    setup: f64,
) -> (Game, Vec<Move>, PlanStats) {
    let mut g = Game::new(level.clone(), seed).expect("a valid level");
    let mut pick = Pcg32::new(bot_seed, 7);
    let mut plan = Pcg32::new(bot_seed, 11);
    let mut prep = Pcg32::new(bot_seed, 13);
    let mut blind = Pcg32::new(bot_seed, 17);
    let mut stats = PlanStats::default();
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
        let planned = if planned.is_none() && setup > 0.0 && (prep.below(1_000_000) as f64) < setup * 1_000_000.0 {
            plan_power_up(&g, &moves, &mut blind, best_goal_score(&g, &moves)).map(|(m, is_setup)| {
                if is_setup {
                    stats.setup_moves += 1;
                    stats.setup_at.push(played.len() as u32);
                } else {
                    stats.power_up_moves += 1;
                }
                m
            })
        } else {
            planned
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
    (g, played, stats)
}

/// The goal work left: moss layers, obstacle hits, gems to collect, acorns,
/// and birds still to go, from the engine's goal view.
pub fn goal_work_left(g: &Game) -> f64 {
    g.goal_progress()
        .iter()
        .map(|v| {
            if let Some(x) = v.get("left").or_else(|| v.get("jelly_left")).and_then(|x| x.as_f64()) {
                return x;
            }
            let count = v.get("count").and_then(|x| x.as_f64()).unwrap_or(0.0);
            let done = v
                .get("collected")
                .or_else(|| v.get("caught"))
                .and_then(|x| x.as_f64())
                .unwrap_or(0.0);
            (count - done).max(0.0)
        })
        .sum()
}

/// A Monte Carlo search bot. For every legal move (no hammers) it plays
/// `rollouts` games of up to `depth` more moves with the plain bot at skill
/// 1, each on a copy reseeded from the bot's own stream, and plays the move
/// whose rollouts did best on average: a win counts the moves left over, and
/// otherwise the goal work left counts against it.
pub fn bot_play_search(level: &Level, seed: u64, bot_seed: u64, rollouts: u32, depth: u32) -> (Game, Vec<Move>) {
    let mut g = Game::new(level.clone(), seed).expect("a valid level");
    let mut blind = Pcg32::new(bot_seed, 19);
    let mut played = Vec::new();
    while g.status == Status::InProgress {
        let mut moves: Vec<Move> = g.legal_moves().into_iter().filter(|m| !matches!(m, Move::Hammer { .. })).collect();
        if moves.is_empty() {
            moves = g.legal_swaps();
        }
        if moves.is_empty() {
            break;
        }
        let mut best = (f64::MIN, moves[0]);
        for m in &moves {
            let mut total = 0.0;
            for _ in 0..rollouts {
                let mut h = g.clone();
                h.reseed(((blind.next_u32() as u64) << 32) | blind.next_u32() as u64);
                if h.step(m).is_err() {
                    continue;
                }
                let mut k = 0;
                while h.status == Status::InProgress && k < depth {
                    let next = greedy_move(&h);
                    let Some(n) = next else { break };
                    if h.step(&n).is_err() {
                        break;
                    }
                    k += 1;
                }
                total += match h.status {
                    Status::Won => 1000.0 + h.moves_left as f64,
                    Status::InProgress => -goal_work_left(&h),
                    _ => -goal_work_left(&h) - 1000.0,
                };
            }
            let avg = total / rollouts.max(1) as f64;
            if avg > best.0 + 1e-9 {
                best = (avg, *m);
            }
        }
        g.step(&best.1).expect("a legal move");
        played.push(best.1);
    }
    (g, played)
}

/// The plain bot's move at skill 1, the first of the best-scoring moves
/// (deterministic, for rollouts).
fn greedy_move(g: &Game) -> Option<Move> {
    let mut moves: Vec<Move> = g.legal_moves().into_iter().filter(|m| !matches!(m, Move::Hammer { .. })).collect();
    if moves.is_empty() {
        moves = g.legal_swaps();
    }
    let mut best: Option<(f64, Move)> = None;
    for m in &moves {
        let mut h = g.clone();
        if let Ok(ev) = h.step(m) {
            let s = bot_score(&ev);
            if best.map_or(true, |(b, _)| s > b + 1e-9) {
                best = Some((s, *m));
            }
        }
    }
    best.map(|(_, m)| m)
}

/// Every move a bot could play from this position, with what each bot
/// would make of it, for comparing bots with a person's replay move by
/// move (Chapter 22). For each legal move (no hammers): its first-cascade
/// score (what the plain bot ranks by), its goal hits, whether it makes a
/// power-up and how many goal cells that power-up would reach, for a swap
/// of two plain gems the most goal cells a power-up made on the next move
/// could reach (judged on a copy reseeded from `bot_seed`, blind to the
/// real refills), whether it fires or combines power-ups, and with
/// `rollouts` above 0 the search bot's value. `choices` gives the combo
/// planner's move, the power-up planner's move and whether it's a setup
/// move, and the search bot's move. Reads the game only.
pub fn move_options(g: &Game, bot_seed: u64, rollouts: u32, depth: u32) -> serde_json::Value {
    use serde_json::json;
    let mut moves: Vec<Move> = g.legal_moves().into_iter().filter(|m| !matches!(m, Move::Hammer { .. })).collect();
    if moves.is_empty() {
        moves = g.legal_swaps();
    }
    let goals = g.goal_cells();
    let mut blind = Pcg32::new(bot_seed, 23);
    let mut out = Vec::new();
    let mut search_best: Option<(f64, Move)> = None;
    for m in &moves {
        let mut h = g.clone();
        let Ok(ev) = h.step(m) else { continue };
        let uses = match m {
            Move::Swap { a, b } => is_power_up(g, *a) || is_power_up(g, *b),
            Move::Tap { .. } => true,
            Move::Hammer { .. } => false,
        };
        let combo = matches!(m, Move::Swap { a, b } if is_power_up(g, *a) && is_power_up(g, *b));
        let makes = !uses && g.swap_makes_power_up(m);
        let reach_now = if makes { power_up_reach(g, m, &goals).map_or(0, |(n, _)| n) } else { 0 };
        let mut setup_reach = 0;
        if !uses && !makes {
            let mut c = g.clone();
            c.reseed(((blind.next_u32() as u64) << 32) | blind.next_u32() as u64);
            if c.step(m).is_ok() && c.status == Status::InProgress {
                let ga = c.goal_cells();
                for x in c.legal_swaps().iter().filter(|x| c.swap_makes_power_up(x)) {
                    if let Some((k, _)) = power_up_reach(&c, x, &ga) {
                        setup_reach = setup_reach.max(k);
                    }
                }
            }
        }
        let mut search = serde_json::Value::Null;
        if rollouts > 0 {
            let mut total = 0.0;
            for _ in 0..rollouts {
                let mut r = g.clone();
                r.reseed(((blind.next_u32() as u64) << 32) | blind.next_u32() as u64);
                if r.step(m).is_err() {
                    continue;
                }
                let mut k = 0;
                while r.status == Status::InProgress && k < depth {
                    let Some(n) = greedy_move(&r) else { break };
                    if r.step(&n).is_err() {
                        break;
                    }
                    k += 1;
                }
                total += match r.status {
                    Status::Won => 1000.0 + r.moves_left as f64,
                    Status::InProgress => -goal_work_left(&r),
                    _ => -goal_work_left(&r) - 1000.0,
                };
            }
            let avg = total / rollouts as f64;
            if search_best.map_or(true, |(b, _)| avg > b + 1e-9) {
                search_best = Some((avg, *m));
            }
            search = json!(avg);
        }
        out.push(json!({
            "move": m,
            "score": bot_score(&ev),
            "goal_hits": goal_hits(&ev),
            "makes_power_up": makes,
            "reach": reach_now,
            "setup_reach": setup_reach,
            "uses_power_up": uses,
            "combo": combo,
            "search": search,
        }));
    }
    let mut pick = Pcg32::new(bot_seed, 29);
    let combo_choice = plan_combo(g, &moves, &mut pick);
    let mut blind2 = Pcg32::new(bot_seed, 31);
    let plan = plan_power_up(g, &moves, &mut blind2, best_goal_score(g, &moves));
    json!({
        "options": out,
        "choices": {
            "combo": combo_choice,
            "planner": plan.map(|(m, _)| m),
            "planner_setup": plan.map_or(false, |(_, s)| s),
            "search": search_best.map(|(_, m)| m),
        }
    })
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
    fn setup_zero_plays_like_the_combo_bot() {
        for s in 0..5 {
            let (a, ma) = bot_play_combo(&level1(), s, 0.6, s, 0.3);
            let (b, mb, st) = bot_play_plan(&level1(), s, 0.6, s, 0.3, 0.0);
            assert_eq!(ma, mb);
            assert_eq!(a.state_hash(), b.state_hash());
            assert_eq!(st, PlanStats::default());
        }
    }

    #[test]
    fn the_planner_makes_and_sets_up_power_ups() {
        let made = |setup: f64| -> (usize, u32) {
            let mut n = 0;
            let mut setups = 0;
            for s in 0..20u64 {
                let (_, moves, st) = bot_play_plan(&level1(), s, 1.0, s, 0.0, setup);
                setups += st.setup_moves;
                let mut g = Game::new(level1(), s).unwrap();
                for m in &moves {
                    let ev = g.step(m).unwrap();
                    n += ev.iter().filter(|e| matches!(e, crate::game::Event::SpecialCreated { .. })).count();
                }
            }
            (n, setups)
        };
        let (plain, _) = made(0.0);
        let (planned, setups) = made(1.0);
        assert!(setups > 0);
        assert!(planned > plain);
    }

    #[test]
    fn a_setup_move_does_not_see_the_real_refills() {
        // The planner's choice can't depend on the game's own random number
        // generator beyond the board it can see: two games with the same
        // board but different future refills get the same first move.
        let level = level1();
        let g1 = Game::new(level.clone(), 3).unwrap();
        let mut g2 = g1.clone();
        g2.reseed(999);
        let moves = g1.legal_swaps();
        let a = plan_power_up(&g1, &moves, &mut Pcg32::new(5, 17), 0.0).map(|x| x.0);
        let b = plan_power_up(&g2, &moves, &mut Pcg32::new(5, 17), 0.0).map(|x| x.0);
        assert_eq!(a, b);
    }

    #[test]
    fn swap_makes_power_up_matches_the_engine() {
        // Every swap the check accepts makes a power-up in its first cascade.
        let level = level1();
        let mut seen = 0;
        for seed in 0..40u64 {
            let g = Game::new(level.clone(), seed).unwrap();
            for m in g.legal_swaps().iter().filter(|m| g.swap_makes_power_up(m)) {
                let mut h = g.clone();
                let ev = h.step(m).unwrap();
                let first: Vec<_> = ev.iter().take_while(|e| !matches!(e, crate::game::Event::CascadeEnd { .. })).collect();
                assert!(first.iter().any(|e| matches!(e, crate::game::Event::SpecialCreated { .. })), "seed {seed} {m:?}");
                seen += 1;
            }
        }
        assert!(seen > 10);
    }

    #[test]
    fn search_beats_the_plain_bot() {
        let wins = |search: bool| {
            (0..6u64)
                .filter(|&s| {
                    let g = if search { bot_play_search(&level1(), s, s, 2, 3).0 } else { bot_play(&level1(), s, 1.0, s).0 };
                    g.status == Status::Won
                })
                .count()
        };
        assert!(wins(true) >= wins(false));
    }

    #[test]
    fn looking_ahead_beats_random() {
        let wins = |skill: f64| (0..40).filter(|&s| bot_play(&level1(), s, skill, s).0.status == Status::Won).count();
        assert!(wins(1.0) > wins(0.0));
    }
    #[test]
    fn move_options_reads_the_game_and_agrees_with_the_bots() {
        let lv = level1();
        let g = Game::new(lv, 3).unwrap();
        let before = g.state_hash();
        let o = move_options(&g, 5, 2, 2);
        assert_eq!(g.state_hash(), before, "reads only");
        let opts = o["options"].as_array().unwrap();
        assert!(!opts.is_empty());
        // The plain bot's best score is the top score among the options.
        let best = opts.iter().map(|x| x["score"].as_f64().unwrap()).fold(f64::MIN, f64::max);
        let mut h = g.clone();
        let m = greedy_move(&g).unwrap();
        let s = bot_score(&h.step(&m).unwrap());
        assert!((s - best).abs() < 1e-9);
        assert!(!o["choices"]["search"].is_null());
    }

}

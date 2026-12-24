//! A level generator in passes (Chapter 23), in the spirit of ProMP, the
//! multi-pass Mario level generator that won the 2010 Mario AI Championship's
//! level generation track. Each pass adds one kind of piece to the board the
//! passes before it left, and each adds constraints:
//!
//! 1. Shape: the board's height and its holes, mirrored left to right.
//! 2. Obstacles: walls of logs, stones, and seed pods below an open band at
//!    the top, with enough gems left to match. Seed pods never touch.
//! 3. Moss under some of the gems below the top band.
//! 4. Vines on some of the gems that have no moss.
//! 5. Pieces to collect: acorns near the top and hummingbirds.
//! 6. Goals for everything on the board, the colors, and a move limit.
//!
//! The level must load, deal a board with a legal swap, and keep a share of
//! its cells as gems; a candidate that fails is drawn again from the next
//! stream. `tune_moves` then sets the move limit from bot playouts, and
//! `generate_hard` combines both for the web game's "Generate level" button.
//! Everything comes from the seed, so the same seed always gives the same
//! level, in the browser and in Python.
use crate::bot::bot_play;
use crate::game::{Game, Status};
use crate::level::{Goal, Level};
use crate::rng::Pcg32;
use serde::{Deserialize, Serialize};

/// The board is always 9 wide (RULES.md).
const COLS: usize = 9;

/// The knobs of each pass. Shares are 0 to 1. Settings left out of JSON
/// take their defaults.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct GenParams {
    /// Board height, 8 to 11.
    pub rows: usize,
    /// Chance of a hole pattern (pass 1).
    pub holes: f64,
    /// Rows at the top kept free of obstacles, 2 to 4 (pass 2).
    pub top: usize,
    /// How much of the obstacle field gets an obstacle (pass 2).
    pub walls: f64,
    /// Shares of the obstacles that are stones and seed pods; the rest are
    /// logs (pass 2).
    pub stone: f64,
    pub pods: f64,
    /// Hits each obstacle takes, 1 to 3 (pass 2).
    pub hits: u32,
    /// Share of gem cells below the top band that get moss, and the share of
    /// that moss that's two layers deep (pass 3).
    pub moss: f64,
    pub thick_moss: f64,
    /// Share of the remaining gem cells below the top band with vines (pass 4).
    pub vines: f64,
    /// Acorns placed, acorns that drop in during play, and hummingbirds
    /// (pass 5).
    pub acorns: u32,
    pub acorn_drops: u32,
    pub birds: u32,
    /// Gem colors, 4 or 5, and the move limit (pass 6).
    pub colors: u8,
    pub moves: u32,
}

impl Default for GenParams {
    fn default() -> Self {
        GenParams {
            rows: 9,
            holes: 0.4,
            top: 3,
            walls: 0.5,
            stone: 0.2,
            pods: 0.1,
            hits: 2,
            moss: 0.2,
            thick_moss: 0.3,
            vines: 0.1,
            acorns: 0,
            acorn_drops: 0,
            birds: 0,
            colors: 4,
            moves: 25,
        }
    }
}

impl GenParams {
    /// Settings drawn at random for a hard level, as the "Generate level"
    /// button uses them: dense walls, often stones and pods, and one or two
    /// extra goals.
    pub fn random_hard(rng: &mut Pcg32) -> GenParams {
        let u = |rng: &mut Pcg32| rng.below(1_000_000) as f64 / 1_000_000.0;
        let extra = rng.below(4);
        GenParams {
            rows: 8 + rng.below(4) as usize,
            holes: 0.6,
            top: 3 + rng.below(2) as usize,
            walls: 0.45 + 0.3 * u(rng),
            stone: 0.35 * u(rng),
            pods: 0.2 * u(rng),
            hits: 1 + rng.below(3),
            moss: if extra == 1 || extra == 3 { 0.15 + 0.3 * u(rng) } else { 0.0 },
            thick_moss: 0.5 * u(rng),
            vines: if rng.below(3) == 0 { 0.1 + 0.15 * u(rng) } else { 0.0 },
            acorns: if extra == 2 { 1 + rng.below(2) } else { 0 },
            acorn_drops: if extra == 2 { 1 + rng.below(2) } else { 0 },
            birds: if extra == 3 { 1 + rng.below(3) } else { 0 },
            colors: if rng.below(3) == 0 { 5 } else { 4 },
            moves: 25,
        }
    }
}

fn mirror(c: usize) -> usize {
    COLS - 1 - c
}

/// Sets a cell and its mirror image.
fn put(g: &mut [Vec<char>], r: usize, c: usize, ch: char) {
    g[r][c] = ch;
    g[r][mirror(c)] = ch;
}

fn chance(rng: &mut Pcg32, p: f64) -> bool {
    (rng.below(1_000_000) as f64) < p * 1_000_000.0
}

/// Pass 1: the board's shape. Holes come in mirrored patterns that leave the
/// top two rows whole, so gems can always fall in.
fn pass_shape(g: &mut [Vec<char>], p: &GenParams, rng: &mut Pcg32) {
    if !chance(rng, p.holes) {
        return;
    }
    let rows = g.len();
    match rng.below(5) {
        0 => {
            // Bottom corners.
            let k = 1 + rng.below(2) as usize;
            for r in rows - k..rows {
                for c in 0..k {
                    put(g, r, c, '#');
                }
            }
        }
        1 => {
            // Notches in the side walls.
            let r = 3 + rng.below((rows - 4) as u32) as usize;
            put(g, r, 0, '#');
            if r + 1 < rows {
                put(g, r + 1, 0, '#');
            }
        }
        2 => {
            // A funnel: the board narrows toward the bottom.
            for r in rows.saturating_sub(3)..rows {
                for c in 0..(r + 3 - rows).min(2) + 1 {
                    put(g, r, c, '#');
                }
            }
        }
        3 => {
            // A pond in the middle.
            let r = 3 + rng.below((rows - 5) as u32) as usize;
            g[r][4] = '#';
            g[r + 1][4] = '#';
        }
        _ => {
            // Ledges: one hole on each side partway down.
            let r = 3 + rng.below((rows - 4) as u32) as usize;
            put(g, r, 1, '#');
        }
    }
}

/// One obstacle of the given kind ('l' log, 's' stone, 'p' seed pod) and
/// hits: logs '1' to '3', stones '4' to '6', seed pods '7' to '9'.
fn piece(kind: char, hits: u32) -> char {
    let h = hits.clamp(1, 3);
    let base = match kind {
        's' => b'4',
        'p' => b'7',
        _ => b'1',
    };
    (base + (h - 1) as u8) as char
}

fn is_pod(ch: char) -> bool {
    matches!(ch, '7' | '8' | '9')
}

fn is_obstacle(ch: char) -> bool {
    ch.is_ascii_digit()
}

/// Pass 2: obstacles. A wall pattern below the open top band, mirrored, with
/// at least 42% of the playable cells left as gems.
fn pass_obstacles(g: &mut [Vec<char>], p: &GenParams, rng: &mut Pcg32) {
    let rows = g.len();
    let top = p.top.clamp(2, 4).min(rows - 3);
    let pattern = rng.below(4);
    let gap: Vec<usize> = (0..rows).map(|_| rng.below(5) as usize).collect();
    for r in top..rows {
        for c in 0..(COLS + 1) / 2 {
            if g[r][c] != '.' {
                continue;
            }
            let wanted = match pattern {
                0 => (r - top) % 2 == 0 && c != gap[r], // bands with a gap
                1 => (r - top) % 3 == 0 || c % 3 == 0,  // chambers
                2 => c % 2 == 0 && (r - top) % 4 != 3,  // pillars
                _ => (r + c) % 2 == 0,                  // checker
            };
            if !wanted || !chance(rng, (p.walls / 0.6).min(1.0)) {
                continue;
            }
            let roll = rng.below(1_000_000) as f64 / 1_000_000.0;
            let mut kind = if roll < p.stone {
                's'
            } else if roll < p.stone + p.pods {
                'p'
            } else {
                'l'
            };
            // Seed pods stand apart: a burst that reaches another pod sets
            // it off, and touching pods go up in one move.
            if kind == 'p' {
                let near = (r.saturating_sub(1)..(r + 2).min(rows))
                    .any(|rr| (c.saturating_sub(1)..(c + 2).min(COLS)).any(|cc| is_pod(g[rr][cc]) || is_pod(g[rr][mirror(cc)])));
                if near || c + 1 >= mirror(c) {
                    kind = 'l';
                }
            }
            put(g, r, c, piece(kind, p.hits));
        }
    }
    // Keep enough gems to match: open up obstacles, lowest-hit first in
    // reading order, until gems are at least 42% of the playable cells.
    let playable = g.iter().flatten().filter(|&&ch| ch != '#').count();
    let floor = (0.42 * playable as f64).ceil() as usize;
    let mut gems = g.iter().flatten().filter(|&&ch| ch == '.').count();
    'open: while gems < floor {
        for r in top..rows {
            for c in 0..(COLS + 1) / 2 {
                if is_obstacle(g[r][c]) && chance(rng, 0.5) {
                    gems += if c == mirror(c) { 1 } else { 2 };
                    put(g, r, c, '.');
                    if gems >= floor {
                        break 'open;
                    }
                }
            }
        }
    }
}

/// Gem cells below the top band, left half and middle column.
fn gem_cells(g: &[Vec<char>], top: usize) -> Vec<(usize, usize)> {
    let mut out = vec![];
    for (r, row) in g.iter().enumerate().skip(top) {
        for c in 0..(COLS + 1) / 2 {
            if row[c] == '.' {
                out.push((r, c));
            }
        }
    }
    out
}

/// Pass 3: moss under some of the gems below the top band.
fn pass_moss(g: &mut [Vec<char>], p: &GenParams, rng: &mut Pcg32) {
    for (r, c) in gem_cells(g, p.top) {
        if chance(rng, p.moss) {
            put(g, r, c, if chance(rng, p.thick_moss) { 'K' } else { 'J' });
        }
    }
}

/// Pass 4: vines on some of the gems left, below the top band.
fn pass_vines(g: &mut [Vec<char>], p: &GenParams, rng: &mut Pcg32) {
    for (r, c) in gem_cells(g, p.top) {
        if chance(rng, p.vines) {
            put(g, r, c, 'V');
        }
    }
}

/// Pass 5: acorns in the top row, hummingbirds anywhere there's a gem.
fn pass_collect(g: &mut [Vec<char>], p: &GenParams, rng: &mut Pcg32) {
    let mut placed = 0;
    let mut tries = 0;
    while placed < p.acorns && tries < 50 {
        tries += 1;
        let c = rng.below(COLS as u32) as usize;
        if g[0][c] == '.' {
            g[0][c] = 'A';
            placed += 1;
        }
    }
    let mut birds = 0;
    tries = 0;
    while birds < p.birds && tries < 100 {
        tries += 1;
        let r = rng.below(g.len() as u32) as usize;
        let c = rng.below(COLS as u32) as usize;
        if g[r][c] == '.' {
            g[r][c] = 'H';
            birds += 1;
        }
    }
}

/// Pass 6: a goal for everything on the board (the rule every level
/// follows), the colors, and the move limit.
fn pass_goals(g: &[Vec<char>], p: &GenParams, seed: u64) -> Level {
    let all: Vec<char> = g.iter().flatten().copied().collect();
    let mut goals = vec![];
    if all.iter().any(|&ch| ch == 'J' || ch == 'K') {
        goals.push(Goal::ClearJelly);
    }
    if all.iter().any(|&ch| is_obstacle(ch) || ch == 'V') {
        goals.push(Goal::BreakBlockers);
    }
    let acorns = all.iter().filter(|&&ch| ch == 'A').count() as u32;
    if acorns + p.acorn_drops > 0 {
        goals.push(Goal::CollectAcorns { count: acorns + p.acorn_drops });
    }
    let birds = all.iter().filter(|&&ch| ch == 'H').count() as u32;
    if birds > 0 {
        goals.push(Goal::CatchHummingbirds { count: birds });
    }
    if goals.is_empty() {
        goals.push(Goal::CollectColor { color: (seed % 4) as u8, count: 30 });
    }
    Level {
        id: 0,
        rows: g.len(),
        cols: COLS,
        colors: p.colors.clamp(4, 5),
        spawn_weights: None,
        moves: p.moves.max(5),
        layout: g.iter().map(|row| row.iter().collect()).collect(),
        goals,
        hammers: None,
        storm_moves: None,
        acorn_drops: if p.acorn_drops > 0 { Some(p.acorn_drops) } else { None },
        start_powerups: None,
    }
}

/// One candidate from one stream: all six passes, then the checks. None if
/// it fails them.
fn candidate(seed: u64, stream: u64, p: &GenParams) -> Option<Level> {
    let mut rng = Pcg32::new(seed, 1000 + stream);
    let rows = p.rows.clamp(8, 11);
    let mut g = vec![vec!['.'; COLS]; rows];
    pass_shape(&mut g, p, &mut rng);
    pass_obstacles(&mut g, p, &mut rng);
    pass_moss(&mut g, p, &mut rng);
    pass_vines(&mut g, p, &mut rng);
    pass_collect(&mut g, p, &mut rng);
    let level = pass_goals(&g, p, seed);
    level.validate().ok()?;
    let game = Game::new(level.clone(), seed).ok()?;
    if game.legal_swaps().is_empty() {
        return None;
    }
    Some(level)
}

/// A level from the generator's passes. The same seed and settings always
/// give the same level. Candidates that fail the checks are drawn again from
/// the next stream; after 50 failures this panics, which the settings in
/// this file never reach.
pub fn generate(seed: u64, p: &GenParams) -> Level {
    for stream in 0..50 {
        if let Some(l) = candidate(seed, stream, p) {
            return l;
        }
    }
    panic!("no playable level from these settings")
}

/// What `tune_moves` found from its bot playouts.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct TuneReport {
    /// Games the bot played and the share it finished within 400 moves.
    pub games: u32,
    pub finished: f64,
    /// The moves each finished game needed, sorted.
    pub moves_needed: Vec<u32>,
    /// The move limit set, and the bot's win rate at that limit.
    pub moves: u32,
    pub bot_win: f64,
}

/// Plays the level `games` times with the skill-`skill` bot and no move
/// limit, then sets the limit so the bot would have won a share `target` of
/// the games, between 15 and 40 moves. The level keeps its layout.
pub fn tune_moves(level: &Level, seed: u64, games: u32, skill: f64, target: f64) -> (Level, TuneReport) {
    let mut free = level.clone();
    free.moves = 400;
    let mut needed = vec![];
    for k in 0..games {
        let (g, _) = bot_play(&free, seed.wrapping_add(k as u64 * 7919), skill, seed ^ (k as u64 + 1));
        if g.status == Status::Won {
            needed.push(g.moves_made);
        }
    }
    needed.sort_unstable();
    let finished = needed.len() as f64 / games.max(1) as f64;
    let want = ((target * games as f64).ceil() as usize).max(1);
    let limit = needed.get(want - 1).copied().unwrap_or(40).clamp(15, 40);
    let wins = needed.iter().filter(|&&m| m <= limit).count();
    let mut out = level.clone();
    out.moves = limit;
    let report = TuneReport {
        games,
        finished,
        moves_needed: needed,
        moves: limit,
        bot_win: wins as f64 / games.max(1) as f64,
    };
    (out, report)
}

/// The web game's "Generate level": a random hard level that the skill-1 bot
/// can finish. It draws hard settings, generates, plays 16 bot games with no
/// limit, and keeps the first level the bot finishes in at least 15 of 16
/// and wins 50% to 75% of the time at a limit of 15 to 40 moves. The limit
/// is set so the bot wins about 60%. The bot plays far better than most
/// players, so these levels are hard for people: Chapter 23 measures how
/// hard, and aims levels at players instead. Returns the level and what the playouts found.
pub fn generate_hard(seed: u64) -> (Level, TuneReport) {
    let mut rng = Pcg32::new(seed, 991);
    let mut last = None;
    for attempt in 0..20u64 {
        let p = GenParams::random_hard(&mut rng);
        let level = generate(seed.wrapping_add(attempt * 104_729), &p);
        let (tuned, report) = tune_moves(&level, seed ^ attempt, 16, 1.0, 0.6);
        // Clamping the limit to 15..40 can leave the bot far from 60%, so
        // check its win rate at the limit, not the limit.
        if report.finished >= 15.0 / 16.0 && (0.5..=0.75).contains(&report.bot_win) {
            return (tuned, report);
        }
        last = Some((tuned, report));
    }
    last.expect("at least one attempt")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generated_levels_load_and_have_goals_for_their_boards() {
        for seed in 0..40 {
            let mut rng = Pcg32::new(seed, 5);
            let p = GenParams::random_hard(&mut rng);
            let l = generate(seed, &p);
            assert_eq!(l.cols, 9);
            assert!((8..=11).contains(&l.rows));
            let g = Game::new(l.clone(), 1).unwrap();
            assert!(!g.legal_swaps().is_empty());
            let all: String = l.layout.concat();
            let has = |f: &dyn Fn(char) -> bool| all.chars().any(f);
            if has(&|c| c == 'J' || c == 'K') {
                assert!(l.goals.contains(&Goal::ClearJelly));
            }
            if has(&|c| c.is_ascii_digit() || c == 'V') {
                assert!(l.goals.contains(&Goal::BreakBlockers));
            }
            // Mirrored left to right.
            for row in &l.layout {
                let r: Vec<char> = row.chars().collect();
                for c in 0..9 {
                    let (a, b) = (r[c], r[8 - c]);
                    if a != 'A' && a != 'H' && b != 'A' && b != 'H' {
                        assert_eq!(a, b, "{row}");
                    }
                }
            }
        }
    }

    #[test]
    fn the_same_seed_gives_the_same_level() {
        let p = GenParams::default();
        assert_eq!(generate(7, &p), generate(7, &p));
        assert_ne!(generate(7, &p), generate(8, &p));
    }

    #[test]
    fn hard_levels_are_finished_by_the_bot() {
        for seed in [0, 3, 9] {
            let (l, r) = generate_hard(seed);
            assert!(r.finished >= 15.0 / 16.0, "{seed}: {r:?}");
            assert!((0.5..=0.75).contains(&r.bot_win), "{seed}: {r:?}");
            assert_eq!(l.moves, r.moves);
            assert!((15..=40).contains(&l.moves));
        }
    }
}

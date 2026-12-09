//! The game state and the rules that resolve a move. See engine/RULES.md.

use std::collections::{BTreeMap, BTreeSet, VecDeque};

use serde::{Deserialize, Serialize};

use crate::level::{Goal, Level};
use crate::rng::Pcg32;

/// Bumped whenever a rule change can change the result of a replay.
pub const RULES_VERSION: u32 = 3;

/// Color value of a bomb, rainbow or propeller, which have no color.
pub const NO_COLOR: u8 = 255;

/// Stream constant for the PCG32 generator.
const RNG_STREAM: u64 = 54;

const MAX_CASCADES: u32 = 1000;

/// A bomb clears the square of cells within this distance: 1 means 3x3.
pub const BOMB_RADIUS: usize = 1;
const MAX_SHUFFLE_TRIES: u32 = 100;

pub type Pos = [u8; 2]; // [row, col]

/// Cells to clear, specials used up by a combination, rainbow target colors
/// and propeller payloads, for the first cascade of a combination or hammer.
type FirstClear = (
    BTreeSet<(usize, usize)>,
    BTreeSet<(usize, usize)>,
    BTreeMap<(usize, usize), u8>,
    BTreeMap<(usize, usize), Special>,
);

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Special {
    None,
    LineRow,
    LineCol,
    Bomb,
    Rainbow,
    Propeller,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Tile {
    pub color: u8,
    pub special: Special,
}

impl Tile {
    fn normal(color: u8) -> Tile {
        Tile {
            color,
            special: Special::None,
        }
    }
    fn is_special(&self) -> bool {
        self.special != Special::None
    }
    /// Bombs, rainbows and propellers have no color and go off when swapped.
    fn is_colorless(&self) -> bool {
        matches!(
            self.special,
            Special::Bomb | Special::Rainbow | Special::Propeller
        )
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Cell {
    pub playable: bool,
    pub jelly: u8,
    pub tile: Option<Tile>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Status {
    InProgress,
    Won,
    Lost,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Move {
    Swap { a: Pos, b: Pos },
    Hammer { cell: Pos },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct ClearedTile {
    pub cell: Pos,
    pub color: u8,
    pub special: Special,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Event {
    Swapped {
        a: Pos,
        b: Pos,
    },
    Hammered {
        cell: Pos,
    },
    Matched {
        cascade: u32,
        color: u8,
        cells: Vec<Pos>,
    },
    SpecialCreated {
        cascade: u32,
        cell: Pos,
        special: Special,
        color: u8,
    },
    SpecialActivated {
        cascade: u32,
        cell: Pos,
        special: Special,
        target_color: Option<u8>,
    },
    Cleared {
        cascade: u32,
        tiles: Vec<ClearedTile>,
    },
    JellyHit {
        cell: Pos,
        strength: u8,
    },
    Fell {
        from: Pos,
        to: Pos,
    },
    Spawned {
        cell: Pos,
        color: u8,
    },
    /// A propeller flew from its cell to a target, carrying `payload` (a
    /// special swapped into it, or `none`).
    PropellerLaunched {
        cascade: u32,
        from: Pos,
        to: Pos,
        payload: Special,
    },
    CascadeEnd {
        cascade: u32,
    },
    Shuffled {
        tiles: Vec<ClearedTile>,
    },
    MoveEnd {
        moves_left: u32,
        score: u64,
        status: Status,
    },
}

#[derive(Clone, Debug)]
struct Run {
    cells: Vec<(usize, usize)>,
    horizontal: bool,
    /// A 2x2 square rather than a straight run.
    square: bool,
    color: u8,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Game {
    pub level: Level,
    pub rows: usize,
    pub cols: usize,
    pub cells: Vec<Cell>,
    pub moves_left: u32,
    pub moves_made: u32,
    pub score: u64,
    pub collected: Vec<u32>,
    pub status: Status,
    pub rules_version: u32,
    rng: Pcg32,
    weights: Vec<u32>,
}

impl Game {
    // ------------------------------------------------------------ setup

    pub fn new(level: Level, seed: u64) -> Result<Game, String> {
        level.validate()?;
        let (rows, cols) = (level.rows, level.cols);
        let mut cells = Vec::with_capacity(rows * cols);
        for r in 0..rows {
            for c in 0..cols {
                let (playable, jelly) = level.cell_spec(r, c);
                cells.push(Cell {
                    playable,
                    jelly,
                    tile: None,
                });
            }
        }
        let mut game = Game {
            weights: level.weights(),
            collected: vec![0; level.colors as usize],
            moves_left: level.moves,
            moves_made: 0,
            score: 0,
            status: Status::InProgress,
            rules_version: RULES_VERSION,
            rng: Pcg32::new(seed, RNG_STREAM),
            rows,
            cols,
            cells,
            level,
        };
        game.fill_without_matches();
        if game.legal_swaps().is_empty() {
            game.shuffle();
        }
        Ok(game)
    }

    pub fn from_json(json: &str) -> Result<Game, String> {
        serde_json::from_str(json).map_err(|e| format!("bad game JSON: {e}"))
    }

    pub fn to_json(&self) -> String {
        serde_json::to_string(self).expect("game state serializes")
    }

    // ------------------------------------------------------------ helpers

    fn idx(&self, r: usize, c: usize) -> usize {
        r * self.cols + c
    }

    pub fn tile(&self, r: usize, c: usize) -> Option<Tile> {
        self.cells[self.idx(r, c)].tile
    }

    fn set_tile(&mut self, r: usize, c: usize, t: Option<Tile>) {
        let i = self.idx(r, c);
        self.cells[i].tile = t;
    }

    fn in_bounds(&self, p: Pos) -> bool {
        (p[0] as usize) < self.rows && (p[1] as usize) < self.cols
    }

    fn pos(r: usize, c: usize) -> Pos {
        [r as u8, c as u8]
    }

    fn color_at(&self, r: usize, c: usize) -> Option<u8> {
        self.tile(r, c)
            .map(|t| t.color)
            .filter(|&col| col != NO_COLOR)
    }

    fn draw_color(&mut self) -> u8 {
        let total: u32 = self.weights.iter().sum();
        let mut x = self.rng.below(total);
        for (color, &w) in self.weights.iter().enumerate() {
            if x < w {
                return color as u8;
            }
            x -= w;
        }
        unreachable!("weights cover the drawn value")
    }

    /// Would placing `color` at (r, c) complete a run of 3 with the two
    /// cells to its left or the two cells above it, or a 2x2 square with the
    /// cells above and to the left?
    fn completes_match_up_left(&self, r: usize, c: usize, color: u8) -> bool {
        let same = |rr: usize, cc: usize| self.color_at(rr, cc) == Some(color);
        (c >= 2 && same(r, c - 1) && same(r, c - 2))
            || (r >= 2 && same(r - 1, c) && same(r - 2, c))
            || (r >= 1 && c >= 1 && same(r - 1, c - 1) && same(r - 1, c) && same(r, c - 1))
    }

    /// Fills every playable cell, row by row, redrawing colors that would
    /// complete a match.
    fn fill_without_matches(&mut self) {
        for r in 0..self.rows {
            for c in 0..self.cols {
                if !self.cells[self.idx(r, c)].playable {
                    continue;
                }
                let mut color = self.draw_color();
                let mut tries = 0;
                while self.completes_match_up_left(r, c, color) && tries < 100 {
                    color = self.draw_color();
                    tries += 1;
                }
                self.set_tile(r, c, Some(Tile::normal(color)));
            }
        }
    }

    // ------------------------------------------------------------ legality

    /// Length of the same-color line through (r, c) in each direction.
    fn makes_run_at(&self, r: usize, c: usize) -> bool {
        let Some(color) = self.color_at(r, c) else {
            return false;
        };
        let same = |rr: isize, cc: isize| -> bool {
            rr >= 0
                && cc >= 0
                && (rr as usize) < self.rows
                && (cc as usize) < self.cols
                && self.color_at(rr as usize, cc as usize) == Some(color)
        };
        let count = |dr: isize, dc: isize| -> usize {
            let mut n = 0;
            let (mut rr, mut cc) = (r as isize + dr, c as isize + dc);
            while same(rr, cc) {
                n += 1;
                rr += dr;
                cc += dc;
            }
            n
        };
        count(0, -1) + count(0, 1) + 1 >= 3 || count(-1, 0) + count(1, 0) + 1 >= 3
    }

    /// Is (r, c) part of a 2x2 square of one color?
    fn makes_square_at(&self, r: usize, c: usize) -> bool {
        let Some(color) = self.color_at(r, c) else {
            return false;
        };
        for top in r.saturating_sub(1)..=r {
            for left in c.saturating_sub(1)..=c {
                if top + 1 < self.rows
                    && left + 1 < self.cols
                    && [
                        (top, left),
                        (top, left + 1),
                        (top + 1, left),
                        (top + 1, left + 1),
                    ]
                    .iter()
                    .all(|&(rr, cc)| self.color_at(rr, cc) == Some(color))
                {
                    return true;
                }
            }
        }
        false
    }

    fn is_legal_swap(&self, a: Pos, b: Pos) -> bool {
        if !self.in_bounds(a) || !self.in_bounds(b) {
            return false;
        }
        let (ar, ac, br, bc) = (a[0] as usize, a[1] as usize, b[0] as usize, b[1] as usize);
        if ar.abs_diff(br) + ac.abs_diff(bc) != 1 {
            return false;
        }
        let (Some(ta), Some(tb)) = (self.tile(ar, ac), self.tile(br, bc)) else {
            return false;
        };
        if ta.is_colorless() || tb.is_colorless() {
            return true;
        }
        if ta.is_special() && tb.is_special() {
            return true;
        }
        if ta.color == tb.color {
            return false; // swapping identical colors changes nothing
        }
        let mut probe = self.clone_board_only();
        probe.set_tile(ar, ac, Some(tb));
        probe.set_tile(br, bc, Some(ta));
        probe.makes_run_at(ar, ac)
            || probe.makes_run_at(br, bc)
            || probe.makes_square_at(ar, ac)
            || probe.makes_square_at(br, bc)
    }

    /// A lightweight copy used to test swaps.
    fn clone_board_only(&self) -> Game {
        self.clone()
    }

    /// Legal swaps, scanning cells row by row and trying the right and
    /// down neighbor of each.
    pub fn legal_swaps(&self) -> Vec<Move> {
        let mut out = Vec::new();
        for r in 0..self.rows {
            for c in 0..self.cols {
                let a = Self::pos(r, c);
                if c + 1 < self.cols && self.is_legal_swap(a, Self::pos(r, c + 1)) {
                    out.push(Move::Swap {
                        a,
                        b: Self::pos(r, c + 1),
                    });
                }
                if r + 1 < self.rows && self.is_legal_swap(a, Self::pos(r + 1, c)) {
                    out.push(Move::Swap {
                        a,
                        b: Self::pos(r + 1, c),
                    });
                }
            }
        }
        out
    }

    /// Legal swaps followed by a hammer on every tile.
    pub fn legal_moves(&self) -> Vec<Move> {
        let mut out = self.legal_swaps();
        for r in 0..self.rows {
            for c in 0..self.cols {
                if self.tile(r, c).is_some() {
                    out.push(Move::Hammer {
                        cell: Self::pos(r, c),
                    });
                }
            }
        }
        out
    }

    pub fn is_legal(&self, mv: &Move) -> bool {
        if self.status != Status::InProgress {
            return false;
        }
        match *mv {
            Move::Swap { a, b } => self.is_legal_swap(a, b),
            Move::Hammer { cell } => {
                self.in_bounds(cell) && self.tile(cell[0] as usize, cell[1] as usize).is_some()
            }
        }
    }

    // ------------------------------------------------------------ matching

    /// Matches: runs of 3+ same-color tiles (rows top to bottom, then
    /// columns left to right), then 2x2 squares (by top-left cell, rows top
    /// to bottom).
    fn find_runs(&self) -> Vec<Run> {
        let mut runs = Vec::new();
        for r in 0..self.rows {
            let mut c = 0;
            while c < self.cols {
                let Some(color) = self.color_at(r, c) else {
                    c += 1;
                    continue;
                };
                let mut end = c + 1;
                while end < self.cols && self.color_at(r, end) == Some(color) {
                    end += 1;
                }
                if end - c >= 3 {
                    runs.push(Run {
                        cells: (c..end).map(|cc| (r, cc)).collect(),
                        horizontal: true,
                        square: false,
                        color,
                    });
                }
                c = end;
            }
        }
        for c in 0..self.cols {
            let mut r = 0;
            while r < self.rows {
                let Some(color) = self.color_at(r, c) else {
                    r += 1;
                    continue;
                };
                let mut end = r + 1;
                while end < self.rows && self.color_at(end, c) == Some(color) {
                    end += 1;
                }
                if end - r >= 3 {
                    runs.push(Run {
                        cells: (r..end).map(|rr| (rr, c)).collect(),
                        horizontal: false,
                        square: false,
                        color,
                    });
                }
                r = end;
            }
        }
        for r in 0..self.rows.saturating_sub(1) {
            for c in 0..self.cols.saturating_sub(1) {
                let Some(color) = self.color_at(r, c) else {
                    continue;
                };
                let cells = vec![(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)];
                if cells
                    .iter()
                    .all(|&(rr, cc)| self.color_at(rr, cc) == Some(color))
                {
                    runs.push(Run {
                        cells,
                        horizontal: false,
                        square: true,
                        color,
                    });
                }
            }
        }
        runs
    }

    /// Groups runs that share a cell into shapes and decides which special,
    /// if any, each shape creates and where. Returns cell -> (special, color).
    fn plan_specials(
        &self,
        runs: &[Run],
        swapped: &[(usize, usize)],
    ) -> BTreeMap<(usize, usize), (Special, u8)> {
        // Union runs that share a cell; the lowest run index is the root.
        let n = runs.len();
        let mut parent: Vec<usize> = (0..n).collect();
        fn root(parent: &mut [usize], mut i: usize) -> usize {
            while parent[i] != i {
                parent[i] = parent[parent[i]];
                i = parent[i];
            }
            i
        }
        for i in 0..n {
            for j in i + 1..n {
                if runs[i].cells.iter().any(|c| runs[j].cells.contains(c)) {
                    let (a, b) = (root(&mut parent, i), root(&mut parent, j));
                    if a != b {
                        parent[a.max(b)] = a.min(b);
                    }
                }
            }
        }
        let mut shapes: BTreeMap<usize, Vec<usize>> = BTreeMap::new();
        for i in 0..n {
            let r = root(&mut parent, i);
            shapes.entry(r).or_default().push(i);
        }

        let mut plan = BTreeMap::new();
        for members in shapes.values() {
            let lines: Vec<&Run> = members
                .iter()
                .map(|&m| &runs[m])
                .filter(|r| !r.square)
                .collect();
            // The longest straight run, ties to the first found.
            let mut longest: Option<&Run> = None;
            for &run in &lines {
                if longest.is_none_or(|l| run.cells.len() > l.cells.len()) {
                    longest = Some(run);
                }
            }
            let len = longest.map_or(0, |l| l.cells.len());
            // The first cell where a horizontal and a vertical run cross.
            let mut cross = None;
            'outer: for (k, a) in lines.iter().enumerate() {
                for b in &lines[k + 1..] {
                    if a.horizontal != b.horizontal {
                        if let Some(&c) = a.cells.iter().find(|c| b.cells.contains(c)) {
                            cross = Some(c);
                            break 'outer;
                        }
                    }
                }
            }
            let first_square = members.iter().map(|&m| &runs[m]).find(|r| r.square);
            let (special, default_cell) = if let (true, Some(l)) = (len >= 5, longest) {
                (Special::Rainbow, l.cells[(len - 1) / 2])
            } else if let Some(c) = cross {
                // T, L or plus shape.
                (Special::Bomb, c)
            } else if let (true, Some(l)) = (len == 4, longest) {
                let dir = if l.horizontal {
                    Special::LineRow
                } else {
                    Special::LineCol
                };
                (dir, l.cells[(len - 1) / 2])
            } else if let Some(sq) = first_square {
                // A 2x2 square: the propeller goes at its top-left cell.
                (Special::Propeller, sq.cells[0])
            } else {
                continue;
            };
            let in_shape = |p: &(usize, usize)| members.iter().any(|&m| runs[m].cells.contains(p));
            let cell = swapped
                .iter()
                .copied()
                .find(|p| in_shape(p))
                .unwrap_or(default_cell);
            let color = match special {
                Special::LineRow | Special::LineCol => longest.map_or(NO_COLOR, |l| l.color),
                _ => NO_COLOR,
            };
            plan.insert(cell, (special, color));
        }
        plan
    }

    fn most_common_color(&self, excluding: &BTreeSet<(usize, usize)>) -> Option<u8> {
        let mut counts = vec![0u32; self.level.colors as usize];
        for r in 0..self.rows {
            for c in 0..self.cols {
                if excluding.contains(&(r, c)) {
                    continue;
                }
                if let Some(color) = self.color_at(r, c) {
                    counts[color as usize] += 1;
                }
            }
        }
        let best = *counts.iter().max()?;
        if best == 0 {
            return None;
        }
        counts.iter().position(|&n| n == best).map(|i| i as u8)
    }

    /// Cells a line or bomb clears when it goes off at (r, c).
    fn effect_cells(&self, special: Special, r: usize, c: usize) -> Vec<(usize, usize)> {
        match special {
            Special::LineRow => (0..self.cols).map(|cc| (r, cc)).collect(),
            Special::LineCol => (0..self.rows).map(|rr| (rr, c)).collect(),
            Special::Bomb => {
                let mut out = Vec::new();
                for rr in r.saturating_sub(BOMB_RADIUS)..=(r + BOMB_RADIUS).min(self.rows - 1) {
                    for cc in c.saturating_sub(BOMB_RADIUS)..=(c + BOMB_RADIUS).min(self.cols - 1) {
                        out.push((rr, cc));
                    }
                }
                out
            }
            _ => vec![(r, c)],
        }
    }

    /// Where a propeller flies. Candidates are tiles not already being
    /// cleared. Jelly scores highest (more for stronger jelly) while the
    /// level has jelly left, then tiles of a color still to collect, then any
    /// tile. Ties are broken with the game's random number generator.
    fn propeller_target(&mut self, exclude: &BTreeSet<(usize, usize)>) -> Option<(usize, usize)> {
        let jelly_goal = self
            .level
            .goals
            .iter()
            .any(|g| matches!(g, Goal::ClearJelly));
        let collect: Vec<u8> = self
            .level
            .goals
            .iter()
            .filter_map(|g| match *g {
                Goal::CollectColor { color, count } if self.collected[color as usize] < count => {
                    Some(color)
                }
                _ => None,
            })
            .collect();
        let mut best = 0u32;
        let mut candidates = Vec::new();
        for r in 0..self.rows {
            for c in 0..self.cols {
                let cell = &self.cells[self.idx(r, c)];
                let Some(t) = cell.tile else { continue };
                if exclude.contains(&(r, c)) {
                    continue;
                }
                let score = if jelly_goal && cell.jelly > 0 {
                    2 + cell.jelly as u32
                } else if collect.contains(&t.color) {
                    2
                } else {
                    1
                };
                if score > best {
                    best = score;
                    candidates.clear();
                }
                if score == best {
                    candidates.push((r, c));
                }
            }
        }
        if candidates.is_empty() {
            return None;
        }
        let k = self.rng.below(candidates.len() as u32) as usize;
        Some(candidates[k])
    }

    /// Adds the cells hit by activated specials until nothing new is hit.
    #[allow(clippy::too_many_arguments)]
    fn expand_activations(
        &mut self,
        clear: &mut BTreeSet<(usize, usize)>,
        protected: &BTreeSet<(usize, usize)>,
        used_up: &BTreeSet<(usize, usize)>,
        rainbow_targets: &BTreeMap<(usize, usize), u8>,
        payloads: &BTreeMap<(usize, usize), Special>,
        cascade: u32,
        events: &mut Vec<Event>,
    ) {
        let mut activated: BTreeSet<(usize, usize)> = used_up.clone();
        let mut queue: VecDeque<(usize, usize)> = clear.iter().copied().collect();
        while let Some((r, c)) = queue.pop_front() {
            let Some(tile) = self.tile(r, c) else {
                continue;
            };
            if !tile.is_special() || activated.contains(&(r, c)) {
                continue;
            }
            activated.insert((r, c));
            let mut hits: Vec<(usize, usize)> = Vec::new();
            let mut target = None;
            let mut later = Vec::new();
            match tile.special {
                Special::LineRow | Special::LineCol | Special::Bomb => {
                    hits = self.effect_cells(tile.special, r, c);
                }
                Special::Rainbow => {
                    target = rainbow_targets
                        .get(&(r, c))
                        .copied()
                        .or_else(|| self.most_common_color(clear));
                    if let Some(t) = target {
                        for rr in 0..self.rows {
                            for cc in 0..self.cols {
                                if self.color_at(rr, cc) == Some(t) {
                                    hits.push((rr, cc));
                                }
                            }
                        }
                    }
                }
                Special::Propeller => {
                    // Clear the plus shape around itself, then fly.
                    hits.push((r, c));
                    if r > 0 {
                        hits.push((r - 1, c));
                    }
                    if r + 1 < self.rows {
                        hits.push((r + 1, c));
                    }
                    if c > 0 {
                        hits.push((r, c - 1));
                    }
                    if c + 1 < self.cols {
                        hits.push((r, c + 1));
                    }
                    let payload = payloads.get(&(r, c)).copied().unwrap_or(Special::None);
                    let flights = if payload == Special::Propeller { 2 } else { 1 };
                    for _ in 0..flights {
                        let mut exclude: BTreeSet<_> = clear.iter().copied().collect();
                        exclude.extend(hits.iter().copied());
                        exclude.extend(protected.iter().copied());
                        let Some(to) = self.propeller_target(&exclude) else {
                            break;
                        };
                        later.push(Event::PropellerLaunched {
                            cascade,
                            from: Self::pos(r, c),
                            to: Self::pos(to.0, to.1),
                            payload,
                        });
                        if matches!(payload, Special::LineRow | Special::LineCol | Special::Bomb) {
                            later.push(Event::SpecialActivated {
                                cascade,
                                cell: Self::pos(to.0, to.1),
                                special: payload,
                                target_color: None,
                            });
                            hits.extend(self.effect_cells(payload, to.0, to.1));
                        } else {
                            hits.push(to);
                        }
                    }
                }
                Special::None => {}
            }
            events.push(Event::SpecialActivated {
                cascade,
                cell: Self::pos(r, c),
                special: tile.special,
                target_color: target,
            });
            events.extend(later);
            for h in hits {
                if self.tile(h.0, h.1).is_some() && !protected.contains(&h) && clear.insert(h) {
                    queue.push_back(h);
                }
            }
        }
    }

    // ------------------------------------------------------------ resolution

    /// Clears tiles, hits jelly, places new specials, then applies gravity
    /// and refills. One cascade.
    fn clear_and_refill(
        &mut self,
        clear: &BTreeSet<(usize, usize)>,
        created: &BTreeMap<(usize, usize), (Special, u8)>,
        cascade: u32,
        events: &mut Vec<Event>,
    ) {
        let mut tiles = Vec::new();
        for &(r, c) in clear {
            let Some(t) = self.tile(r, c) else { continue };
            tiles.push(ClearedTile {
                cell: Self::pos(r, c),
                color: t.color,
                special: t.special,
            });
            if t.color != NO_COLOR {
                self.collected[t.color as usize] += 1;
            }
            self.score += 10 * cascade as u64;
            self.set_tile(r, c, None);
        }
        if !tiles.is_empty() {
            events.push(Event::Cleared { cascade, tiles });
        }
        for &(r, c) in clear {
            let i = self.idx(r, c);
            if self.cells[i].jelly > 0 {
                self.cells[i].jelly -= 1;
                events.push(Event::JellyHit {
                    cell: Self::pos(r, c),
                    strength: self.cells[i].jelly,
                });
            }
        }
        for (&(r, c), &(special, color)) in created {
            self.set_tile(r, c, Some(Tile { color, special }));
            self.score += 50;
            events.push(Event::SpecialCreated {
                cascade,
                cell: Self::pos(r, c),
                special,
                color,
            });
        }
        self.gravity(events);
        self.refill(events);
        events.push(Event::CascadeEnd { cascade });
    }

    fn gravity(&mut self, events: &mut Vec<Event>) {
        for c in 0..self.cols {
            let playable: Vec<usize> = (0..self.rows)
                .rev()
                .filter(|&r| self.cells[self.idx(r, c)].playable)
                .collect();
            let tiles: Vec<(usize, Tile)> = playable
                .iter()
                .filter_map(|&r| self.tile(r, c).map(|t| (r, t)))
                .collect();
            for &r in &playable {
                self.set_tile(r, c, None);
            }
            for (k, (from_r, t)) in tiles.into_iter().enumerate() {
                let to_r = playable[k];
                self.set_tile(to_r, c, Some(t));
                if to_r != from_r {
                    events.push(Event::Fell {
                        from: Self::pos(from_r, c),
                        to: Self::pos(to_r, c),
                    });
                }
            }
        }
    }

    fn refill(&mut self, events: &mut Vec<Event>) {
        for c in 0..self.cols {
            for r in (0..self.rows).rev() {
                let i = self.idx(r, c);
                if self.cells[i].playable && self.cells[i].tile.is_none() {
                    let color = self.draw_color();
                    self.cells[i].tile = Some(Tile::normal(color));
                    events.push(Event::Spawned {
                        cell: Self::pos(r, c),
                        color,
                    });
                }
            }
        }
    }

    /// Shuffles normal tiles until the board has a legal swap and no
    /// matches. Returns false if it had to fall back to redrawing.
    fn shuffle(&mut self) -> bool {
        let positions: Vec<(usize, usize)> = (0..self.rows)
            .flat_map(|r| (0..self.cols).map(move |c| (r, c)))
            .filter(|&(r, c)| matches!(self.tile(r, c), Some(t) if !t.is_special()))
            .collect();
        for _ in 0..MAX_SHUFFLE_TRIES {
            let mut colors: Vec<u8> = positions
                .iter()
                .map(|&(r, c)| self.tile(r, c).unwrap().color)
                .collect();
            for i in (1..colors.len()).rev() {
                let j = self.rng.below(i as u32 + 1) as usize;
                colors.swap(i, j);
            }
            for (k, &(r, c)) in positions.iter().enumerate() {
                self.set_tile(r, c, Some(Tile::normal(colors[k])));
            }
            if self.find_runs().is_empty() && !self.legal_swaps().is_empty() {
                return true;
            }
        }
        // Fall back: redraw the normal tiles until the board is playable.
        for _ in 0..MAX_SHUFFLE_TRIES {
            for &(r, c) in &positions {
                self.set_tile(r, c, None);
            }
            for &(r, c) in &positions {
                let mut color = self.draw_color();
                let mut tries = 0;
                while self.completes_match_up_left(r, c, color) && tries < 100 {
                    color = self.draw_color();
                    tries += 1;
                }
                self.set_tile(r, c, Some(Tile::normal(color)));
            }
            if self.find_runs().is_empty() && !self.legal_swaps().is_empty() {
                break;
            }
        }
        false
    }

    pub fn goals_met(&self) -> bool {
        self.level.goals.iter().all(|g| match *g {
            Goal::ClearJelly => self.cells.iter().all(|c| c.jelly == 0),
            Goal::CollectColor { color, count } => self.collected[color as usize] >= count,
            Goal::Score { score } => self.score >= score,
        })
    }

    /// Step 2: what a swap involving specials clears before any matching.
    /// `a` is where the second tile now is, `b` where the first tile landed.
    fn combination(
        &self,
        ta: Tile,
        tb: Tile,
        a: (usize, usize),
        b: (usize, usize),
    ) -> Option<FirstClear> {
        let both: BTreeSet<_> = [a, b].into_iter().collect();
        let existing = |cells: BTreeSet<(usize, usize)>| -> BTreeSet<(usize, usize)> {
            cells
                .into_iter()
                .filter(|&(r, c)| self.tile(r, c).is_some())
                .collect()
        };
        let (cr, cc) = b;
        let near = |d: usize| -> BTreeSet<(usize, usize)> {
            let mut out = BTreeSet::new();
            for r in cr.saturating_sub(d)..=(cr + d).min(self.rows - 1) {
                for c in cc.saturating_sub(d)..=(cc + d).min(self.cols - 1) {
                    out.insert((r, c));
                }
            }
            out
        };
        match (ta.special, tb.special) {
            (Special::Rainbow, Special::Rainbow) => {
                let all = (0..self.rows)
                    .flat_map(|r| (0..self.cols).map(move |c| (r, c)))
                    .collect();
                Some((existing(all), both, BTreeMap::new(), BTreeMap::new()))
            }
            (Special::Rainbow, _) | (_, Special::Rainbow) => {
                // The rainbow targets the other tile's color (most common color
                // if the other tile is a bomb). Another special is used up.
                let (rainbow_cell, other, other_cell) = if ta.special == Special::Rainbow {
                    (b, tb, a)
                } else {
                    (a, ta, b)
                };
                let mut targets = BTreeMap::new();
                if other.color != NO_COLOR {
                    targets.insert(rainbow_cell, other.color);
                }
                let mut used = BTreeSet::new();
                if other.is_special() {
                    used.insert(other_cell);
                }
                Some((both, used, targets, BTreeMap::new()))
            }
            (Special::Propeller, _) | (_, Special::Propeller) => {
                // A propeller carries the other special to its target.
                let (prop_cell, other, other_cell) = if ta.special == Special::Propeller {
                    (b, tb, a)
                } else {
                    (a, ta, b)
                };
                if other.is_special() {
                    let payloads = [(prop_cell, other.special)].into_iter().collect();
                    let used = [other_cell].into_iter().collect();
                    Some((both, used, BTreeMap::new(), payloads))
                } else {
                    let clear = [prop_cell].into_iter().collect();
                    Some((clear, BTreeSet::new(), BTreeMap::new(), BTreeMap::new()))
                }
            }
            (s1, s2) if s1 != Special::None && s2 != Special::None => {
                let bombs = (s1 == Special::Bomb) as u8 + (s2 == Special::Bomb) as u8;
                let clear = match bombs {
                    // Bomb + bomb: a 5x5 square.
                    2 => near(2 * BOMB_RADIUS),
                    // Bomb + line: three rows and three columns.
                    1 => {
                        let mut out = BTreeSet::new();
                        for r in cr.saturating_sub(1)..=(cr + 1).min(self.rows - 1) {
                            out.extend((0..self.cols).map(|c| (r, c)));
                        }
                        for c in cc.saturating_sub(1)..=(cc + 1).min(self.cols - 1) {
                            out.extend((0..self.rows).map(|r| (r, c)));
                        }
                        out
                    }
                    // Line + line: one row and one column.
                    _ => {
                        let mut out: BTreeSet<_> = (0..self.cols).map(|c| (cr, c)).collect();
                        out.extend((0..self.rows).map(|r| (r, cc)));
                        out
                    }
                };
                Some((existing(clear), both, BTreeMap::new(), BTreeMap::new()))
            }
            (Special::Bomb, Special::None) => Some((
                [b].into_iter().collect(),
                BTreeSet::new(),
                BTreeMap::new(),
                BTreeMap::new(),
            )),
            (Special::None, Special::Bomb) => Some((
                [a].into_iter().collect(),
                BTreeSet::new(),
                BTreeMap::new(),
                BTreeMap::new(),
            )),
            _ => None,
        }
    }

    /// Plays one move and returns its events in order. Errors if the move is
    /// illegal or the game is over; the state is unchanged in that case.
    pub fn step(&mut self, mv: &Move) -> Result<Vec<Event>, String> {
        if self.status != Status::InProgress {
            return Err("the game is over".into());
        }
        if !self.is_legal(mv) {
            return Err(format!("illegal move: {mv:?}"));
        }
        let mut events = Vec::new();
        let mut cascade = 1u32;
        let mut swapped: Vec<(usize, usize)> = Vec::new();

        // Steps 1 and 2: the move itself, and combinations.
        let mut first: Option<FirstClear>;
        match *mv {
            Move::Swap { a, b } => {
                let (ar, ac, br, bc) = (a[0] as usize, a[1] as usize, b[0] as usize, b[1] as usize);
                let ta = self.tile(ar, ac).unwrap();
                let tb = self.tile(br, bc).unwrap();
                self.set_tile(ar, ac, Some(tb));
                self.set_tile(br, bc, Some(ta));
                events.push(Event::Swapped { a, b });
                swapped = vec![(br, bc), (ar, ac)]; // first tile now at b, second at a
                first = self.combination(ta, tb, (ar, ac), (br, bc));
            }
            Move::Hammer { cell } => {
                events.push(Event::Hammered { cell });
                let clear: BTreeSet<_> =
                    [(cell[0] as usize, cell[1] as usize)].into_iter().collect();
                first = Some((clear, BTreeSet::new(), BTreeMap::new(), BTreeMap::new()));
            }
        }

        // Steps 3 to 8, once per cascade.
        loop {
            let (mut clear, protected, used, targets, payloads, created);
            if let Some((c0, used0, targets0, payloads0)) = first.take() {
                clear = c0;
                protected = BTreeSet::new();
                used = used0;
                targets = targets0;
                payloads = payloads0;
                created = BTreeMap::new();
            } else {
                let runs = self.find_runs();
                if runs.is_empty() {
                    break;
                }
                for run in &runs {
                    events.push(Event::Matched {
                        cascade,
                        color: run.color,
                        cells: run.cells.iter().map(|&(r, c)| Self::pos(r, c)).collect(),
                    });
                }
                let sw: &[(usize, usize)] = if cascade == 1 { &swapped } else { &[] };
                created = self.plan_specials(&runs, sw);
                protected = created.keys().copied().collect();
                clear = runs.iter().flat_map(|r| r.cells.iter().copied()).collect();
                clear.retain(|p| !protected.contains(p));
                used = BTreeSet::new();
                targets = BTreeMap::new();
                payloads = BTreeMap::new();
            }
            self.expand_activations(
                &mut clear,
                &protected,
                &used,
                &targets,
                &payloads,
                cascade,
                &mut events,
            );
            self.clear_and_refill(&clear, &created, cascade, &mut events);
            cascade += 1;
            if cascade > MAX_CASCADES {
                break;
            }
        }

        // Step 9: shuffle if stuck.
        if self.legal_swaps().is_empty() {
            self.shuffle();
            let tiles = (0..self.rows)
                .flat_map(|r| (0..self.cols).map(move |c| (r, c)))
                .filter_map(|(r, c)| {
                    self.tile(r, c).map(|t| ClearedTile {
                        cell: Self::pos(r, c),
                        color: t.color,
                        special: t.special,
                    })
                })
                .collect();
            events.push(Event::Shuffled { tiles });
        }

        // Step 10: end of move.
        self.moves_left -= 1;
        self.moves_made += 1;
        if self.goals_met() {
            self.status = Status::Won;
        } else if self.moves_left == 0 {
            self.status = Status::Lost;
        }
        events.push(Event::MoveEnd {
            moves_left: self.moves_left,
            score: self.score,
            status: self.status,
        });
        Ok(events)
    }

    // ------------------------------------------------------------ views

    /// FNV-1a hash of everything that affects future play, for replay tests.
    pub fn state_hash(&self) -> u64 {
        let mut h: u64 = 0xcbf29ce484222325;
        let mut feed = |x: u64| {
            for b in x.to_le_bytes() {
                h ^= b as u64;
                h = h.wrapping_mul(0x100000001b3);
            }
        };
        feed(self.rules_version as u64);
        feed(self.rows as u64);
        feed(self.cols as u64);
        for cell in &self.cells {
            feed(cell.playable as u64);
            feed(cell.jelly as u64);
            match cell.tile {
                Some(t) => {
                    feed(t.color as u64);
                    feed(t.special as u64 + 1);
                }
                None => feed(u64::MAX),
            }
        }
        feed(self.moves_left as u64);
        feed(self.score);
        for &n in &self.collected {
            feed(n as u64);
        }
        feed(self.status as u64);
        let (s, i) = self.rng.state();
        feed(s);
        feed(i);
        h
    }

    /// Per-goal progress, for the UI and telemetry.
    pub fn goal_progress(&self) -> Vec<serde_json::Value> {
        self.level
            .goals
            .iter()
            .map(|g| match *g {
                Goal::ClearJelly => {
                    let left: u32 = self.cells.iter().map(|c| c.jelly as u32).sum();
                    serde_json::json!({"type": "clear_jelly", "jelly_left": left, "met": left == 0})
                }
                Goal::CollectColor { color, count } => {
                    let have = self.collected[color as usize];
                    serde_json::json!({"type": "collect_color", "color": color, "count": count,
                                       "collected": have, "met": have >= count})
                }
                Goal::Score { score } => {
                    serde_json::json!({"type": "score", "score": score, "current": self.score,
                                       "met": self.score >= score})
                }
            })
            .collect()
    }

    /// What a renderer needs: the board and the counters.
    pub fn view(&self) -> serde_json::Value {
        let board: Vec<Vec<serde_json::Value>> = (0..self.rows)
            .map(|r| {
                (0..self.cols)
                    .map(|c| {
                        let cell = &self.cells[self.idx(r, c)];
                        serde_json::json!({"playable": cell.playable, "jelly": cell.jelly, "tile": cell.tile})
                    })
                    .collect()
            })
            .collect();
        serde_json::json!({
            "level_id": self.level.id,
            "rows": self.rows,
            "cols": self.cols,
            "board": board,
            "moves_left": self.moves_left,
            "moves_made": self.moves_made,
            "score": self.score,
            "status": self.status,
            "goals": self.goal_progress(),
            "rules_version": self.rules_version,
        })
    }
}

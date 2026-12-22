//! The game state and the rules that resolve a move. See engine/RULES.md.

use std::collections::{BTreeMap, BTreeSet, VecDeque};

use serde::{Deserialize, Serialize};

use crate::level::{BlockerKind, Goal, Level};
use crate::rng::Pcg32;

/// Bumped whenever a rule change can change the result of a replay.
pub const RULES_VERSION: u32 = 10;

/// Color value of a power-up (special), which has no color.
pub const NO_COLOR: u8 = 255;

/// Stream constant for the PCG32 generator.
const RNG_STREAM: u64 = 54;

const MAX_CASCADES: u32 = 1000;

/// A bomb clears the square of cells within this distance: 2 means 5x5
/// (rules v8; it was 3x3 through v7).
pub const BOMB_RADIUS: usize = 2;
/// Sprinkler + Sprinkler blast radius: 7x7 (v8; 5x5 through v7).
pub const BIG_BOMB_RADIUS: usize = 3;
const MAX_SHUFFLE_TRIES: u32 = 100;

pub type Pos = [u8; 2]; // [row, col]

fn no_special() -> Special {
    Special::None
}

fn special_is_none(s: &Special) -> bool {
    *s == Special::None
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Special {
    None,
    LineRow,
    LineCol,
    Bomb,
    Rainbow,
    Propeller,
    /// Not a power-up: an acorn, which falls but never matches.
    Acorn,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Tile {
    pub color: u8,
    pub special: Special,
    /// A storm cloud's moves left on this gem (0: no cloud).
    #[serde(default)]
    pub storm: u8,
}

impl Tile {
    fn normal(color: u8) -> Tile {
        Tile {
            color,
            special: Special::None, storm: 0,
        }
    }
    /// A power-up (acorns aren't).
    fn is_special(&self) -> bool {
        !matches!(self.special, Special::None | Special::Acorn)
    }
    fn is_acorn(&self) -> bool {
        self.special == Special::Acorn
    }
    /// A plain gem that can be moved by shuffles and grown over by weeds.
    fn is_plain(&self) -> bool {
        self.special == Special::None && self.storm == 0
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Cell {
    pub playable: bool,
    pub jelly: u8,
    pub tile: Option<Tile>,
    /// An obstacle filling the cell (it then holds no tile).
    #[serde(default)]
    pub blocker: Option<Blocker>,
    /// Thorny vines pin the gem here: it can't be swapped or fall.
    #[serde(default)]
    pub vines: bool,
    /// A hummingbird is sitting on this cell.
    #[serde(default)]
    pub bird: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Blocker {
    pub kind: BlockerKind,
    /// Hits left; the blocker breaks at 0. (A flower: petals still closed.)
    pub hp: u8,
    /// A flower's open petals, one bit per color 0-3.
    #[serde(default)]
    pub petals: u8,
    /// A planter box's id: its cells share one hp.
    #[serde(default)]
    pub group: u8,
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
    /// Fire a power-up where it sits.
    Tap { cell: Pos },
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
    Tapped {
        cell: Pos,
    },
    /// An obstacle took a hit; at `hp` 0 it broke and the cell is open. A
    /// flower reports its open petals (bits for colors 0-3).
    BlockerHit {
        cascade: u32,
        cell: Pos,
        kind: BlockerKind,
        hp: u8,
        petals: u8,
    },
    /// A seed pod broke and bursts, clearing the 3x3 around it next cascade.
    SeedPodBurst {
        cascade: u32,
        cell: Pos,
    },
    /// Thorny vines were cut away (their gem was matched or blasted).
    VinesBroken {
        cascade: u32,
        cell: Pos,
    },
    /// An acorn reached the bottom row and was collected.
    AcornCollected {
        cascade: u32,
        cell: Pos,
    },
    /// A hummingbird was caught.
    BirdCaught {
        cascade: u32,
        cell: Pos,
    },
    /// End of move: a weed grew onto a neighboring gem.
    WeedSpread {
        from: Pos,
        to: Pos,
    },
    /// End of move: a storm cloud counted down.
    StormTick {
        cell: Pos,
        left: u8,
    },
    /// End of move: a hummingbird hopped to another tile.
    BirdHopped {
        from: Pos,
        to: Pos,
    },
    /// Two power-ups were swapped together and combine at `cell` (where the
    /// moved piece landed). `specials` is [the one at `cell`, the other].
    Combined {
        cell: Pos,
        other: Pos,
        specials: [Special; 2],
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
        /// Set only for an acorn arriving from the top.
        #[serde(default = "no_special", skip_serializing_if = "special_is_none")]
        special: Special,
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
    /// Hammers left this level. Using one costs no move.
    #[serde(default)]
    pub hammers_left: u32,
    #[serde(default)]
    pub acorns_collected: u32,
    /// Acorns that have arrived from the top so far (of `acorn_drops`).
    pub acorns_dropped: u32,
    #[serde(default)]
    pub birds_caught: u32,
    /// The level was lost because a storm cloud ran out.
    #[serde(default)]
    pub lost_to_storm: bool,
    /// The board can't be played at all, even after a shuffle (say, weeds
    /// have grown over it), and no power-ups or hammers are left: a loss.
    pub stuck: bool,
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
                let blocker = level.blocker_spec(r, c).map(|(kind, hp)| Blocker { kind, hp, petals: 0, group: 0 });
                let letter = level.letter(r, c);
                cells.push(Cell {
                    playable,
                    jelly,
                    tile: None,
                    blocker,
                    vines: letter == 'V',
                    bird: letter == 'H',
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
            hammers_left: level.hammers.unwrap_or(crate::level::DEFAULT_HAMMERS),
            acorns_collected: 0,
            acorns_dropped: 0,
            birds_caught: 0,
            lost_to_storm: false,
            stuck: false,
            rng: Pcg32::new(seed, RNG_STREAM),
            rows,
            cols,
            cells,
            level,
        };
        game.group_planters();
        game.fill_without_matches();
        if game.legal_swaps().is_empty() {
            game.shuffle();
        }
        game.place_start_powerups();
        Ok(game)
    }

    /// A start booster: the level's `start_powerups` replace plain gems,
    /// chosen with the game's RNG after the opening board is dealt. Gems on
    /// moss or vines are skipped. Levels without the field draw nothing, so
    /// they play exactly as before.
    fn place_start_powerups(&mut self) {
        let names = match &self.level.start_powerups {
            Some(list) if !list.is_empty() => list.clone(),
            _ => return,
        };
        let mut spots: Vec<(usize, usize)> = (0..self.rows)
            .flat_map(|r| (0..self.cols).map(move |c| (r, c)))
            .filter(|&(r, c)| {
                let cell = &self.cells[self.idx(r, c)];
                cell.jelly == 0 && !cell.vines && cell.blocker.is_none()
                    && matches!(cell.tile, Some(t) if t.is_plain())
            })
            .collect();
        for name in names {
            if spots.is_empty() {
                break;
            }
            let (r, c) = spots.swap_remove(self.rng.below(spots.len() as u32) as usize);
            let special = match name.as_str() {
                "hose" => if self.rng.below(2) == 0 { Special::LineRow } else { Special::LineCol },
                "sprinkler" => Special::Bomb,
                "rainbow" => Special::Rainbow,
                _ => Special::Propeller,
            };
            let color = self.tile(r, c).map(|t| t.color).unwrap_or(NO_COLOR);
            self.set_tile(r, c, Some(Tile { color, special, storm: 0 }));
        }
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

    pub fn blocker(&self, r: usize, c: usize) -> Option<Blocker> {
        self.cells[self.idx(r, c)].blocker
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

    /// The color of the gem at (r, c), for matching. Power-ups never match,
    /// even the ones a Rainbow combo made from gems (which keep their color
    /// only so they count toward collect goals).
    fn color_at(&self, r: usize, c: usize) -> Option<u8> {
        self.tile(r, c)
            .filter(|t| !t.is_special())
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
                let cell = &self.cells[self.idx(r, c)];
                if !cell.playable || cell.blocker.is_some() {
                    continue;
                }
                if self.level.letter(r, c) == 'A' {
                    self.set_tile(r, c, Some(Tile { color: NO_COLOR, special: Special::Acorn, storm: 0 }));
                    continue;
                }
                let mut color = self.draw_color();
                let mut tries = 0;
                while self.completes_match_up_left(r, c, color) && tries < 100 {
                    color = self.draw_color();
                    tries += 1;
                }
                let mut t = Tile::normal(color);
                if self.level.letter(r, c) == 'S' {
                    t.storm = self.level.storm_moves.unwrap_or(10).min(250) as u8;
                }
                self.set_tile(r, c, Some(t));
            }
        }
    }

    /// Joins connected planter cells into boxes: each box's cells share an id
    /// and one hp, one hit per cell of the box.
    fn group_planters(&mut self) {
        let mut next = 1u8;
        for start in 0..self.cells.len() {
            let is_new = matches!(self.cells[start].blocker, Some(bl) if bl.kind == BlockerKind::Planter && bl.group == 0);
            if !is_new {
                continue;
            }
            let mut members = vec![start];
            let mut k = 0;
            while k < members.len() {
                let i = members[k];
                let (r, c) = (i / self.cols, i % self.cols);
                for (dr, dc) in [(-1isize, 0isize), (1, 0), (0, -1), (0, 1)] {
                    let (rr, cc) = (r as isize + dr, c as isize + dc);
                    if rr < 0 || cc < 0 || rr as usize >= self.rows || cc as usize >= self.cols {
                        continue;
                    }
                    let j = rr as usize * self.cols + cc as usize;
                    let same = matches!(self.cells[j].blocker, Some(bl) if bl.kind == BlockerKind::Planter && bl.group == 0);
                    if same && !members.contains(&j) {
                        members.push(j);
                    }
                }
                k += 1;
            }
            let hp = members.len().min(250) as u8;
            for &i in &members {
                self.cells[i].blocker = Some(Blocker { kind: BlockerKind::Planter, hp, petals: 0, group: next });
            }
            next = next.wrapping_add(1).max(1);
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
        if self.cells[self.idx(ar, ac)].vines || self.cells[self.idx(br, bc)].vines {
            return false;
        }
        // Power-ups have no color: any swap with one is legal and fires it.
        if ta.is_special() || tb.is_special() {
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

    /// Legal swaps, then a tap on every power-up, then a hammer on every
    /// tile.
    pub fn legal_moves(&self) -> Vec<Move> {
        let mut out = self.legal_swaps();
        for r in 0..self.rows {
            for c in 0..self.cols {
                if matches!(self.tile(r, c), Some(t) if t.is_special()) {
                    out.push(Move::Tap {
                        cell: Self::pos(r, c),
                    });
                }
            }
        }
        for r in 0..self.rows {
            for c in 0..self.cols {
                if self.hammers_left > 0 && self.is_legal(&Move::Hammer { cell: Self::pos(r, c) }) {
                    out.push(Move::Hammer {
                        cell: Self::pos(r, c),
                    });
                }
            }
        }
        out
    }

    /// Cells a goal still needs hit: obstacles when the level asks to break
    /// them, and moss when it asks to clear it. Reads the board only; used by
    /// the bot's power-up planner to aim (Chapter 21).
    pub fn goal_cells(&self) -> Vec<(usize, usize)> {
        let blockers = self.level.goals.iter().any(|g| matches!(g, Goal::BreakBlockers));
        let jelly = self.level.goals.iter().any(|g| matches!(g, Goal::ClearJelly));
        let mut out = Vec::new();
        for r in 0..self.rows {
            for c in 0..self.cols {
                let cell = &self.cells[self.idx(r, c)];
                if (blockers && (cell.blocker.is_some() || cell.vines)) || (jelly && cell.jelly > 0) {
                    out.push((r, c));
                }
            }
        }
        out
    }

    /// Restart the game's random number generator from a new seed. Only
    /// bots use this, on a copy of the game, to look ahead without seeing
    /// the gems that will really fall in (Chapter 21); it changes no rule,
    /// and a game that is never reseeded plays exactly as before.
    pub fn reseed(&mut self, seed: u64) {
        self.rng = Pcg32::new(seed, RNG_STREAM);
    }

    /// Would this swap of two plain gems make a power-up through one of the
    /// gems it moves? Checks the shapes on the board as it is (4 or more in
    /// a line, a 2x2 square, or a line of 3 crossing another at the moved
    /// gem), without playing the move. Reads the board only; used by the
    /// bot's power-up planner (Chapter 21).
    pub fn swap_makes_power_up(&self, mv: &Move) -> bool {
        let Move::Swap { a, b } = mv else { return false };
        if !self.is_legal_swap(*a, *b) {
            return false;
        }
        let (ar, ac, br, bc) = (a[0] as usize, a[1] as usize, b[0] as usize, b[1] as usize);
        let (Some(ta), Some(tb)) = (self.tile(ar, ac), self.tile(br, bc)) else {
            return false;
        };
        if ta.is_special() || tb.is_special() {
            return false;
        }
        let mut probe = self.clone_board_only();
        probe.set_tile(ar, ac, Some(tb));
        probe.set_tile(br, bc, Some(ta));
        [(ar, ac), (br, bc)].iter().any(|&(r, c)| {
            let (h, v) = probe.run_lengths(r, c);
            h >= 4 || v >= 4 || (h >= 3 && v >= 3) || probe.makes_square_at(r, c)
        })
    }

    /// The length of the one-color run through (r, c) along its row and its
    /// column (1 when its neighbors differ, 0 with no plain gem there).
    fn run_lengths(&self, r: usize, c: usize) -> (usize, usize) {
        let Some(color) = self.color_at(r, c) else {
            return (0, 0);
        };
        let count = |dr: isize, dc: isize| -> usize {
            let mut n = 0;
            let (mut rr, mut cc) = (r as isize + dr, c as isize + dc);
            while rr >= 0
                && cc >= 0
                && (rr as usize) < self.rows
                && (cc as usize) < self.cols
                && self.color_at(rr as usize, cc as usize) == Some(color)
            {
                n += 1;
                rr += dr;
                cc += dc;
            }
            n
        };
        (count(0, -1) + count(0, 1) + 1, count(-1, 0) + count(1, 0) + 1)
    }

    /// Cells holding a power-up (not acorns), row by row. Used by the bot's
    /// combo planner; reads the board only.
    pub fn power_up_cells(&self) -> Vec<(usize, usize)> {
        let mut out = Vec::new();
        for r in 0..self.rows {
            for c in 0..self.cols {
                if matches!(self.tile(r, c), Some(t) if t.is_special()) {
                    out.push((r, c));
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
            Move::Tap { cell } => {
                self.in_bounds(cell)
                    && matches!(self.tile(cell[0] as usize, cell[1] as usize), Some(t) if t.is_special())
            }
            Move::Hammer { cell } => {
                self.hammers_left > 0
                    && self.in_bounds(cell)
                    && (matches!(self.tile(cell[0] as usize, cell[1] as usize), Some(t) if !t.is_acorn())
                        || self.blocker(cell[0] as usize, cell[1] as usize).is_some())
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

    /// Groups runs that share a cell into shapes and decides which power-up,
    /// if any, each shape creates and where. Returns cell -> (special, color).
    ///
    /// Priority: 5 or more in a row makes a rainbow; otherwise a horizontal
    /// and a vertical run that cross (T, L or plus) make a bomb (Sprinkler);
    /// otherwise a 2x2 square makes a propeller (Butterfly); otherwise a run of
    /// exactly 4 makes a line (arrow), across the run: a horizontal 4 makes a
    /// column arrow. Power-ups have no color.
    ///
    /// Placement: on the player's swap, the swapped tile in the shape.
    /// Otherwise a tile that just fell or spawned into the shape (`moved`),
    /// the one nearest the middle of the shape; if none moved, the shape
    /// tile nearest the middle. Ties go to the first cell in row order.
    fn plan_specials(
        &self,
        runs: &[Run],
        swapped: &[(usize, usize)],
        moved: &BTreeSet<(usize, usize)>,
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
            let crosses = lines.iter().enumerate().any(|(k, a)| {
                lines[k + 1..].iter().any(|b| {
                    a.horizontal != b.horizontal && a.cells.iter().any(|c| b.cells.contains(c))
                })
            });
            let has_square = members.iter().any(|&m| runs[m].square);
            let special = if len >= 5 {
                Special::Rainbow
            } else if crosses {
                Special::Bomb
            } else if has_square {
                Special::Propeller
            } else if len == 4 {
                // The arrow points across the match.
                if longest.is_some_and(|l| l.horizontal) {
                    Special::LineCol
                } else {
                    Special::LineRow
                }
            } else {
                continue;
            };
            let cells: BTreeSet<(usize, usize)> = members
                .iter()
                .flat_map(|&m| runs[m].cells.iter().copied())
                .collect();
            let cell = swapped
                .iter()
                .copied()
                .find(|p| cells.contains(p))
                .unwrap_or_else(|| {
                    let fell: Vec<(usize, usize)> =
                        cells.iter().copied().filter(|p| moved.contains(p)).collect();
                    let pool: Vec<(usize, usize)> = if fell.is_empty() {
                        cells.iter().copied().collect()
                    } else {
                        fell
                    };
                    Self::nearest_middle(&cells, &pool)
                });
            plan.insert(cell, (special, NO_COLOR));
        }
        plan
    }

    /// The cell of `pool` nearest the centroid of `shape`, ties to the first
    /// in row order. Integer math: distances are scaled by the shape size.
    fn nearest_middle(
        shape: &BTreeSet<(usize, usize)>,
        pool: &[(usize, usize)],
    ) -> (usize, usize) {
        let n = shape.len() as i64;
        let sr: i64 = shape.iter().map(|p| p.0 as i64).sum();
        let sc: i64 = shape.iter().map(|p| p.1 as i64).sum();
        let mut best = pool[0];
        let mut best_d = i64::MAX;
        for &(r, c) in pool {
            let dr = r as i64 * n - sr;
            let dc = c as i64 * n - sc;
            let d = dr * dr + dc * dc;
            if d < best_d {
                best_d = d;
                best = (r, c);
            }
        }
        best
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

    /// How much one Butterfly hit at (r, c) helps, in points (rules v9). A
    /// storm about to break is the top priority, then hummingbirds to catch;
    /// then obstacles, most on a finishing blow (a seed pod's burst and a
    /// stone, which matches can't touch, count extra; a weed, before it
    /// spreads); then moss layers, a gem of a color still to collect, and
    /// the gem under an acorn still to bring down. Goals already met add
    /// nothing. Any gem is worth 1, so a Butterfly always has somewhere to go.
    fn butterfly_value(&self, r: usize, c: usize) -> u32 {
        let goals = &self.level.goals;
        let blocker_goal = goals.iter().any(|g| matches!(g, Goal::BreakBlockers));
        let cell = &self.cells[self.idx(r, c)];
        if let Some(bl) = cell.blocker {
            let finishing = bl.hp <= 1;
            let mut v = if finishing { 14 } else { 6 };
            match bl.kind {
                BlockerKind::SeedPod if finishing => v += 5, // the burst clears 3x3
                BlockerKind::Stone => v += 3,                // only blasts break it
                BlockerKind::Weed => v += 4,                 // stop it spreading
                BlockerKind::Planter => v += 2,              // any hit counts for the box
                _ => {}
            }
            return if blocker_goal { v } else { v / 3 };
        }
        let Some(t) = cell.tile else { return 0 };
        if t.is_acorn() {
            return 0;
        }
        let mut v = 1;
        if t.storm > 0 {
            v += if t.storm <= 3 { 40 } else { 12 };
        }
        if cell.bird {
            let left = goals.iter().any(|g| matches!(g, Goal::CatchHummingbirds { count } if self.birds_caught < *count));
            if left {
                v += 20;
            }
        }
        if cell.vines {
            v += if blocker_goal { 12 } else { 4 };
        }
        if cell.jelly > 0 && goals.iter().any(|g| matches!(g, Goal::ClearJelly)) {
            v += 8;
        }
        let collect = goals.iter().any(|g| matches!(*g, Goal::CollectColor { color, count } if color == t.color && self.collected[color as usize] < count));
        if collect && !t.is_special() {
            v += 5;
        }
        let acorns_left = goals.iter().any(|g| matches!(g, Goal::CollectAcorns { count } if self.acorns_collected < *count));
        if acorns_left && r > 0 && (0..r).rev().map(|rr| self.cells[self.idx(rr, c)].tile).take_while(|x| x.is_some()).any(|x| x.is_some_and(|t| t.is_acorn())) {
            v += 6; // clearing it lets an acorn above fall
        }
        v
    }

    /// Where a Butterfly flies (rules v9): the cell where its hit, or the
    /// blast of the hose or Sprinkler it carries, helps most, by
    /// `butterfly_value` summed over the cells it would reach (a planter box
    /// counts once). Cells already being cleared this move are skipped, so
    /// several Butterflies spread out. Ties are broken with the game's RNG.
    fn propeller_target(&mut self, exclude: &BTreeSet<(usize, usize)>, payload: Special) -> Option<(usize, usize)> {
        let mut best = 0u32;
        let mut candidates = Vec::new();
        for r in 0..self.rows {
            for c in 0..self.cols {
                if exclude.contains(&(r, c)) {
                    continue;
                }
                let cell = &self.cells[self.idx(r, c)];
                if cell.blocker.is_none() && !cell.tile.is_some_and(|t| !t.is_acorn()) {
                    continue;
                }
                let reach = match payload {
                    Special::LineRow | Special::LineCol | Special::Bomb => self.effect_cells(payload, r, c),
                    _ => vec![(r, c)],
                };
                let mut boxes = BTreeSet::new();
                let mut score = 0;
                for (rr, cc) in reach {
                    if exclude.contains(&(rr, cc)) {
                        continue;
                    }
                    if let Some(bl) = self.cells[self.idx(rr, cc)].blocker {
                        if bl.kind == BlockerKind::Planter && !boxes.insert(bl.group) {
                            continue;
                        }
                    }
                    score += self.butterfly_value(rr, cc);
                }
                if score > best {
                    best = score;
                    candidates.clear();
                }
                if score == best && score > 0 {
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

    /// The most common gem color (power-ups excluded), ties broken at random.
    fn most_common_color_random(&mut self, excluding: &BTreeSet<(usize, usize)>) -> Option<u8> {
        let mut counts = vec![0u32; self.level.colors as usize];
        for r in 0..self.rows {
            for c in 0..self.cols {
                if excluding.contains(&(r, c)) {
                    continue;
                }
                if let Some(t) = self.tile(r, c) {
                    if !t.is_special() && t.color != NO_COLOR {
                        counts[t.color as usize] += 1;
                    }
                }
            }
        }
        let best = *counts.iter().max()?;
        if best == 0 {
            return None;
        }
        let ties: Vec<u8> = (0..counts.len())
            .filter(|&i| counts[i] == best)
            .map(|i| i as u8)
            .collect();
        let k = self.rng.below(ties.len() as u32) as usize;
        Some(ties[k])
    }

    fn square_cells(&self, r: usize, c: usize, radius: usize) -> Vec<(usize, usize)> {
        let mut out = Vec::new();
        for rr in r.saturating_sub(radius)..=(r + radius).min(self.rows - 1) {
            for cc in c.saturating_sub(radius)..=(c + radius).min(self.cols - 1) {
                out.push((rr, cc));
            }
        }
        out
    }

    /// Two power-ups swapped together. `center` is where the moved piece
    /// landed; every combo starts there. Fills `fired` with the cells the
    /// combo hits (power-ups among them then fire on their own), marks the
    /// combo's own pieces as used, and gives a Butterfly what it carries.
    #[allow(clippy::too_many_arguments)]
    fn combine(
        &mut self,
        center: (usize, usize),
        other: (usize, usize),
        fired: &mut BTreeSet<(usize, usize)>,
        used_up: &mut BTreeSet<(usize, usize)>,
        payloads: &mut BTreeMap<(usize, usize), Special>,
        events: &mut Vec<Event>,
    ) {
        use Special::*;
        let tc = self.tile(center.0, center.1).unwrap();
        let to = self.tile(other.0, other.1).unwrap();
        let (sc, so) = (tc.special, to.special);
        events.push(Event::Combined {
            cell: Self::pos(center.0, center.1),
            other: Self::pos(other.0, other.1),
            specials: [sc, so],
        });
        let is_line = |s: Special| matches!(s, LineRow | LineCol);
        let (r, c) = center;
        used_up.insert(center);
        used_up.insert(other);
        fired.insert(center);
        fired.insert(other);
        let mut hits: Vec<(usize, usize)> = Vec::new();
        let mut act: Vec<(Special, (usize, usize), Option<u8>)> = Vec::new();

        if sc == Rainbow && so == Rainbow {
            // Clear every tile on the board; jelly takes one hit.
            act.push((Rainbow, center, Option::None));
            for rr in 0..self.rows {
                for cc in 0..self.cols {
                    hits.push((rr, cc));
                }
            }
        } else if sc == Rainbow || so == Rainbow {
            // Every gem of the most common color becomes the power-up, then
            // they all fire, and so does the one swapped in.
            let (rb, x_cell, x) = if sc == Rainbow {
                (center, other, so)
            } else {
                (other, center, sc)
            };
            used_up.remove(&x_cell);
            // Rainbow + Butterfly is a swarm: every Butterfly flies straight
            // to its own target without clearing around itself first.
            if x == Propeller {
                payloads.insert(x_cell, Rainbow);
            }
            let excl: BTreeSet<(usize, usize)> = [center, other].into_iter().collect();
            let color = self.most_common_color_random(&excl);
            act.push((Rainbow, rb, color));
            if let Some(col) = color {
                for rr in 0..self.rows {
                    for cc in 0..self.cols {
                        if excl.contains(&(rr, cc)) {
                            continue;
                        }
                        let Some(t) = self.tile(rr, cc) else { continue };
                        if t.is_special() || t.color != col {
                            continue;
                        }
                        let s = if is_line(x) {
                            if self.rng.below(2) == 0 {
                                LineRow
                            } else {
                                LineCol
                            }
                        } else {
                            x
                        };
                        // Converted gems keep their color, so they still count
                        // toward collect goals.
                        self.set_tile(rr, cc, Some(Tile { color: col, special: s, storm: 0 }));
                        if s == Propeller {
                            payloads.insert((rr, cc), Rainbow);
                        }
                        events.push(Event::SpecialCreated {
                            cascade: 1,
                            cell: Self::pos(rr, cc),
                            special: s,
                            color: col,
                        });
                        hits.push((rr, cc));
                    }
                }
            }
        } else if sc == Propeller || so == Propeller {
            // The Butterfly takes off from the center carrying the other piece.
            let (flyer, carried) = if sc == Propeller { (tc, to) } else { (to, tc) };
            self.set_tile(center.0, center.1, Some(flyer));
            self.set_tile(other.0, other.1, Some(carried));
            used_up.remove(&center);
            payloads.insert(center, carried.special);
        } else if is_line(sc) && is_line(so) {
            // One row and one column, crossing at the center.
            act.push((LineRow, center, Option::None));
            act.push((LineCol, center, Option::None));
            hits.extend(self.effect_cells(LineRow, r, c));
            hits.extend(self.effect_cells(LineCol, r, c));
        } else if is_line(sc) || is_line(so) {
            // Hose + Sprinkler: three rows and three columns.
            for rr in r.saturating_sub(1)..=(r + 1).min(self.rows - 1) {
                act.push((LineRow, (rr, c), Option::None));
                hits.extend(self.effect_cells(LineRow, rr, c));
            }
            for cc in c.saturating_sub(1)..=(c + 1).min(self.cols - 1) {
                act.push((LineCol, (r, cc), Option::None));
                hits.extend(self.effect_cells(LineCol, r, cc));
            }
        } else {
            // Sprinkler + Sprinkler: 5x5.
            act.push((Bomb, center, Option::None));
            hits.extend(self.square_cells(r, c, BIG_BOMB_RADIUS));
        }
        for (special, cell, target_color) in act {
            events.push(Event::SpecialActivated {
                cascade: 1,
                cell: Self::pos(cell.0, cell.1),
                special,
                target_color,
            });
        }
        for h in hits {
            if self.tile(h.0, h.1).is_some() || self.blocker(h.0, h.1).is_some() {
                fired.insert(h);
            }
        }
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
                    // Clear the plus shape around itself, then fly. In a
                    // Rainbow + Butterfly swarm (marked with a Rainbow
                    // payload) it only flies.
                    let marked = payloads.get(&(r, c)).copied().unwrap_or(Special::None);
                    let swarm = marked == Special::Rainbow;
                    hits.push((r, c));
                    if !swarm {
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
                    }
                    let payload = if swarm { Special::None } else { marked };
                    let flights = if payload == Special::Propeller { 3 } else { 1 };
                    for _ in 0..flights {
                        let mut exclude: BTreeSet<_> = clear.iter().copied().collect();
                        exclude.extend(hits.iter().copied());
                        exclude.extend(protected.iter().copied());
                        let Some(to) = self.propeller_target(&exclude, payload) else {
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
                Special::None | Special::Acorn => {}
            }
            events.push(Event::SpecialActivated {
                cascade,
                cell: Self::pos(r, c),
                special: tile.special,
                target_color: target,
            });
            events.extend(later);
            for h in hits {
                if (self.tile(h.0, h.1).is_some() || self.blocker(h.0, h.1).is_some())
                    && !protected.contains(&h)
                    && clear.insert(h)
                {
                    queue.push_back(h);
                }
            }
        }
    }

    // ------------------------------------------------------------ resolution

    /// Clears tiles, hits jelly, places new specials, then applies gravity
    /// and refills. One cascade. Returns the cells that tiles fell or
    /// spawned into, which decide where the next cascade's power-ups go.
    fn clear_and_refill(
        &mut self,
        clear: &BTreeSet<(usize, usize)>,
        created: &BTreeMap<(usize, usize), (Special, u8)>,
        cascade: u32,
        events: &mut Vec<Event>,
    ) -> BTreeSet<(usize, usize)> {
        let mut tiles = Vec::new();
        for &(r, c) in clear {
            let Some(t) = self.tile(r, c) else { continue };
            if t.is_acorn() {
                continue; // acorns can't be cleared, only brought down
            }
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
            self.set_tile(r, c, Some(Tile { color, special, storm: 0 }));
            self.score += 50;
            events.push(Event::SpecialCreated {
                cascade,
                cell: Self::pos(r, c),
                special,
                color,
            });
        }
        let mut moved = self.settle(events);
        while self.collect_acorns(cascade, events) {
            moved.extend(self.settle(events));
        }
        events.push(Event::CascadeEnd { cascade });
        moved
    }

    /// Damages obstacles for this cascade and frees what was caught.
    /// A blast hits whatever is in its cells. A match also hits logs, seed
    /// pods, planter boxes and weeds next to it, and opens the petal of its
    /// color on a flower next to it. Stones only take blasts. Each obstacle
    /// (a whole planter box) takes at most one hit per cascade. Vines on a
    /// cleared gem break, and a hummingbird in a blast or next to a match is
    /// caught. Returns the cells burst open by seed pods (the caller clears
    /// them in the same cascade) and whether any weed was hit.
    fn hit_blockers(
        &mut self,
        clear: &BTreeSet<(usize, usize)>,
        runs: &[Run],
        cascade: u32,
        events: &mut Vec<Event>,
    ) -> (BTreeSet<(usize, usize)>, bool) {
        let near = |g: &Self, r: usize, c: usize| -> Vec<(usize, usize)> {
            let mut out = Vec::new();
            for (dr, dc) in [(-1isize, 0isize), (1, 0), (0, -1), (0, 1)] {
                let (rr, cc) = (r as isize + dr, c as isize + dc);
                if rr >= 0 && cc >= 0 && (rr as usize) < g.rows && (cc as usize) < g.cols {
                    out.push((rr as usize, cc as usize));
                }
            }
            out
        };
        // Cells hit, and for flowers the colors matched beside them.
        let mut hit: BTreeSet<(usize, usize)> =
            clear.iter().copied().filter(|&(r, c)| self.blocker(r, c).is_some()).collect();
        let blasted: BTreeSet<(usize, usize)> = hit.clone();
        let mut petal_colors: BTreeMap<(usize, usize), u8> = BTreeMap::new();
        let mut beside: BTreeSet<(usize, usize)> = BTreeSet::new();
        for run in runs {
            for &(r, c) in &run.cells {
                for (rr, cc) in near(self, r, c) {
                    beside.insert((rr, cc));
                    match self.blocker(rr, cc) {
                        Some(bl) if bl.kind == BlockerKind::Flower => {
                            if run.color < 4 {
                                *petal_colors.entry((rr, cc)).or_insert(0) |= 1 << run.color;
                            }
                        }
                        Some(bl) if bl.kind != BlockerKind::Stone => {
                            hit.insert((rr, cc));
                        }
                        _ => {}
                    }
                }
            }
        }
        hit.extend(petal_colors.keys().copied());
        // A planter box takes one hit per cascade, however many cells were hit.
        let mut groups_done: BTreeSet<u8> = BTreeSet::new();
        let mut burst = BTreeSet::new();
        let mut weed_hit = false;
        for (r, c) in hit {
            let i = self.idx(r, c);
            let Some(mut bl) = self.cells[i].blocker else { continue };
            match bl.kind {
                BlockerKind::Planter => {
                    if !groups_done.insert(bl.group) {
                        continue;
                    }
                    let hp = bl.hp - 1;
                    for k in 0..self.cells.len() {
                        if let Some(other) = self.cells[k].blocker {
                            if other.kind == BlockerKind::Planter && other.group == bl.group {
                                self.cells[k].blocker =
                                    if hp == 0 { None } else { Some(Blocker { hp, ..other }) };
                                let pos = (k / self.cols, k % self.cols);
                                events.push(Event::BlockerHit {
                                    cascade,
                                    cell: Self::pos(pos.0, pos.1),
                                    kind: bl.kind,
                                    hp,
                                    petals: 0,
                                });
                            }
                        }
                    }
                    self.score += 20;
                    continue;
                }
                BlockerKind::Flower => {
                    let mut open = bl.petals | petal_colors.get(&(r, c)).copied().unwrap_or(0);
                    if blasted.contains(&(r, c)) {
                        // A blast opens the first closed petal.
                        if let Some(k) = (0..4).find(|k| open & (1 << k) == 0) {
                            open |= 1 << k;
                        }
                    }
                    if open == bl.petals {
                        continue;
                    }
                    bl.petals = open & 0b1111;
                    bl.hp = 4 - bl.petals.count_ones() as u8;
                }
                _ => bl.hp -= 1,
            }
            if bl.kind == BlockerKind::Weed {
                weed_hit = true;
            }
            self.cells[i].blocker = if bl.hp == 0 { None } else { Some(bl) };
            self.score += 20;
            events.push(Event::BlockerHit { cascade, cell: Self::pos(r, c), kind: bl.kind, hp: bl.hp, petals: bl.petals });
            if bl.hp == 0 && bl.kind == BlockerKind::SeedPod {
                events.push(Event::SeedPodBurst { cascade, cell: Self::pos(r, c) });
                for rr in r.saturating_sub(1)..=(r + 1).min(self.rows - 1) {
                    for cc in c.saturating_sub(1)..=(c + 1).min(self.cols - 1) {
                        if (rr, cc) != (r, c) {
                            burst.insert((rr, cc));
                        }
                    }
                }
            }
        }
        for &(r, c) in clear {
            let i = self.idx(r, c);
            if self.cells[i].vines {
                self.cells[i].vines = false;
                events.push(Event::VinesBroken { cascade, cell: Self::pos(r, c) });
            }
        }
        for i in 0..self.cells.len() {
            if !self.cells[i].bird {
                continue;
            }
            let p = (i / self.cols, i % self.cols);
            if clear.contains(&p) || beside.contains(&p) {
                self.cells[i].bird = false;
                self.birds_caught += 1;
                self.score += 50;
                events.push(Event::BirdCaught { cascade, cell: Self::pos(p.0, p.1) });
            }
        }
        (burst, weed_hit)
    }

    /// Acorns on the bottom playable cell of their column leave the board.
    fn collect_acorns(&mut self, cascade: u32, events: &mut Vec<Event>) -> bool {
        let mut any = false;
        for c in 0..self.cols {
            let Some(r) = (0..self.rows).rev().find(|&r| self.cells[self.idx(r, c)].playable) else { continue };
            if matches!(self.tile(r, c), Some(t) if t.is_acorn()) {
                self.set_tile(r, c, None);
                self.acorns_collected += 1;
                self.score += 50;
                events.push(Event::AcornCollected { cascade, cell: Self::pos(r, c) });
                any = true;
            }
        }
        any
    }

    /// End of a move: weeds grow if none was hit, storm clouds count down,
    /// and hummingbirds hop.
    fn end_of_move(&mut self, weed_hit: bool, events: &mut Vec<Event>) {
        let dirs = [(-1isize, 0isize), (1, 0), (0, -1), (0, 1)];
        if !weed_hit {
            let mut options = Vec::new();
            for i in 0..self.cells.len() {
                if !matches!(self.cells[i].blocker, Some(bl) if bl.kind == BlockerKind::Weed) {
                    continue;
                }
                let (r, c) = (i / self.cols, i % self.cols);
                for (dr, dc) in dirs {
                    let (rr, cc) = (r as isize + dr, c as isize + dc);
                    if rr < 0 || cc < 0 || rr as usize >= self.rows || cc as usize >= self.cols {
                        continue;
                    }
                    let j = self.idx(rr as usize, cc as usize);
                    let cell = &self.cells[j];
                    if matches!(cell.tile, Some(t) if t.is_plain()) && !cell.vines && !cell.bird && cell.blocker.is_none() {
                        options.push(((r, c), (rr as usize, cc as usize)));
                    }
                }
            }
            if !options.is_empty() {
                let k = self.rng.below(options.len() as u32) as usize;
                let (from, to) = options[k];
                self.set_tile(to.0, to.1, None);
                let i = self.idx(to.0, to.1);
                self.cells[i].blocker = Some(Blocker { kind: BlockerKind::Weed, hp: 1, petals: 0, group: 0 });
                events.push(Event::WeedSpread { from: Self::pos(from.0, from.1), to: Self::pos(to.0, to.1) });
            }
        }
        for i in 0..self.cells.len() {
            if let Some(mut t) = self.cells[i].tile {
                if t.storm > 0 {
                    t.storm -= 1;
                    self.cells[i].tile = Some(t);
                    events.push(Event::StormTick { cell: Self::pos(i / self.cols, i % self.cols), left: t.storm });
                    if t.storm == 0 {
                        self.lost_to_storm = true;
                    }
                }
            }
        }
        let birds: Vec<usize> = (0..self.cells.len()).filter(|&i| self.cells[i].bird).collect();
        for i in birds {
            let spots: Vec<usize> = (0..self.cells.len())
                .filter(|&j| {
                    let cell = &self.cells[j];
                    j != i && !cell.bird && cell.blocker.is_none() && matches!(cell.tile, Some(t) if !t.is_acorn())
                })
                .collect();
            if spots.is_empty() {
                continue;
            }
            let j = spots[self.rng.below(spots.len() as u32) as usize];
            self.cells[i].bird = false;
            self.cells[j].bird = true;
            events.push(Event::BirdHopped {
                from: Self::pos(i / self.cols, i % self.cols),
                to: Self::pos(j / self.cols, j % self.cols),
            });
        }
    }

    /// Lets gems fall into empty cells and fills the board. Gems fall straight
    /// down, passing holes. Logs and stones don't move and stop gems falling
    /// through them; an empty cell that nothing can fall into from above takes
    /// a gem sliding in diagonally from the row above. New gems enter at the
    /// top of each column. Returns the cells whose gem moved or is new.
    fn settle(&mut self, events: &mut Vec<Event>) -> BTreeSet<(usize, usize)> {
        let (rows, cols) = (self.rows, self.cols);
        // Where each gem started this settle (None for new gems).
        let mut origin: BTreeMap<(usize, usize), Option<(usize, usize)>> = BTreeMap::new();
        for r in 0..rows {
            for c in 0..cols {
                if self.tile(r, c).is_some() {
                    origin.insert((r, c), Some((r, c)));
                }
            }
        }
        let open = |g: &Self, r: usize, c: usize| {
            let cell = &g.cells[g.idx(r, c)];
            cell.playable && cell.blocker.is_none() && cell.tile.is_none()
        };
        // The nearest cell above (r, c) that isn't a hole, if any.
        let above = |g: &Self, r: usize, c: usize| -> Option<usize> {
            (0..r).rev().find(|&rr| g.cells[g.idx(rr, c)].playable)
        };
        let move_tile = |g: &mut Self, from: (usize, usize), to: (usize, usize),
                             origin: &mut BTreeMap<(usize, usize), Option<(usize, usize)>>| {
            let t = g.tile(from.0, from.1);
            g.set_tile(from.0, from.1, None);
            g.set_tile(to.0, to.1, t);
            let o = origin.remove(&from).unwrap_or(None);
            origin.insert(to, o);
        };
        loop {
            let mut changed = false;
            // Straight down, bottom row first.
            for c in 0..cols {
                for r in (0..rows).rev() {
                    if !open(self, r, c) {
                        continue;
                    }
                    let mut rr = r;
                    while let Some(up) = above(self, rr, c) {
                        let cell = &self.cells[self.idx(up, c)];
                        if cell.blocker.is_some() || cell.vines {
                            break;
                        }
                        if cell.tile.is_some() {
                            move_tile(self, (up, c), (r, c), &mut origin);
                            changed = true;
                            break;
                        }
                        rr = up;
                    }
                }
            }
            // New gems at the top of each column, down to the first gem or
            // blocker.
            for c in 0..cols {
                let mut r = 0;
                let mut lowest = None;
                while r < rows {
                    let cell = &self.cells[self.idx(r, c)];
                    if cell.playable {
                        if cell.blocker.is_some() || cell.tile.is_some() || cell.vines {
                            break;
                        }
                        lowest = Some(r);
                    }
                    r += 1;
                }
                if let Some(low) = lowest {
                    for r in (0..=low).rev() {
                        if open(self, r, c) {
                            if self.drop_acorn_now() {
                                self.set_tile(r, c, Some(Tile { color: NO_COLOR, special: Special::Acorn, storm: 0 }));
                                origin.insert((r, c), None);
                                changed = true;
                                continue;
                            }
                            let color = self.draw_color();
                            self.set_tile(r, c, Some(Tile::normal(color)));
                            origin.insert((r, c), None);
                            changed = true;
                        }
                    }
                }
            }
            if changed {
                continue;
            }
            // Diagonal slides into cells nothing can reach from above.
            'slide: for r in (1..rows).rev() {
                for c in 0..cols {
                    if !open(self, r, c) {
                        continue;
                    }
                    for dc in [-1isize, 1] {
                        let cc = c as isize + dc;
                        if cc < 0 || cc as usize >= cols {
                            continue;
                        }
                        let cc = cc as usize;
                        let src = &self.cells[self.idx(r - 1, cc)];
                        if src.tile.is_some() && src.blocker.is_none() && !src.vines {
                            move_tile(self, (r - 1, cc), (r, c), &mut origin);
                            changed = true;
                            break 'slide;
                        }
                    }
                }
            }
            if !changed {
                break;
            }
        }
        let mut moved = BTreeSet::new();
        for (&to, &from) in &origin {
            match from {
                Some(f) if f != to => {
                    moved.insert(to);
                    events.push(Event::Fell { from: Self::pos(f.0, f.1), to: Self::pos(to.0, to.1) });
                }
                None => {
                    moved.insert(to);
                    let t = self.tile(to.0, to.1).unwrap();
                    let special = if t.is_acorn() { Special::Acorn } else { Special::None };
                    events.push(Event::Spawned { cell: Self::pos(to.0, to.1), color: t.color, special });
                }
                _ => {}
            }
        }
        moved
    }

    /// Whether the next new tile at the top is an acorn: while the level
    /// still has acorns to drop and fewer than two are on the board, one new
    /// tile in eight is an acorn. Levels without drops draw nothing extra
    /// from the RNG, so their replays are unchanged.
    fn drop_acorn_now(&mut self) -> bool {
        let total = self.level.acorn_drops.unwrap_or(0);
        if self.acorns_dropped >= total {
            return false;
        }
        let on_board = self.cells.iter().filter(|c| c.tile.is_some_and(|t| t.is_acorn())).count();
        if on_board >= 2 || self.rng.below(8) != 0 {
            return false;
        }
        self.acorns_dropped += 1;
        true
    }

    /// Shuffles normal tiles until the board has a legal swap and no
    /// matches. Returns false if it had to fall back to redrawing.
    fn shuffle(&mut self) -> bool {
        let positions: Vec<(usize, usize)> = (0..self.rows)
            .flat_map(|r| (0..self.cols).map(move |c| (r, c)))
            .filter(|&(r, c)| matches!(self.tile(r, c), Some(t) if t.is_plain()) && !self.cells[self.idx(r, c)].vines)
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
            Goal::BreakBlockers => self.cells.iter().all(|c| c.blocker.is_none() && !c.vines),
            Goal::CollectAcorns { count } => self.acorns_collected >= count,
            Goal::CatchHummingbirds { count } => self.birds_caught >= count,
        })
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
        let mut weed_hit = false;
        let mut cascade = 1u32;
        let mut swapped: Vec<(usize, usize)> = Vec::new();
        // What the move itself fires before matching: power-up cells, and a
        // rainbow's target color when it was swapped with a gem.
        let mut fired: BTreeSet<(usize, usize)> = BTreeSet::new();
        let mut targets: BTreeMap<(usize, usize), u8> = BTreeMap::new();
        // A combo's own pieces (they don't fire again on their own) and what a
        // Butterfly carries.
        let mut used_up: BTreeSet<(usize, usize)> = BTreeSet::new();
        let mut payloads: BTreeMap<(usize, usize), Special> = BTreeMap::new();

        // Step 1: the move itself.
        match *mv {
            Move::Swap { a, b } => {
                let (ar, ac, br, bc) = (a[0] as usize, a[1] as usize, b[0] as usize, b[1] as usize);
                let ta = self.tile(ar, ac).unwrap();
                let tb = self.tile(br, bc).unwrap();
                self.set_tile(ar, ac, Some(tb));
                self.set_tile(br, bc, Some(ta));
                events.push(Event::Swapped { a, b });
                swapped = vec![(br, bc), (ar, ac)]; // first tile now at b, second at a
                // Step 2: two power-ups combine at the cell the moved piece
                // landed in; one power-up fires from the cell it moved into.
                if ta.is_special() && tb.is_special() {
                    self.combine(
                        (br, bc),
                        (ar, ac),
                        &mut fired,
                        &mut used_up,
                        &mut payloads,
                        &mut events,
                    );
                } else {
                    for (t, cell, other) in [(ta, (br, bc), tb), (tb, (ar, ac), ta)] {
                        if t.is_special() {
                            fired.insert(cell);
                            if t.special == Special::Rainbow {
                                targets.insert(cell, other.color);
                            }
                        }
                    }
                }
            }
            Move::Tap { cell } => {
                events.push(Event::Tapped { cell });
                fired.insert((cell[0] as usize, cell[1] as usize));
            }
            Move::Hammer { cell } => {
                // A hammer is a booster: it uses a hammer, not a move.
                self.hammers_left -= 1;
                events.push(Event::Hammered { cell });
                fired.insert((cell[0] as usize, cell[1] as usize));
            }
        }

        // Steps 3 to 8, once per cascade.
        let mut moved: BTreeSet<(usize, usize)> = BTreeSet::new();
        loop {
            let runs = self.find_runs();
            if runs.is_empty() && fired.is_empty() {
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
            let created = self.plan_specials(&runs, sw, &moved);
            let protected: BTreeSet<(usize, usize)> = created.keys().copied().collect();
            let mut clear: BTreeSet<(usize, usize)> =
                runs.iter().flat_map(|r| r.cells.iter().copied()).collect();
            clear.extend(std::mem::take(&mut fired));
            clear.retain(|p| !protected.contains(p));
            self.expand_activations(
                &mut clear,
                &protected,
                &std::mem::take(&mut used_up),
                &std::mem::take(&mut targets),
                &std::mem::take(&mut payloads),
                cascade,
                &mut events,
            );
            let (mut burst, hit_weed) = self.hit_blockers(&clear, &runs, cascade, &mut events);
            weed_hit |= hit_weed;
            // A seed pod's burst clears in the same cascade, before gravity
            // (rules v10). Through v9 it marked cells to clear next cascade,
            // after the refill, so a power-up that fell into them fired with
            // nothing touching it. A burst can fire power-ups and break more
            // pods, so repeat until no new pod bursts. Obstacles already hit
            // this cascade aren't hit again, and new power-ups stay protected.
            while !burst.is_empty() {
                let hit_now: BTreeSet<(usize, usize)> = events
                    .iter()
                    .filter_map(|e| match e {
                        Event::BlockerHit { cascade: k, cell, .. } if *k == cascade => {
                            Some((cell[0] as usize, cell[1] as usize))
                        }
                        _ => None,
                    })
                    .collect();
                let mut more: BTreeSet<(usize, usize)> = burst
                    .into_iter()
                    .filter(|&(r, c)| {
                        !clear.contains(&(r, c))
                            && !protected.contains(&(r, c))
                            && (self.tile(r, c).is_some() || self.blocker(r, c).is_some())
                    })
                    .collect();
                if more.is_empty() {
                    break;
                }
                // Everything already cleared counts as used up, so a power-up
                // never fires twice.
                self.expand_activations(
                    &mut more,
                    &protected,
                    &clear,
                    &BTreeMap::new(),
                    &BTreeMap::new(),
                    cascade,
                    &mut events,
                );
                let new: BTreeSet<(usize, usize)> = more.difference(&clear).copied().collect();
                clear.extend(new.iter().copied());
                let fresh: BTreeSet<(usize, usize)> =
                    new.iter().copied().filter(|p| !hit_now.contains(p)).collect();
                let (b, w) = self.hit_blockers(&fresh, &[], cascade, &mut events);
                burst = b;
                weed_hit |= w;
            }
            moved = self.clear_and_refill(&clear, &created, cascade, &mut events);
            cascade += 1;
            if cascade > MAX_CASCADES {
                break;
            }
        }

        // End-of-move rules (not after a winning move).
        if !self.goals_met() {
            self.end_of_move(weed_hit, &mut events);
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
            // Nothing at all can be played: the level is lost rather than
            // left with no moves.
            if self.legal_moves().is_empty() {
                self.stuck = true;
            }
        }

        // Step 10: end of move. A hammer costs no move.
        let is_hammer = matches!(mv, Move::Hammer { .. });
        if !is_hammer {
            self.moves_left -= 1;
        }
        self.moves_made += 1;
        if self.goals_met() {
            self.status = Status::Won;
        } else if self.lost_to_storm || self.stuck || self.moves_left == 0 {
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
            match cell.blocker {
                Some(bl) => {
                    feed(bl.kind as u64 + 1);
                    feed(bl.hp as u64);
                }
                None => feed(0),
            }
            feed(cell.vines as u64);
            feed(cell.bird as u64);
            if let Some(bl) = cell.blocker {
                feed(bl.petals as u64);
                feed(bl.group as u64);
            }
            match cell.tile {
                Some(t) => {
                    feed(t.color as u64);
                    feed(t.special as u64 + 1);
                    feed(t.storm as u64);
                }
                None => feed(u64::MAX),
            }
        }
        feed(self.moves_left as u64);
        feed(self.hammers_left as u64);
        feed(self.acorns_collected as u64);
        // Only when used, so replays from before acorn drops hash the same.
        if self.acorns_dropped > 0 {
            feed(0xac0e + self.acorns_dropped as u64);
        }
        feed(self.birds_caught as u64);
        feed(self.lost_to_storm as u64);
        // Only when set, so every replay recorded before it existed hashes the same.
        if self.stuck {
            feed(0x5717c4);
        }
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
                Goal::BreakBlockers => {
                    // A planter box counts once.
                    let mut groups = BTreeSet::new();
                    let left = self
                        .cells
                        .iter()
                        .filter(|c| match c.blocker {
                            Some(bl) if bl.kind == BlockerKind::Planter => groups.insert(bl.group),
                            Some(_) => true,
                            None => c.vines,
                        })
                        .count();
                    serde_json::json!({"type": "break_blockers", "left": left, "met": left == 0})
                }
                Goal::CollectAcorns { count } => {
                    serde_json::json!({"type": "collect_acorns", "count": count,
                                       "collected": self.acorns_collected, "met": self.acorns_collected >= count,
                                       "to_come": self.level.acorn_drops.unwrap_or(0).saturating_sub(self.acorns_dropped)})
                }
                Goal::CatchHummingbirds { count } => {
                    serde_json::json!({"type": "catch_hummingbirds", "count": count,
                                       "caught": self.birds_caught, "met": self.birds_caught >= count})
                }
            })
            .collect()
    }

    /// What a renderer needs: the board and the counters.
    pub fn view(&self) -> serde_json::Value {
        let acorns = self.level.goals.iter().any(|g| matches!(g, Goal::CollectAcorns { .. }));
        let board: Vec<Vec<serde_json::Value>> = (0..self.rows)
            .map(|r| {
                (0..self.cols)
                    .map(|c| {
                        let cell = &self.cells[self.idx(r, c)];
                        let exit = acorns && cell.playable && (r + 1..self.rows).all(|rr| !self.cells[self.idx(rr, c)].playable);
                        serde_json::json!({"playable": cell.playable, "jelly": cell.jelly, "tile": cell.tile,
                                           "blocker": cell.blocker, "vines": cell.vines, "bird": cell.bird,
                                           "exit": exit})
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
            "hammers_left": self.hammers_left,
            "moves_made": self.moves_made,
            "score": self.score,
            "status": self.status,
            "lost_to_storm": self.lost_to_storm,
            "stuck": self.stuck,
            "goals": self.goal_progress(),
            "rules_version": self.rules_version,
        })
    }
}

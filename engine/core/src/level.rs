//! Level files: board layout, colors, spawn weights, move limit and goals.

use serde::{Deserialize, Serialize};

pub const MAX_SIZE: usize = 12;
pub const MIN_COLORS: u8 = 3;
pub const MAX_COLORS: u8 = 6;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Goal {
    /// Every jelly cell reaches strength 0.
    ClearJelly,
    /// Clear at least `count` tiles of `color`.
    CollectColor { color: u8, count: u32 },
    /// Reach at least `score` points. (No level uses this since Dec 2026.)
    Score { score: u64 },
    /// Clear every obstacle: logs, stones, seed pods, flowers, planter
    /// boxes, weeds and thorny vines.
    BreakBlockers,
    /// Bring `count` acorns down to the bottom row.
    CollectAcorns { count: u32 },
    /// Catch `count` hummingbirds.
    CatchHummingbirds { count: u32 },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Level {
    pub id: u32,
    pub rows: usize,
    pub cols: usize,
    pub colors: u8,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub spawn_weights: Option<Vec<u32>>,
    pub moves: u32,
    pub layout: Vec<String>,
    pub goals: Vec<Goal>,
    /// Hammers the player has at the start of the level. `None` means
    /// DEFAULT_HAMMERS. A player inventory can set this when it exists.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub hammers: Option<u32>,
    /// Moves a storm cloud gives the player before the level is lost.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub storm_moves: Option<u32>,
    /// Acorns that arrive from the top during play, on top of any placed in
    /// the layout. The acorn goal counts both.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub acorn_drops: Option<u32>,
    /// Power-ups placed on the board when the level starts, a start booster:
    /// "hose" (a Garden Hose, its direction from the game's RNG), "sprinkler",
    /// "rainbow", or "butterfly". Each replaces a plain gem chosen with the
    /// game's RNG, never on moss, vines, or an obstacle.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub start_powerups: Option<Vec<String>>,
}

/// The power-up names a level's `start_powerups` can use.
pub const START_POWERUPS: [&str; 4] = ["hose", "sprinkler", "rainbow", "butterfly"];
pub const MAX_START_POWERUPS: usize = 6;

pub const DEFAULT_HAMMERS: u32 = 3;

/// A blocker fills a cell until it's broken. A log takes a hit from a match
/// next to it or from a power-up; a stone only from a power-up.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum BlockerKind {
    Log,
    Stone,
    SeedPod,
    Flower,
    Planter,
    Weed,
}

impl Level {
    pub fn from_json(json: &str) -> Result<Level, String> {
        let level: Level =
            serde_json::from_str(json).map_err(|e| format!("bad level JSON: {e}"))?;
        level.validate()?;
        Ok(level)
    }

    pub fn validate(&self) -> Result<(), String> {
        if self.rows == 0 || self.cols == 0 || self.rows > MAX_SIZE || self.cols > MAX_SIZE {
            return Err(format!("board must be 1x1 to {MAX_SIZE}x{MAX_SIZE}"));
        }
        if self.colors < MIN_COLORS || self.colors > MAX_COLORS {
            return Err(format!("colors must be {MIN_COLORS} to {MAX_COLORS}"));
        }
        if let Some(list) = &self.start_powerups {
            if list.len() > MAX_START_POWERUPS {
                return Err(format!("at most {MAX_START_POWERUPS} start power-ups"));
            }
            if let Some(bad) = list.iter().find(|n| !START_POWERUPS.contains(&n.as_str())) {
                return Err(format!("unknown start power-up {bad:?}"));
            }
        }
        if self.layout.len() != self.rows {
            return Err("layout must have one string per row".into());
        }
        for row in &self.layout {
            if row.chars().count() != self.cols {
                return Err("every layout row must have `cols` characters".into());
            }
            if let Some(ch) = row.chars().find(|c| !matches!(c, '.' | '#' | 'J' | 'K' | '1'..='9' | 'F' | 'P' | 'W' | 'V' | 'A' | 'S' | 'H')) {
                return Err(format!("unknown layout character {ch:?}"));
            }
        }
        if let Some(w) = &self.spawn_weights {
            if w.len() != self.colors as usize {
                return Err("spawn_weights must have one weight per color".into());
            }
            if w.iter().all(|&x| x == 0) {
                return Err("spawn_weights can't all be zero".into());
            }
            if w.iter().map(|&x| x as u64).sum::<u64>() > u32::MAX as u64 {
                return Err("spawn_weights sum is too large".into());
            }
        }
        if self.moves == 0 {
            return Err("moves must be positive".into());
        }
        if self.goals.is_empty() {
            return Err("a level needs at least one goal".into());
        }
        for g in &self.goals {
            if let Goal::CollectColor { color, .. } = g {
                if *color >= self.colors {
                    return Err("collect_color goal uses a color the level doesn't have".into());
                }
            }
        }
        Ok(())
    }

    pub fn weights(&self) -> Vec<u32> {
        self.spawn_weights
            .clone()
            .unwrap_or_else(|| vec![1; self.colors as usize])
    }

    /// (playable, starting jelly strength) for a cell.
    pub fn cell_spec(&self, r: usize, c: usize) -> (bool, u8) {
        match self.layout[r].chars().nth(c).unwrap() {
            '#' => (false, 0),
            'J' => (true, 1),
            'K' => (true, 2),
            _ => (true, 0),
        }
    }

    /// The blocker a cell starts with, and its hits: `1`-`3` a log, `4`-`6`
    /// a stone, `7`-`9` a seed pod (1-3 hits each), `F` a flower (four
    /// petals), `P` part of a planter box (one hit per cell of the box), `W`
    /// a weed (1 hit).
    pub fn blocker_spec(&self, r: usize, c: usize) -> Option<(BlockerKind, u8)> {
        match self.layout[r].chars().nth(c).unwrap() {
            ch @ '1'..='3' => Some((BlockerKind::Log, ch as u8 - b'0')),
            ch @ '4'..='6' => Some((BlockerKind::Stone, ch as u8 - b'3')),
            ch @ '7'..='9' => Some((BlockerKind::SeedPod, ch as u8 - b'6')),
            'F' => Some((BlockerKind::Flower, 4)),
            'P' => Some((BlockerKind::Planter, 1)),
            'W' => Some((BlockerKind::Weed, 1)),
            _ => None,
        }
    }

    /// The layout letter at a cell, for the pieces that sit on gems: `V`
    /// thorny vines, `A` an acorn, `S` a storm cloud, `H` a hummingbird.
    pub fn letter(&self, r: usize, c: usize) -> char {
        self.layout[r].chars().nth(c).unwrap()
    }
}

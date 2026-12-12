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
    /// Reach at least `score` points.
    Score { score: u64 },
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
    /// A test board: no goals, unlimited moves and hammers, never ends.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub sandbox: bool,
}

pub const DEFAULT_HAMMERS: u32 = 3;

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
        if self.layout.len() != self.rows {
            return Err("layout must have one string per row".into());
        }
        for row in &self.layout {
            if row.chars().count() != self.cols {
                return Err("every layout row must have `cols` characters".into());
            }
            if let Some(ch) = row.chars().find(|c| !matches!(c, '.' | '#' | 'J' | 'K')) {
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
        if self.moves == 0 && !self.sandbox {
            return Err("moves must be positive".into());
        }
        if self.goals.is_empty() && !self.sandbox {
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
}

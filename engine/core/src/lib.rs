//! Gem Garden match-3 rules engine. The rules are specified in engine/RULES.md;
//! this crate is the reference implementation shared by the browser (WASM)
//! and the simulator (Python).

pub mod bot;
pub mod generate;
pub mod game;
pub mod level;
pub mod rng;

pub use game::{Blocker, Event, Game, Move, Special, Status, Tile, NO_COLOR, RULES_VERSION};
pub use level::{BlockerKind, Goal, Level, DEFAULT_HAMMERS};
pub use rng::Pcg32;
pub use bot::{bot_play, bot_play_combo, bot_play_plan, bot_play_search, bot_score, closest_power_ups, goal_work_left, move_options, PlanStats};
pub use generate::{generate, generate_hard, tune_moves, GenParams, TuneReport};

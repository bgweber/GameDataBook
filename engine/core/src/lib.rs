//! Gem Garden match-3 rules engine. The rules are specified in engine/RULES.md;
//! this crate is the reference implementation shared by the browser (WASM)
//! and the simulator (Python).

pub mod game;
pub mod level;
pub mod rng;

pub use game::{Blocker, Event, Game, Move, Special, Status, Tile, NO_COLOR, RULES_VERSION};
pub use level::{BlockerKind, Goal, Level, DEFAULT_HAMMERS};
pub use rng::Pcg32;

//! Thin PyO3 wrapper. Everything crosses the boundary as JSON strings so the
//! Python API matches the WASM API; match3/__init__.py adds the Python face.

use match3_core::{generate, generate_hard, tune_moves, GenParams, bot_play_plan, bot_play_search, move_options, Event, Game, Level, Move, PlanStats, RULES_VERSION};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

fn err(e: String) -> PyErr {
    PyValueError::new_err(e)
}

#[pyclass(name = "RawGame", module = "match3._match3")]
#[derive(Clone)]
struct RawGame {
    inner: Game,
}

#[pymethods]
impl RawGame {
    #[new]
    fn new(level_json: &str, seed: u64) -> PyResult<Self> {
        let level = Level::from_json(level_json).map_err(err)?;
        Ok(RawGame {
            inner: Game::new(level, seed).map_err(err)?,
        })
    }

    #[staticmethod]
    fn from_json(state_json: &str) -> PyResult<Self> {
        Ok(RawGame {
            inner: Game::from_json(state_json).map_err(err)?,
        })
    }

    fn to_json(&self) -> String {
        self.inner.to_json()
    }

    fn legal_moves_json(&self) -> String {
        serde_json::to_string(&self.inner.legal_moves()).unwrap()
    }

    fn legal_swaps_json(&self) -> String {
        serde_json::to_string(&self.inner.legal_swaps()).unwrap()
    }

    /// Plays a move given as JSON and returns the events as JSON.
    fn step_json(&mut self, move_json: &str) -> PyResult<String> {
        let mv: Move =
            serde_json::from_str(move_json).map_err(|e| err(format!("bad move JSON: {e}")))?;
        let events = self.inner.step(&mv).map_err(err)?;
        Ok(serde_json::to_string(&events).unwrap())
    }

    fn view_json(&self) -> String {
        self.inner.view().to_string()
    }

    fn state_hash(&self) -> u64 {
        self.inner.state_hash()
    }

    /// Every legal move from here with what each bot would make of it
    /// (core/src/bot.rs, move_options), as JSON. Reads the game only.
    #[pyo3(signature = (bot_seed=0, rollouts=0, depth=3))]
    fn move_options_json(&self, bot_seed: u64, rollouts: u32, depth: u32) -> String {
        move_options(&self.inner, bot_seed, rollouts, depth).to_string()
    }

    fn clone_game(&self) -> Self {
        self.clone()
    }

    #[getter]
    fn status(&self) -> String {
        serde_json::to_value(self.inner.status)
            .unwrap()
            .as_str()
            .unwrap()
            .to_string()
    }

    #[getter]
    fn score(&self) -> u64 {
        self.inner.score
    }

    #[getter]
    fn moves_left(&self) -> u32 {
        self.inner.moves_left
    }

    #[getter]
    fn moves_made(&self) -> u32 {
        self.inner.moves_made
    }
}

/// Plays a whole level as the engine's skill bot (core/src/bot.rs) and
/// returns the outcome as JSON: status, moves used, score, the moves played,
/// the final view's goals, and the state hash.
#[pyfunction]
#[pyo3(signature = (level_json, seed, skill, bot_seed, combo=0.0, setup=0.0))]
fn bot_play_json(level_json: &str, seed: u64, skill: f64, bot_seed: u64, combo: f64, setup: f64) -> PyResult<String> {
    let level = Level::from_json(level_json).map_err(err)?;
    let (g, moves, stats) = bot_play_plan(&level, seed, skill, bot_seed, combo, setup);
    outcome(&level, seed, g, moves, stats)
}

/// Plays a whole level with the Monte Carlo search bot (core/src/bot.rs) and
/// returns the same JSON as bot_play_json.
#[pyfunction]
#[pyo3(signature = (level_json, seed, bot_seed, rollouts=4, depth=4))]
fn bot_search_json(level_json: &str, seed: u64, bot_seed: u64, rollouts: u32, depth: u32) -> PyResult<String> {
    let level = Level::from_json(level_json).map_err(err)?;
    let (g, moves) = bot_play_search(&level, seed, bot_seed, rollouts, depth);
    outcome(&level, seed, g, moves, PlanStats::default())
}

fn outcome(level: &Level, seed: u64, g: Game, moves: Vec<Move>, stats: PlanStats) -> PyResult<String> {
    // Power-ups made, fired, and combined, from a replay of the same moves
    // (the detailed telemetry a playtest build logs, Chapter 12).
    let (mut made, mut fired, mut combos) = (0u32, 0u32, 0u32);
    let mut r = Game::new(level.clone(), seed).map_err(err)?;
    for m in &moves {
        for e in r.step(m).map_err(err)? {
            match e {
                Event::SpecialCreated { .. } => made += 1,
                Event::SpecialActivated { .. } => fired += 1,
                Event::Combined { .. } => combos += 1,
                _ => {}
            }
        }
    }
    let view = g.view();
    Ok(serde_json::json!({
        "status": g.status,
        "moves_used": g.moves_made,
        "score": g.score,
        "moves": moves,
        "goals": view["goals"],
        "state_hash": format!("{:016x}", g.state_hash()),
        "power_ups_made": made,
        "power_ups_fired": fired,
        "combos": combos,
        "setup_moves": stats.setup_moves,
        "setup_at": stats.setup_at,
        "planned_power_ups": stats.power_up_moves,
    })
    .to_string())
}

/// A level from the generator's passes (core/src/generate.rs, Chapter 23).
/// Settings are JSON; any left out take their defaults.
#[pyfunction]
fn generate_level_json(seed: u64, params_json: &str) -> PyResult<String> {
    let p: GenParams = serde_json::from_str(params_json).map_err(|e| err(format!("bad settings JSON: {e}")))?;
    Ok(serde_json::to_string(&generate(seed, &p)).unwrap())
}

/// Sets a level's move limit from skill-`skill` bot playouts so the bot
/// wins a share `target`. Returns {"level": ..., "report": ...}.
#[pyfunction]
fn tune_moves_json(level_json: &str, seed: u64, games: u32, skill: f64, target: f64) -> PyResult<String> {
    let level = Level::from_json(level_json).map_err(err)?;
    let (l, r) = tune_moves(&level, seed, games, skill, target);
    Ok(serde_json::json!({"level": l, "report": r}).to_string())
}

/// The web game's "Generate level": a random hard level the skill-1 bot can
/// finish. Returns {"level": ..., "report": ...}.
#[pyfunction]
fn generate_hard_json(seed: u64) -> String {
    let (l, r) = generate_hard(seed);
    serde_json::json!({"level": l, "report": r}).to_string()
}

#[pymodule]
fn _match3(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<RawGame>()?;
    m.add_function(wrap_pyfunction!(bot_play_json, m)?)?;
    m.add_function(wrap_pyfunction!(bot_search_json, m)?)?;
    m.add_function(wrap_pyfunction!(generate_level_json, m)?)?;
    m.add_function(wrap_pyfunction!(tune_moves_json, m)?)?;
    m.add_function(wrap_pyfunction!(generate_hard_json, m)?)?;
    m.add("RULES_VERSION", RULES_VERSION)?;
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}

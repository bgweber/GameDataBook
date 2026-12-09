//! Thin PyO3 wrapper. Everything crosses the boundary as JSON strings so the
//! Python API matches the WASM API; match3/__init__.py adds the Python face.

use match3_core::{Game, Level, Move, RULES_VERSION};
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

#[pymodule]
fn _match3(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<RawGame>()?;
    m.add("RULES_VERSION", RULES_VERSION)?;
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}

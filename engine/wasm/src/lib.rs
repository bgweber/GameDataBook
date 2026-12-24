//! wasm-bindgen wrapper for the browser. JSON strings in and out, matching
//! the Python API, so the web client and the simulator see the same shapes.

use match3_core::{generate_hard, Game, Level, Move, RULES_VERSION};
use wasm_bindgen::prelude::*;

#[wasm_bindgen]
pub fn rules_version() -> u32 {
    RULES_VERSION
}

/// The "Generate level" button: a random hard level the skill-1 bot can
/// finish, as JSON {"level": ..., "report": ...} (core/src/generate.rs).
#[wasm_bindgen(js_name = generateHard)]
pub fn generate_hard_level(seed: u32) -> String {
    let (level, report) = generate_hard(seed as u64);
    serde_json::json!({"level": level, "report": report}).to_string()
}

#[wasm_bindgen(js_name = Game)]
pub struct WasmGame {
    inner: Game,
}

#[wasm_bindgen(js_class = Game)]
impl WasmGame {
    /// Seeds are u32 on the JS side so they survive as plain numbers.
    #[wasm_bindgen(constructor)]
    pub fn new(level_json: &str, seed: u32) -> Result<WasmGame, JsError> {
        let level = Level::from_json(level_json).map_err(|e| JsError::new(&e))?;
        let inner = Game::new(level, seed as u64).map_err(|e| JsError::new(&e))?;
        Ok(WasmGame { inner })
    }

    #[wasm_bindgen(js_name = fromJson)]
    pub fn from_json(state_json: &str) -> Result<WasmGame, JsError> {
        Ok(WasmGame {
            inner: Game::from_json(state_json).map_err(|e| JsError::new(&e))?,
        })
    }

    #[wasm_bindgen(js_name = toJson)]
    pub fn to_json(&self) -> String {
        self.inner.to_json()
    }

    #[wasm_bindgen(js_name = legalMoves)]
    pub fn legal_moves(&self) -> String {
        serde_json::to_string(&self.inner.legal_moves()).unwrap()
    }

    #[wasm_bindgen(js_name = legalSwaps)]
    pub fn legal_swaps(&self) -> String {
        serde_json::to_string(&self.inner.legal_swaps()).unwrap()
    }

    /// Plays a move given as JSON; returns the events as JSON.
    pub fn step(&mut self, move_json: &str) -> Result<String, JsError> {
        let mv: Move = serde_json::from_str(move_json)
            .map_err(|e| JsError::new(&format!("bad move JSON: {e}")))?;
        let events = self.inner.step(&mv).map_err(|e| JsError::new(&e))?;
        Ok(serde_json::to_string(&events).unwrap())
    }

    pub fn view(&self) -> String {
        self.inner.view().to_string()
    }

    /// Hex string, since u64 doesn't fit a JS number.
    #[wasm_bindgen(js_name = stateHash)]
    pub fn state_hash(&self) -> String {
        format!("{:016x}", self.inner.state_hash())
    }
}

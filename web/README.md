# Gem Garden web game

The browser version of Gem Garden. It draws the board and handles input;
every rule runs in the Rust engine (`../engine`), compiled to WebAssembly.
After each move the engine returns an event list (swapped, matched, cleared,
fell, spawned, ...) and the board animates those events, so what you see is
exactly what the simulator would compute for the same move.

Run it with Docker from the repo root:

```bash
docker compose up --build    # then open http://localhost:8080
```

For development (needs Rust with the `wasm32-unknown-unknown` target and the
`wasm-bindgen` CLI at the version in `engine/Cargo.lock`):

```bash
npm install
npm run wasm    # build the engine into src/wasm/
npm run dev     # http://localhost:8080 with hot reload
```

- `?level=2&seed=123` in the URL replays the same board.
- "Last move's events" shows the raw events the engine returned.
- "download replay" saves the level, seed and moves as JSON.
- **Sign in** uses made-up local accounts (a stand-in for Google sign-in, with
  the same token fields). The **Identity** panel shows the browser ID,
  session ID, account and token claims, and how this browser was linked to
  accounts. Nothing leaves the browser.
- `window.gemGarden` exposes `play(move)`, `view()` and `engine()` for
  scripted tests.

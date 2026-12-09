#!/bin/sh
# Builds the Rust engine for the browser into web/src/wasm/ (for local
# development; the Docker build does the same thing). Needs the
# wasm32-unknown-unknown target and a wasm-bindgen CLI whose version matches
# engine/Cargo.lock:
#   rustup target add wasm32-unknown-unknown
#   cargo install wasm-bindgen-cli --version <version in Cargo.lock> --locked
set -e
cd "$(dirname "$0")/../../engine"
cargo build --profile wasm --target wasm32-unknown-unknown -p match3-wasm
wasm-bindgen --target web --remove-name-section --remove-producers-section --out-dir ../web/src/wasm \
  target/wasm32-unknown-unknown/wasm/match3_wasm.wasm

# Builds Gem Garden for the browser and serves it with nginx.
#   docker compose up --build   then open http://localhost:8080
#
# Stage 1 compiles the Rust engine to WebAssembly, stage 2 builds the web
# client, stage 3 is a small static web server. Readers need only Docker.

# ---- 1. Rust engine -> WebAssembly ------------------------------------------
FROM rust:1-slim AS wasm
RUN apt-get update \
 && apt-get install -y --no-install-recommends pkg-config libssl-dev \
 && rm -rf /var/lib/apt/lists/* \
 && rustup target add wasm32-unknown-unknown
WORKDIR /src/engine
# The wasm-bindgen CLI must match the library version in Cargo.lock exactly.
# tr strips Windows line endings (a Windows checkout has them), which would
# otherwise stop the pattern from matching.
COPY engine/Cargo.lock ./
RUN WBG=$(tr -d '\r' < Cargo.lock | sed -n '/^name = "wasm-bindgen"$/{n;s/^version = "\(.*\)"$/\1/p;}') \
 && test -n "$WBG" \
 && echo "wasm-bindgen $WBG" \
 && cargo install wasm-bindgen-cli --version "$WBG" --locked
COPY engine/ ./
RUN cargo build --profile wasm --target wasm32-unknown-unknown -p match3-wasm \
 && wasm-bindgen --target web --remove-name-section --remove-producers-section \
      --out-dir /out target/wasm32-unknown-unknown/wasm/match3_wasm.wasm

# ---- 2. Web client -----------------------------------------------------------
FROM node:22-slim AS web
WORKDIR /src/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
COPY engine/levels/ /src/engine/levels/
COPY --from=wasm /out/ ./src/wasm/
RUN npm run build

# ---- 3. Static server --------------------------------------------------------
FROM nginx:1-alpine
COPY --from=web /src/web/dist/ /usr/share/nginx/html/
EXPOSE 80

import { defineConfig } from "vite";

export default defineConfig({
  // Relative asset paths, so the same build works at the root of a server
  // (Docker, http://localhost:8080/) and in a subfolder (the public site,
  // https://bgweber.github.io/GameDataBook/play/).
  base: "./",
  // Levels are read from ../engine/levels, outside this folder.
  server: { port: 8080, fs: { allow: [".."] } },
  build: { target: "es2022" },
});

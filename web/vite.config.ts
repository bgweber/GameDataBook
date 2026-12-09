import { defineConfig } from "vite";

export default defineConfig({
  // Levels are read from ../engine/levels, outside this folder.
  server: { port: 8080, fs: { allow: [".."] } },
  build: { target: "es2022" },
});

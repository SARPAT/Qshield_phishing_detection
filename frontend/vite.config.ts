/// <reference types="vitest" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

// Paper results are read straight from experiments/*/outputs at build time, so the
// Research page always matches what is committed. Docker builds therefore use the
// repo root as context: `docker build -f frontend/Dockerfile .`
const experiments = path.resolve(__dirname, "../experiments");

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  resolve: { alias: { "@experiments": experiments } },
  define: { __MOCK__: JSON.stringify(mode === "mock" || process.env.VITE_MOCK === "true") },
  server: {
    port: 5173,
    fs: { allow: [path.resolve(__dirname), experiments] },
    proxy: mode === "mock" ? undefined : { "/api": process.env.VITE_BACKEND ?? "http://localhost:8080" },
  },
  build: { chunkSizeWarningLimit: 1200 },
  test: { environment: "node" },
}));

import { defineConfig } from "vite";

// The AI runs in the Python server; while working on the window, questions to it are passed on.
export default defineConfig({ base: "./", server: { port: 5188, strictPort: true, host: "127.0.0.1", proxy: { "/api": { target: "http://127.0.0.1:8811", changeOrigin: true } } }, build: { target: "es2022", chunkSizeWarningLimit: 1200 } });

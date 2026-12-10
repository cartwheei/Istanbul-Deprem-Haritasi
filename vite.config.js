import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// GitHub Pages serves the app from /Istanbul-Deprem-Haritasi/
export default defineConfig(({ command }) => ({
  base: command === "build" ? "/Istanbul-Deprem-Haritasi/" : "/",
  plugins: [react()],
  server: { port: 3000 },
  // mapbox-gl alone is ~1.7 MB minified; that is expected for a map app.
  build: { chunkSizeWarningLimit: 2500 },
}));

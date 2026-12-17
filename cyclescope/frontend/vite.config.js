import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// /api is proxied to FastAPI so the browser sees one origin (video Range requests work too).
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": process.env.CYCLESCOPE_ORANGE ? "http://127.0.0.1:8100" : "http://localhost:8000" } },
});

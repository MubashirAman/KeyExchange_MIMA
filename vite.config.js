import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "127.0.0.1",
    proxy: Object.fromEntries(
      ["/api", "/docs", "/openapi.json", "/swagger"].map((path) => [
        path,
        process.env.KX_API || "http://127.0.0.1:8790",
      ]),
    ),
  },
});

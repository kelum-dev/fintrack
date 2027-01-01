import { fileURLToPath } from "node:url"

import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vitest/config"

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    // Lets code import "@/components/..." from any folder. tsconfig.json has the same rule.
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    port: 5173,
    // Stop if the port is taken. On another port, the API would refuse every change.
    strictPort: true,
    proxy: {
      // The browser sees one address for the app and the API, so the login cookie works.
      // Vite passes the Origin header on unchanged, which the API's check for other
      // websites depends on.
      "/api": "http://127.0.0.1:8000",
    },
  },
  test: {
    // A simulated browser page for components to appear in.
    environment: "jsdom",
    setupFiles: "./src/testing/setup.ts",
  },
})

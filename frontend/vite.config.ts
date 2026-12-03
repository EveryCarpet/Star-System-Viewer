import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export default defineConfig({
  plugins: [
    react(),
    {
      name: "ssv-license-documents",
      apply: "build",
      generateBundle() {
        // Emit distribution documents without widening the development server's access.
        for (const fileName of ["LICENSE", "NOTICE", "LICENSING.md", "THIRD_PARTY_NOTICES.md"]) {
          this.emitFile({
            type: "asset",
            fileName,
            source: readFileSync(new URL("../" + fileName, import.meta.url)),
          });
        }
      },
    },
  ],
  server: {
    host: "0.0.0.0",
    port: 5173,
    fs: {
      // Lazy JSON requests are not module imports, so Vite must allow them explicitly.
      // Do not expose the repository root, backend data or raw astronomy assets.
      allow: [
        fileURLToPath(new URL(".", import.meta.url)),
        fileURLToPath(new URL("../public/assets/js/locales", import.meta.url)),
      ],
    },
  },
});

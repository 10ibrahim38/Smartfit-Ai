import { defineConfig } from "vite";

// Builds one self-executing file (widget.js) that the FastAPI service serves at /widget.js.
export default defineConfig({
  esbuild: { jsx: "automatic", jsxImportSource: "preact" },
  build: {
    outDir: "../api/static",
    emptyOutDir: false,
    lib: { entry: "src/main.tsx", name: "SmartFit", formats: ["iife"], fileName: () => "widget.js" },
    minify: "esbuild",
    target: "es2020", // import() loads widget-camera.js only when the shopper picks the camera or upload
  },
});

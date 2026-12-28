import { defineConfig } from "vite";

// WG-04: the pose engine is a second file (widget-camera.js, an ES module) that widget.js imports only when the
// shopper chooses the camera or photo upload, so the MediaPipe code never counts against widget.js's 50 KB budget.
export default defineConfig({
  build: {
    outDir: "../api/static",
    emptyOutDir: false,
    lib: { entry: "src/camera/engine.ts", formats: ["es"], fileName: () => "widget-camera.js" },
    minify: "esbuild",
    target: "es2020",
  },
});

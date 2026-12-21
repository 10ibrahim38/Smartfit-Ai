/**
 * WG-04 on-device pose engine, built as a separate file (widget-camera.js) so widget.js stays small.
 * It is downloaded only when a shopper chooses the camera or photo upload, together with MediaPipe's
 * runtime and pose model, which are served by our own API under /vendor/mediapipe/. No image leaves the device here.
 */
import { PoseLandmarker, type WasmFileset } from "@mediapipe/tasks-vision";
import { assess, brightness, type Assessment, type Lm, type View } from "./checks";

export type { Assessment, View };
export type Engine = {
  /** Checks the current camera frame. */
  assessVideo(video: HTMLVideoElement, view: View): Assessment;
  /** Checks an uploaded photo (already drawn onto a canvas). */
  assessImage(image: HTMLCanvasElement, view: View): Promise<Assessment>;
  close(): void;
};

export const MEDIAPIPE_VERSION = "1.5.0";

export async function createEngine(base: string): Promise<Engine> {
  const dir = `${base}/vendor/mediapipe/${MEDIAPIPE_VERSION}`;
  const fileset: WasmFileset = {
    wasmLoaderPath: `${dir}/vision_wasm_internal.js`,
    wasmBinaryPath: `${dir}/vision_wasm_internal.wasm`,
  };
  const options = (delegate: "GPU" | "CPU") => ({
    baseOptions: { modelAssetPath: `${dir}/pose_landmarker_lite.task`, delegate },
    runningMode: "VIDEO" as const,
    numPoses: 2, // two people detected -> "Only one person in the frame, please"
  });
  let landmarker: PoseLandmarker;
  try {
    landmarker = await PoseLandmarker.createFromOptions(fileset, options("GPU"));
  } catch {
    landmarker = await PoseLandmarker.createFromOptions(fileset, options("CPU")); // devices without WebGL2
  }

  let mode: "VIDEO" | "IMAGE" = "VIDEO";
  let lastTs = 0;
  let previous: Lm[] | null = null;
  const sample = document.createElement("canvas");
  sample.width = sample.height = 24;
  const ctx = sample.getContext("2d", { willReadFrequently: true })!;
  const luma = (src: CanvasImageSource) => {
    ctx.drawImage(src, 0, 0, 24, 24);
    return brightness(ctx.getImageData(0, 0, 24, 24).data);
  };

  return {
    assessVideo(video, view) {
      const ts = Math.max(performance.now(), lastTs + 1); // MediaPipe needs increasing timestamps
      lastTs = ts;
      const res = landmarker.detectForVideo(video, ts);
      const a = assess(res.landmarks as Lm[][], video.videoWidth, video.videoHeight, luma(video), view, previous);
      previous = a.pose;
      return a;
    },
    async assessImage(image, view) {
      if (mode !== "IMAGE") { await landmarker.setOptions({ runningMode: "IMAGE" }); mode = "IMAGE"; }
      const res = landmarker.detect(image);
      await landmarker.setOptions({ runningMode: "VIDEO" });
      mode = "VIDEO";
      previous = null;
      return assess(res.landmarks as Lm[][], image.width, image.height, luma(image), view);
    },
    close() { landmarker.close(); },
  };
}

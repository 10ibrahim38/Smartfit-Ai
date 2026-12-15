// Copies the static export (out/) into apps/api/static/dashboard so one Cloud Run service serves everything.
import { cpSync, existsSync, mkdirSync } from "node:fs";
const dest = new URL("../../api/static/dashboard/", import.meta.url);
if (!existsSync(new URL("../out/", import.meta.url))) throw new Error("Run `npm run build` first.");
mkdirSync(dest, { recursive: true });
cpSync(new URL("../out/", import.meta.url), dest, { recursive: true, force: true });
console.log("Dashboard copied to apps/api/static/dashboard");

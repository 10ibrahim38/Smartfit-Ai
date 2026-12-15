// CI guard for the WG-01 budget: widget.js must stay under 50 KB gzipped.
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
const file = new URL("../../api/static/widget.js", import.meta.url);
const kb = gzipSync(readFileSync(file)).length / 1024;
console.log(`widget.js: ${kb.toFixed(1)} KB gzipped (budget 50 KB)`);
if (kb > 50) process.exit(1);

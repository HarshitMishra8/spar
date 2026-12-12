// Copies Monaco's editor files into public/ so the editor works offline
// (by default @monaco-editor/react downloads Monaco from a CDN).
import { cpSync, existsSync } from "fs";
import { dirname, join } from "path";
import { fileURLToPath } from "url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const src = join(root, "node_modules", "monaco-editor", "min", "vs");
const dest = join(root, "public", "monaco", "vs");
if (!existsSync(src)) {
  console.warn("monaco-editor is not installed; skipping copy");
} else {
  cpSync(src, dest, { recursive: true });
  console.log("Monaco copied to public/monaco/vs");
}

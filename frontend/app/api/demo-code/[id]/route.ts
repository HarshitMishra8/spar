import { promises as fs } from "fs";
import path from "path";
import { NextResponse } from "next/server";

// Serves the intentionally wrong demo solutions (buggy_*.cpp, wrong_*.cpp)
// from /demo/problems/<id>/ and /demo/generated/<id>/ in the repo.
const DEMO_ROOT = process.env.SPAR_DEMO_DIR || path.join(process.cwd(), "..", "demo");

export async function GET(_req: Request, ctx: { params: Promise<{ id: string }> }) {
  const { id } = await ctx.params;
  if (!/^[A-Za-z0-9_-]+$/.test(id)) return NextResponse.json([], { status: 400 });

  for (const sub of ["problems", "generated"]) {
    const dir = path.join(DEMO_ROOT, sub, id);
    try {
      const files = (await fs.readdir(dir))
        .filter((f) => /^(buggy|wrong)_.*\.cpp$/.test(f))
        .sort();
      if (files.length === 0) continue;
      const out = await Promise.all(
        files.map(async (name) => ({ name, code: await fs.readFile(path.join(dir, name), "utf8") })),
      );
      return NextResponse.json(out);
    } catch {
      /* folder missing: try the next one */
    }
  }
  return NextResponse.json([]);
}

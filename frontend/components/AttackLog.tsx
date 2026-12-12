"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import type { RedTeamResponse } from "@/lib/types";

interface Line {
  text: string;
  tone?: "muted" | "bad" | "ok" | "accent";
}

const oneLine = (s: string, max = 60) => {
  const flat = s.trim().replace(/\s+/g, " ");
  return flat.length > max ? flat.slice(0, max - 1) + "…" : flat;
};

function script(data: RedTeamResponse): Line[] {
  const lines: Line[] = [
    { text: "▸ reading your code", tone: "muted" },
    { text: `▸ found ${data.assumptions.length} hidden assumption${data.assumptions.length === 1 ? "" : "s"}`, tone: "accent" },
  ];
  for (const a of data.assumptions) {
    lines.push({ text: `  ${a.id} [${a.category}] line ${a.line}: ${oneLine(a.description, 70)}` });
  }
  data.tests.forEach((t, i) => {
    lines.push({ text: `▸ attack ${i + 1} → ${t.assumption_id}   input: ${oneLine(t.input, 40)}`, tone: "muted" });
    lines.push({ text: `    validated against constraints ✓   brute force says: ${oneLine(t.expected, 24)}`, tone: "muted" });
    lines.push(
      t.broke
        ? { text: `    your code says: ${oneLine(t.got || "(nothing)", 24)}   ✗ BROKE`, tone: "bad" }
        : { text: `    your code says: ${oneLine(t.got, 24)}   ✓ survived`, tone: "ok" },
    );
  });
  const broke = data.tests.filter((t) => t.broke).length;
  lines.push(
    broke
      ? { text: `▸ ${broke} of ${data.tests.length} attacks landed. Your move: find the fix.`, tone: "bad" }
      : { text: `▸ all ${data.tests.length} attacks blocked. Nice.`, tone: "ok" },
  );
  return lines;
}

const TONE = { muted: "text-muted", bad: "text-bad font-semibold", ok: "text-ok", accent: "text-accent" };

/** Terminal-style replay of the Red Team run, one line at a time. */
export default function AttackLog({
  data,
  onDone,
  onBroke,
}: {
  data: RedTeamResponse;
  onDone: () => void;
  onBroke?: () => void;
}) {
  const lines = useMemo(() => script(data), [data]);
  const [shown, setShown] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const brokeFired = useRef(false);

  useEffect(() => {
    if (shown >= lines.length) {
      onDone();
      return;
    }
    const slow = lines[shown]?.text.includes("BROKE") || lines[shown]?.text.includes("survived");
    const id = setTimeout(() => setShown((n) => n + 1), slow ? 520 : 260);
    return () => clearTimeout(id);
  }, [shown, lines, onDone]);

  useEffect(() => {
    box.current?.scrollTo({ top: box.current.scrollHeight });
    const last = lines[shown - 1];
    if (last?.text.includes("BROKE") && !brokeFired.current) {
      brokeFired.current = true;
      onBroke?.();
    }
  }, [shown, lines, onBroke]);

  return (
    <div className="rounded-lg border border-line bg-[#07080b]">
      <div className="flex items-center justify-between border-b border-line px-3 py-1.5 text-[11px] text-muted">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-bad" /> red-team
        </span>
        <button onClick={() => setShown(lines.length)} className="hover:text-ink">
          skip ⏭
        </button>
      </div>
      <div ref={box} className="max-h-64 overflow-y-auto p-3 font-mono text-[12.5px] leading-relaxed">
        {lines.slice(0, shown).map((l, i) => (
          <div key={i} className={`spar-line-in whitespace-pre-wrap ${l.tone ? TONE[l.tone] : "text-ink/90"}`}>
            {l.text}
          </div>
        ))}
        {shown < lines.length && <span className="spar-caret inline-block h-4 w-2 translate-y-0.5 bg-bad" />}
      </div>
    </div>
  );
}

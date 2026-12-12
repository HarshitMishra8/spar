"use client";
import { useEffect, useState } from "react";

const CODE = [
  "int n; cin >> n;",
  "vector<int> a(n);",
  "for (auto &x : a) cin >> x;",
  "int best = a[0], cur = 0;",
  "for (int x : a) {",
  "    cur = max(x, cur + x);",
  "    best = max(best, cur);",
  "}",
  "cout << best;",
];
const TARGET = 5; // 0-based line the attack lands on

const STEPS: { text: string; tone: string }[] = [
  { text: "▸ reading your solution…", tone: "text-muted" },
  { text: "▸ assumption: running sum fits in 32-bit int (line 6)", tone: "text-accent" },
  { text: "▸ attack: n = 3, a = [10⁹, 10⁹, 10⁹]", tone: "text-ink" },
  { text: "  validated ✓   brute force: 3000000000", tone: "text-muted" },
  { text: "  your code:   -1294967296   ✗ BROKE", tone: "text-bad font-semibold" },
  { text: "▸ no fix given. your move.", tone: "text-ink" },
];

/** Looping demo of a Red Team attack for the landing page. */
export default function HeroSpar() {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const id = setTimeout(() => setStep((s) => (s >= STEPS.length + 3 ? 0 : s + 1)), step === 0 ? 700 : 950);
    return () => clearTimeout(id);
  }, [step]);
  const landed = step >= 5 && step <= STEPS.length + 3;

  return (
    <div className="relative mx-auto mt-12 max-w-4xl">
      <div className="pointer-events-none absolute -inset-8 -z-10 rounded-[40px] bg-accent/20 blur-3xl" style={{ animation: "spar-glow 4s ease-in-out infinite" }} />
      <div className={`grid overflow-hidden rounded-2xl border border-line bg-panel text-left md:grid-cols-2 ${landed && step === 5 ? "spar-hit" : ""}`}>
        <div className="border-b border-line md:border-b-0 md:border-r">
          <div className="flex items-center gap-1.5 border-b border-line px-4 py-2 text-[11px] text-muted">
            <span className="h-2.5 w-2.5 rounded-full bg-bad/70" />
            <span className="h-2.5 w-2.5 rounded-full bg-warn/70" />
            <span className="h-2.5 w-2.5 rounded-full bg-ok/70" />
            <span className="ml-2">your_solution.cpp</span>
          </div>
          <pre className="p-4 font-mono text-[12.5px] leading-6">
            {CODE.map((l, i) => (
              <div
                key={i}
                className={`flex gap-4 rounded px-1 transition-colors duration-300 ${
                  i === TARGET && step >= 2 ? (landed ? "bg-bad/20" : "bg-accent/15") : ""
                }`}
              >
                <span className="w-4 select-none text-right text-muted/60">{i + 1}</span>
                <span className="text-ink/90">{l}</span>
              </div>
            ))}
          </pre>
        </div>
        <div className="bg-[#07080b]">
          <div className="flex items-center justify-between border-b border-line px-4 py-2 text-[11px] text-muted">
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-bad" /> SPAR red-team
            </span>
            <span>live</span>
          </div>
          <div className="min-h-[220px] p-4 font-mono text-[12.5px] leading-6">
            {STEPS.slice(0, Math.min(step, STEPS.length)).map((s, i) => (
              <div key={i} className={`spar-line-in whitespace-pre ${s.tone}`}>
                {s.text}
              </div>
            ))}
            {step < STEPS.length && <span className="spar-caret inline-block h-4 w-2 translate-y-0.5 bg-bad" />}
          </div>
        </div>
      </div>
    </div>
  );
}

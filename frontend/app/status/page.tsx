"use client";
import { useCallback, useEffect, useState } from "react";
import { Badge, Button, Card, Spinner } from "@/components/ui";
import { API_URL, FALLBACK, USE_MOCKS } from "@/lib/api";
import {
  DEMO_DIVERGENCE_FILE,
  DEMO_DIVERGENCE_PROBLEM,
  DEMO_HANDLE,
  DEMO_REDTEAM_FILE,
  DEMO_REDTEAM_PROBLEM,
} from "@/lib/demo";

type State = "wait" | "ok" | "warn" | "fail";
interface Check {
  name: string;
  state: State;
  detail: string;
  ms?: number;
}

const HELLO = `#include <bits/stdc++.h>
int main(){ long long a,b; std::cin>>a>>b; std::cout<<a+b; }`;

async function timed<T>(fn: () => Promise<T>): Promise<[T, number]> {
  const t = performance.now();
  const v = await fn();
  return [v, Math.round(performance.now() - t)];
}

async function getJson(path: string, init?: RequestInit, timeout = 60_000) {
  const ctrl = new AbortController();
  const id = setTimeout(() => ctrl.abort(), timeout);
  try {
    const res = await fetch(path.startsWith("/api/") || path.startsWith("/monaco") ? path : `${API_URL}${path}`, {
      ...init,
      signal: ctrl.signal,
      headers: { "Content-Type": "application/json" },
    });
    const body = await res.json().catch(() => null);
    return { ok: res.ok, status: res.status, body };
  } finally {
    clearTimeout(id);
  }
}

const CONTRACT = ["/run", "/redteam", "/mutate", "/divergence", "/twin/{handle}", "/problems", "/problems/{id}", "/company/insights"];

const CHECKS: { name: string; run: () => Promise<Omit<Check, "name" | "ms">> }[] = [
  {
    name: "Backend reachable + endpoints in the contract",
    run: async () => {
      const r = await getJson("/openapi.json", undefined, 8000);
      if (!r.ok) return { state: "fail", detail: `HTTP ${r.status} from ${API_URL}` };
      const paths = Object.keys((r.body as { paths?: object })?.paths ?? {});
      const missing = CONTRACT.filter((p) => !paths.some((q) => q.replace(/\{[^}]+\}/g, "{x}") === p.replace(/\{[^}]+\}/g, "{x}")));
      return missing.length
        ? { state: "warn", detail: `Missing: ${missing.join(", ")}` }
        : { state: "ok", detail: `All ${CONTRACT.length} endpoints present` };
    },
  },
  {
    name: `Solver Twin for "${DEMO_HANDLE}"`,
    run: async () => {
      const r = await getJson(`/twin/${encodeURIComponent(DEMO_HANDLE)}`, undefined, 90_000);
      if (!r.ok) return { state: "fail", detail: (r.body as { detail?: string })?.detail ?? `HTTP ${r.status}` };
      const b = r.body as { stats?: { source?: string }; recommended?: unknown[] };
      const src = b.stats?.source;
      return {
        state: src === "cache" ? "ok" : "warn",
        detail: `${b.recommended?.length ?? 0} recommendations, served from ${src ?? "?"}${src === "live" ? " (cached now for DEMO_MODE)" : ""}`,
      };
    },
  },
  {
    name: "Bug Genome",
    run: async () => {
      const r = await getJson(`/twin/${encodeURIComponent(DEMO_HANDLE)}/genome`, undefined, 90_000);
      if (!r.ok) return { state: "fail", detail: `HTTP ${r.status}` };
      return { state: "ok", detail: `${(r.body as { total_mistakes?: number }).total_mistakes ?? 0} mistakes classified` };
    },
  },
  ...[
    [DEMO_REDTEAM_PROBLEM, DEMO_REDTEAM_FILE],
    [DEMO_DIVERGENCE_PROBLEM, DEMO_DIVERGENCE_FILE],
  ].map(([pid, file]) => ({
    name: `Demo problem "${pid}" + ${file}`,
    run: async (): Promise<Omit<Check, "name" | "ms">> => {
      const [p, code] = await Promise.all([getJson(`/problems/${pid}`), getJson(`/api/demo-code/${pid}`)]);
      const files = ((code.body as { name: string }[]) ?? []).map((f) => f.name);
      if (!p.ok) return { state: "fail", detail: `GET /problems/${pid} → HTTP ${p.status}` };
      if (!files.includes(file)) return { state: "warn", detail: `Problem OK, but ${file} not in demo/problems/${pid}/ (found: ${files.join(", ") || "none"})` };
      return { state: "ok", detail: "Statement and buggy file found" };
    },
  })),
  {
    name: "Compile + run C++ (g++ -std=c++17)",
    run: async () => {
      const r = await getJson("/run", { method: "POST", body: JSON.stringify({ code: HELLO, input: "2 40" }) }, 30_000);
      const b = r.body as { verdict?: string; stdout?: string };
      if (!r.ok) return { state: "fail", detail: `HTTP ${r.status}` };
      return b.verdict === "OK" && b.stdout?.trim() === "42"
        ? { state: "ok", detail: "2 + 40 = 42" }
        : { state: "fail", detail: `verdict ${b.verdict}, stdout "${b.stdout ?? ""}"` };
    },
  },
  {
    name: "Company insights",
    run: async () => {
      const r = await getJson("/company/insights");
      return r.ok ? { state: "ok", detail: "Seed data loaded" } : { state: "fail", detail: `HTTP ${r.status}` };
    },
  },
  {
    name: "Editor works offline (Monaco bundled)",
    run: async () => {
      const r = await fetch("/monaco/vs/loader.js", { method: "HEAD" });
      return r.ok ? { state: "ok", detail: "Served from /monaco" } : { state: "fail", detail: "Run npm install in frontend/" };
    },
  },
];

const TONE: Record<State, "ok" | "warn" | "bad" | "neutral"> = { ok: "ok", warn: "warn", fail: "bad", wait: "neutral" };

export default function StatusPage() {
  const [checks, setChecks] = useState<Check[]>([]);
  const [running, setRunning] = useState(false);

  const runAll = useCallback(async () => {
    setRunning(true);
    setChecks(CHECKS.map((c) => ({ name: c.name, state: "wait", detail: "" })));
    await Promise.all(
      CHECKS.map(async (c, i) => {
        let result: Check;
        try {
          const [r, ms] = await timed(c.run);
          result = { name: c.name, ...r, ms };
        } catch (e) {
          const msg = (e as Error).name === "AbortError" ? "timed out" : `can't reach ${API_URL}`;
          result = { name: c.name, state: "fail", detail: msg };
        }
        setChecks((cur) => cur.map((x, j) => (j === i ? result : x)));
      }),
    );
    setRunning(false);
  }, []);

  useEffect(() => {
    runAll();
  }, [runAll]);

  const fails = checks.filter((c) => c.state === "fail").length;
  const warns = checks.filter((c) => c.state === "warn").length;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="text-sm text-muted">Pre-flight</div>
          <h1 className="mt-1 text-3xl font-bold">Demo readiness</h1>
        </div>
        <Button onClick={runAll} loading={running} variant="ghost">
          Run checks again
        </Button>
      </div>

      <div className="flex flex-wrap gap-2 text-xs">
        <Badge>backend: {API_URL}</Badge>
        <Badge tone={USE_MOCKS ? "warn" : "neutral"}>mocks: {USE_MOCKS ? "ON" : "off"}</Badge>
        <Badge tone={FALLBACK ? "ok" : "warn"}>sample-data fallback: {FALLBACK ? "on" : "OFF"}</Badge>
      </div>

      {!running && checks.length > 0 && (
        <div
          className={`rounded-lg border p-4 text-sm ${
            fails ? "border-bad/40 bg-bad/5 text-bad" : warns ? "border-warn/40 bg-warn/5 text-warn" : "border-ok/40 bg-ok/5 text-ok"
          }`}
        >
          {fails
            ? `${fails} check${fails > 1 ? "s" : ""} failing. ${FALLBACK ? "Sample data will cover these in the demo." : "Fix these, or turn on NEXT_PUBLIC_FALLBACK=1."}`
            : warns
              ? `Ready, with ${warns} warning${warns > 1 ? "s" : ""}.`
              : "All green. Ready to demo."}
        </div>
      )}

      <Card className="divide-y divide-line">
        {checks.map((c) => (
          <div key={c.name} className="flex items-start gap-3 p-4">
            <span className="mt-0.5 w-5">
              {c.state === "wait" ? (
                <Spinner className="text-muted" />
              ) : (
                <span className={c.state === "ok" ? "text-ok" : c.state === "warn" ? "text-warn" : "text-bad"}>
                  {c.state === "ok" ? "✓" : c.state === "warn" ? "!" : "✗"}
                </span>
              )}
            </span>
            <div className="flex-1">
              <div className="text-sm font-medium">{c.name}</div>
              {c.detail && <div className="mt-0.5 text-xs text-muted">{c.detail}</div>}
            </div>
            {c.ms !== undefined && <span className="font-mono text-xs text-muted">{c.ms} ms</span>}
            <Badge tone={TONE[c.state]}>{c.state === "wait" ? "…" : c.state}</Badge>
          </div>
        ))}
      </Card>
      <p className="text-xs text-muted">
        Open this page before presenting. A Twin served from <b>cache</b> means the demo works without internet (DEMO_MODE=1).
      </p>
    </div>
  );
}

"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import AttackLog from "@/components/AttackLog";
import type { LineMark } from "@/components/CodeEditor";
import Markdown from "@/components/Markdown";
import SolveBadge from "@/components/SolveBadge";
import { Badge, Button, Card, ErrorBox, Skeleton, Spinner } from "@/components/ui";
import * as api from "@/lib/api";
import { lastHandle } from "@/lib/demo";
import { looksLikeCode } from "@/lib/guard";
import { skillInfo } from "@/lib/skills";
import type { DemoCode, DivergenceResponse, ProblemDetail, RedTeamResponse, RunResponse } from "@/lib/types";

const CodeEditor = dynamic(() => import("@/components/CodeEditor"), {
  ssr: false,
  loading: () => <div className="p-4 text-sm text-muted">Loading editor…</div>,
});

const TEMPLATE = `#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    return 0;
}
`;

type Tab = "run" | "redteam" | "coach";

const CATEGORY_TONE: Record<string, "bad" | "warn" | "accent" | "neutral"> = {
  overflow: "bad",
  boundary: "warn",
  reset: "accent",
  ordering: "accent",
  complexity: "warn",
};

function firstSampleInput(statement: string): string {
  const m = /```[^\n]*\n\s*Input\s*\n([\s\S]*?)\n\s*Output/i.exec(statement);
  return m ? m[1].trim() + "\n" : "";
}

// ------------------------------------------------------------------ panels

function RunPanel({
  input,
  setInput,
  result,
  loading,
}: {
  input: string;
  setInput: (v: string) => void;
  result: RunResponse | null;
  loading: boolean;
}) {
  const tone = result?.verdict === "OK" ? "ok" : result ? "bad" : "neutral";
  return (
    <div className="grid gap-3 md:grid-cols-2">
      <label className="block">
        <div className="mb-1 text-xs uppercase tracking-wider text-muted">Input</div>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          spellCheck={false}
          className="h-36 w-full resize-none rounded-lg border border-line bg-bg p-3 font-mono text-sm outline-none focus:border-accent"
        />
      </label>
      <div>
        <div className="mb-1 flex items-center gap-2 text-xs uppercase tracking-wider text-muted">
          Output
          {result && <Badge tone={tone}>{result.verdict}</Badge>}
          {result && <span className="normal-case tracking-normal">{result.time_ms} ms</span>}
        </div>
        <pre className="h-36 overflow-auto rounded-lg border border-line bg-bg p-3 font-mono text-sm">
          {loading ? (
            <span className="text-muted">Compiling and running…</span>
          ) : result ? (
            result.verdict === "CE" ? (
              <span className="text-bad">{result.stderr || "Compilation error."}</span>
            ) : (
              result.stdout || <span className="text-muted">(no output)</span>
            )
          ) : (
            <span className="text-muted">Press Run to compile with g++ -std=c++17 -O2.</span>
          )}
        </pre>
      </div>
    </div>
  );
}

function RedTeamPanel({
  data,
  loading,
  onFocus,
  replayDone,
  setReplayDone,
  onBroke,
}: {
  data: RedTeamResponse | null;
  loading: boolean;
  onFocus: (line: number) => void;
  replayDone: boolean;
  setReplayDone: (v: boolean) => void;
  onBroke: () => void;
}) {
  if (loading) {
    return (
      <div className="flex items-center gap-3 text-sm text-muted">
        <Spinner className="text-bad" />
        Reading your code, listing its hidden assumptions, and building inputs to break them…
      </div>
    );
  }
  if (!data) {
    return (
      <p className="text-sm text-muted">
        Press <span className="font-semibold text-bad">Red Team</span> before you submit. It finds the assumptions your
        code relies on and tries to break each one with a validated input. It never tells you the fix.
      </p>
    );
  }
  if (!replayDone) {
    return <AttackLog data={data} onDone={() => setReplayDone(true)} onBroke={onBroke} />;
  }
  const broke = data.tests.filter((t) => t.broke).length;
  return (
    <div className="spar-reveal space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        {broke > 0 ? (
          <Badge tone="bad" className="text-sm">
            {broke} of {data.tests.length} attacks broke your code
          </Badge>
        ) : (
          <Badge tone="ok" className="text-sm">
            Your code survived all {data.tests.length} attacks
          </Badge>
        )}
        <span className="text-xs text-muted">Every input was checked against the constraints and a brute force. Finding the fix is your job.</span>
      </div>

      <div>
        <div className="mb-2 text-xs uppercase tracking-wider text-muted">Assumptions found</div>
        <ul className="space-y-2">
          {data.assumptions.map((a) => {
            const tests = data.tests.filter((t) => t.assumption_id === a.id);
            const broken = tests.some((t) => t.broke);
            return (
              <li key={a.id}>
                <button
                  onClick={() => onFocus(a.line)}
                  className="flex w-full items-start gap-3 rounded-lg border border-line bg-panel-2 p-3 text-left text-sm transition hover:border-muted"
                >
                  <span className="mt-0.5 font-mono text-xs text-muted">{a.id}</span>
                  <span className="flex-1">{a.description}</span>
                  <span className="flex shrink-0 items-center gap-2">
                    <Badge tone={CATEGORY_TONE[a.category] ?? "neutral"}>{a.category}</Badge>
                    <span className="font-mono text-xs text-muted">line {a.line}</span>
                    {broken ? <Badge tone="bad">BROKEN</Badge> : <Badge tone="ok">HELD</Badge>}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </div>

      <div>
        <div className="mb-2 text-xs uppercase tracking-wider text-muted">Attacks</div>
        <div className="space-y-3">
          {data.tests.map((t, i) => (
            <div
              key={i}
              className={`rounded-lg border p-3 ${t.broke ? "border-bad/40 bg-bad/5" : "border-line bg-panel-2"}`}
            >
              <div className="mb-2 flex items-center gap-2 text-xs">
                {t.broke ? <Badge tone="bad">BROKE</Badge> : <Badge tone="ok">SURVIVED</Badge>}
                <span className="font-mono text-muted">targets {t.assumption_id}</span>
                {t.verdict && t.verdict !== "OK" && t.verdict !== "WA" && <Badge tone="warn">{t.verdict}</Badge>}
              </div>
              <div className="grid gap-2 md:grid-cols-3">
                {[
                  ["Input", t.input],
                  ["Expected", t.expected],
                  ["Your output", t.got],
                ].map(([label, v]) => (
                  <div key={label}>
                    <div className="mb-1 text-[11px] uppercase tracking-wider text-muted">{label}</div>
                    <pre
                      className={`max-h-32 overflow-auto rounded-md bg-bg p-2 font-mono text-xs ${
                        label === "Your output" && t.broke ? "text-bad" : ""
                      }`}
                    >
                      {v || " "}
                    </pre>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function CoachPanel({ data, loading }: { data: DivergenceResponse | null; loading: boolean }) {
  if (loading) {
    return (
      <div className="flex items-center gap-3 text-sm text-muted">
        <Spinner className="text-accent" />
        Comparing your reasoning with a correct approach…
      </div>
    );
  }
  if (!data) {
    return (
      <p className="text-sm text-muted">
        Got Wrong Answer? Press <span className="font-semibold text-accent">Divergence</span>. The coach finds the single
        point where your reasoning went off track and asks you one question about it. No code, no solution.
      </p>
    );
  }
  const unsafe = looksLikeCode(data.question) || looksLikeCode(data.wrong_decision);
  if (unsafe) {
    return (
      <p className="text-sm text-muted">
        The coach&apos;s hint was withheld because it contained code. Press Divergence again for a new question.
      </p>
    );
  }
  return (
    <div className="spar-reveal flex gap-4">
      <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-accent/15 text-lg">🟡</div>
      <div className="flex-1 space-y-3">
        <div className="flex items-center gap-2 text-xs text-muted">
          <Badge tone="accent">Line {data.divergence_line}</Badge>
          your reasoning diverged here (highlighted in the editor)
        </div>
        <p className="text-sm text-ink/80">{data.wrong_decision}</p>
        <blockquote className="rounded-lg border-l-4 border-accent bg-accent/10 p-4 text-lg font-medium leading-snug">
          {data.question}
        </blockquote>
        <p className="text-xs text-muted">Answer it for yourself, then change your code. Ask again after your next attempt.</p>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ page

function Workspace() {
  const { id } = useParams<{ id: string }>();
  const search = useSearchParams();
  const loadName = search.get("load");

  const [problem, setProblem] = useState<ProblemDetail | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [code, setCode] = useState(TEMPLATE);
  const [demoFiles, setDemoFiles] = useState<DemoCode[]>([]);
  const [selectedDemo, setSelectedDemo] = useState("");
  const [input, setInput] = useState("");
  const [tab, setTab] = useState<Tab>("run");
  const [busy, setBusy] = useState<Tab | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [runResult, setRunResult] = useState<RunResponse | null>(null);
  const [redteam, setRedteam] = useState<RedTeamResponse | null>(null);
  const [coach, setCoach] = useState<DivergenceResponse | null>(null);
  const [focusLine, setFocusLine] = useState<number | null>(null);
  const [pSolve, setPSolve] = useState<number | null>(null);
  const appliedLoad = useRef(false);
  const panelRef = useRef<HTMLDivElement>(null);
  const [replayDone, setReplayDone] = useState(true);
  const [hit, setHit] = useState(false);
  const onBroke = useCallback(() => {
    setHit(true);
    setTimeout(() => setHit(false), 750);
  }, []);
  const finishReplay = useCallback((v: boolean) => setReplayDone(v), []);

  const loadProblem = useCallback(async () => {
    setLoadError(null);
    try {
      const p = await api.problem(id);
      setProblem(p);
      setInput((cur) => cur || firstSampleInput(p.statement));
    } catch (e) {
      setLoadError(api.errorMessage(e));
    }
  }, [id]);

  useEffect(() => {
    loadProblem();
    api.demoCode(id).then(setDemoFiles);
    const h = lastHandle();
    if (h) api.predict(h, id).then((r) => setPSolve(r.p_solve)).catch(() => setPSolve(null));
  }, [id, loadProblem]);

  const loadDemo = useCallback((name: string) => {
    const f = demoFiles.find((d) => d.name === name);
    setSelectedDemo(name);
    if (!f) return;
    setCode(f.code);
    setRedteam(null);
    setCoach(null);
    setRunResult(null);
    setFocusLine(null);
  }, [demoFiles]);

  // ?load=buggy_overflow.cpp (used by the guided demo)
  useEffect(() => {
    if (appliedLoad.current || demoFiles.length === 0 || !loadName) return;
    appliedLoad.current = true;
    loadDemo(demoFiles.some((d) => d.name === loadName) ? loadName : demoFiles[0].name);
  }, [demoFiles, loadName, loadDemo]);

  const marks: LineMark[] = useMemo(() => {
    const out: LineMark[] = [];
    if (tab === "redteam" && redteam && replayDone) {
      for (const a of redteam.assumptions) {
        const broken = redteam.tests.some((t) => t.assumption_id === a.id && t.broke);
        if (broken) out.push({ line: a.line, kind: "redteam", message: `**${a.id}** ${a.description}` });
      }
    }
    if (tab === "coach" && coach && !looksLikeCode(coach.question)) {
      out.push({ line: coach.divergence_line, kind: "coach", message: "Your reasoning diverged here." });
    }
    return out;
  }, [tab, redteam, coach, replayDone]);

  const act = async (which: Tab) => {
    setTab(which);
    setBusy(which);
    setActionError(null);
    try {
      if (which === "run") setRunResult(await api.run(code, input));
      if (which === "redteam") {
        const r = await api.redTeam(id, code);
        setReplayDone(false);
        setRedteam(r);
        const firstBroken = r.assumptions.find((a) => r.tests.some((t) => t.assumption_id === a.id && t.broke));
        setFocusLine(firstBroken?.line ?? null);
      }
      if (which === "coach") {
        const c = await api.divergence(id, code);
        setCoach(c);
        setFocusLine(c.divergence_line);
      }
    } catch (e) {
      setActionError(api.errorMessage(e));
    } finally {
      setBusy(null);
      if (which !== "run") panelRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  if (loadError) {
    return (
      <div className="mx-auto max-w-2xl space-y-4 pt-10">
        <ErrorBox message={loadError} onRetry={loadProblem} />
        <Link href="/mutate" className="text-sm text-accent hover:underline">
          ← Pick another problem
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        {problem ? (
          <>
            <h1 className="text-2xl font-bold">{problem.title}</h1>
            <Badge className="font-mono">{problem.rating}</Badge>
            {problem.micro_skills.map((s) => (
              <Badge key={s} className="!font-normal" tone="neutral">
                {skillInfo(s).name}
              </Badge>
            ))}
            {pSolve !== null && (
              <span className="flex items-center gap-2 text-xs text-muted">
                your solve chance <SolveBadge p={pSolve} compact />
              </span>
            )}
          </>
        ) : (
          <Skeleton className="h-8 w-72" />
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <Card className="max-h-[calc(100vh-170px)] overflow-y-auto p-5">
          {problem ? (
            <Markdown>{problem.statement}</Markdown>
          ) : (
            <div className="space-y-3">
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-5/6" />
              <Skeleton className="h-4 w-4/6" />
              <Skeleton className="h-24 w-full" />
            </div>
          )}
        </Card>

        <div className="flex min-w-0 flex-col gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedDemo}
              onChange={(e) => (e.target.value === "__template" ? (setCode(TEMPLATE), setSelectedDemo("")) : loadDemo(e.target.value))}
              className="h-9 rounded-lg border border-line bg-panel-2 px-3 text-sm outline-none focus:border-accent"
              aria-label="Load buggy demo code"
            >
              <option value="">Load buggy demo code…</option>
              {demoFiles.map((d) => (
                <option key={d.name} value={d.name}>
                  {d.name}
                </option>
              ))}
              {demoFiles.length === 0 && <option disabled>No demo files for this problem</option>}
              <option value="__template">Empty template</option>
            </select>
            <div className="ml-auto flex flex-wrap gap-2">
              <Button variant="ghost" onClick={() => act("run")} loading={busy === "run"} disabled={!!busy}>
                ▶ Run
              </Button>
              <Button variant="danger" onClick={() => act("redteam")} loading={busy === "redteam"} disabled={!!busy}>
                🔴 Red Team
              </Button>
              <Button variant="coach" onClick={() => act("coach")} loading={busy === "coach"} disabled={!!busy}>
                🟡 Divergence
              </Button>
            </div>
          </div>

          <div className={`h-[42vh] min-h-[300px] overflow-hidden rounded-xl border border-line ${hit ? "spar-hit" : ""}`}>
            <CodeEditor value={code} onChange={setCode} marks={marks} focusLine={focusLine} />
          </div>

          <div ref={panelRef} className="scroll-mt-20" />
          <Card className="p-4">
            <div className="mb-4 flex gap-1 border-b border-line">
              {(
                [
                  ["run", "Output"],
                  ["redteam", "Red Team"],
                  ["coach", "Coach"],
                ] as [Tab, string][]
              ).map(([t, label]) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`-mb-px border-b-2 px-3 py-2 text-sm transition ${
                    tab === t ? "border-accent text-ink" : "border-transparent text-muted hover:text-ink"
                  }`}
                >
                  {label}
                  {t === "redteam" && redteam && (
                    <span className="ml-2 rounded bg-bad/15 px-1.5 text-xs text-bad">
                      {redteam.tests.filter((x) => x.broke).length}
                    </span>
                  )}
                </button>
              ))}
            </div>
            {actionError && (
              <div className="mb-4">
                <ErrorBox message={actionError} onRetry={() => act(tab)} />
              </div>
            )}
            {tab === "run" && <RunPanel input={input} setInput={setInput} result={runResult} loading={busy === "run"} />}
            {tab === "redteam" && (
              <RedTeamPanel
                data={redteam}
                loading={busy === "redteam"}
                onFocus={setFocusLine}
                replayDone={replayDone}
                setReplayDone={finishReplay}
                onBroke={onBroke}
              />
            )}
            {tab === "coach" && <CoachPanel data={coach} loading={busy === "coach"} />}
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function ProblemPage() {
  return (
    <Suspense fallback={<Skeleton className="h-96" />}>
      <Workspace />
    </Suspense>
  );
}

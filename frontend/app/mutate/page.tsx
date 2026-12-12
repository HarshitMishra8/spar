"use client";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import Markdown from "@/components/Markdown";
import { Badge, Button, Card, ErrorBox, LinkButton, SectionTitle, Skeleton, Spinner } from "@/components/ui";
import * as api from "@/lib/api";
import { lastWeakest } from "@/lib/demo";
import { FALLBACK_SKILLS, skillInfo } from "@/lib/skills";
import type { MutateResponse, ProblemSummary } from "@/lib/types";

type StageState = "todo" | "active" | "done" | "failed";

function Stage({ state, label, detail }: { state: StageState; label: string; detail?: string }) {
  return (
    <li className="flex items-center gap-3 text-sm">
      <span className="grid h-6 w-6 place-items-center">
        {state === "active" && <Spinner className="text-accent" />}
        {state === "done" && <span className="text-ok">✓</span>}
        {state === "failed" && <span className="text-bad">✗</span>}
        {state === "todo" && <span className="h-2 w-2 rounded-full bg-line" />}
      </span>
      <span className={state === "todo" ? "text-muted" : "text-ink"}>{label}</span>
      {detail && <span className={`font-mono text-xs ${state === "failed" ? "text-bad" : "text-ok"}`}>{detail}</span>}
    </li>
  );
}

function Mutator() {
  const search = useSearchParams();
  const [problems, setProblems] = useState<ProblemSummary[] | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [base, setBase] = useState(search.get("problem") ?? "");
  const [skill, setSkill] = useState(search.get("skill") ?? "");
  const [weak, setWeak] = useState<string[]>([]);
  const [phase, setPhase] = useState(-1); // -1 idle, 0 generating, 1 compiling, 2 verifying, 3 finished
  const [result, setResult] = useState<MutateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);

  const loadProblems = async () => {
    setListError(null);
    try {
      const ps = await api.problems();
      setProblems(ps);
      setBase((b) => b || ps[0]?.id || "");
    } catch (e) {
      setListError(api.errorMessage(e));
    }
  };

  useEffect(() => {
    loadProblems();
    setWeak(lastWeakest());
    return () => timers.current.forEach(clearTimeout);
  }, []);

  const baseProblem = problems?.find((p) => p.id === base);
  const skillOptions = useMemo(() => {
    const ids = new Set<string>([...weak, ...(skill ? [skill] : []), ...(baseProblem?.micro_skills ?? []), ...Object.keys(FALLBACK_SKILLS)]);
    return [...ids];
  }, [weak, skill, baseProblem]);

  useEffect(() => {
    if (!skill && skillOptions.length) setSkill(weak[0] ?? skillOptions[0]);
  }, [skill, skillOptions, weak]);

  const generate = async () => {
    if (!base || !skill) return;
    timers.current.forEach(clearTimeout);
    setResult(null);
    setError(null);
    setPhase(0);
    // Stage labels advance while the single /mutate request runs.
    timers.current = [setTimeout(() => setPhase(1), 2500), setTimeout(() => setPhase(2), 5000)];
    try {
      const r = await api.mutate(base, skill);
      timers.current.forEach(clearTimeout);
      setResult(r);
      setPhase(3);
    } catch (e) {
      timers.current.forEach(clearTimeout);
      setError(api.errorMessage(e));
      setPhase(-1);
    }
  };

  const running = phase >= 0 && phase < 3;
  const verified = result?.status === "verified";
  const st = (i: number): StageState => {
    if (phase === 3) return i < 2 ? "done" : verified ? "done" : "failed";
    if (phase < 0) return "todo";
    return i < phase ? "done" : i === phase ? "active" : "todo";
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="text-sm text-muted">🔵 Mutator</div>
        <h1 className="mt-1 text-3xl font-bold">Generate a problem that attacks a weak skill</h1>
        <p className="mt-2 max-w-2xl text-sm text-muted">
          A new variant is generated together with a reference solution, a brute force, a test generator and a validator.
          It is accepted only if the reference and the brute force agree on every random test.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]">
        <Card className="h-fit space-y-5 p-5">
          {listError ? (
            <ErrorBox message={listError} onRetry={loadProblems} />
          ) : (
            <label className="block">
              <div className="mb-1.5 text-xs uppercase tracking-wider text-muted">Base problem</div>
              {problems ? (
                <select
                  value={base}
                  onChange={(e) => setBase(e.target.value)}
                  className="h-10 w-full rounded-lg border border-line bg-panel-2 px-3 text-sm outline-none focus:border-accent"
                >
                  {problems.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title} ({p.rating})
                    </option>
                  ))}
                </select>
              ) : (
                <Skeleton className="h-10" />
              )}
            </label>
          )}

          <label className="block">
            <div className="mb-1.5 text-xs uppercase tracking-wider text-muted">Weak skill to attack</div>
            <select
              value={skill}
              onChange={(e) => setSkill(e.target.value)}
              className="h-10 w-full rounded-lg border border-line bg-panel-2 px-3 text-sm outline-none focus:border-accent"
            >
              {skillOptions.map((id) => (
                <option key={id} value={id}>
                  {weak.includes(id) ? "⚠ " : ""}
                  {skillInfo(id).name}
                </option>
              ))}
            </select>
            {weak.length > 0 && <p className="mt-1.5 text-xs text-muted">⚠ = one of your weakest skills (from your Solver Twin)</p>}
          </label>

          <Button onClick={generate} loading={running} disabled={!base || !skill} className="w-full">
            Generate
          </Button>

          {(phase >= 0 || result) && (
            <ol className="space-y-2 border-t border-line pt-4">
              <Stage state={st(0)} label="Generating variant" />
              <Stage state={st(1)} label="Compiling ref, brute, generator, validator" />
              <Stage
                state={st(2)}
                label="Verifying ref vs brute"
                detail={result ? `${result.verified.passed}/${result.verified.tests_run} ${verified ? "✓" : "✗"}` : undefined}
              />
              {phase === 3 && (
                <li className="pt-2">
                  {verified ? (
                    <Badge tone="ok" className="text-sm">Verified</Badge>
                  ) : (
                    <Badge tone="bad" className="text-sm">Rejected</Badge>
                  )}
                </li>
              )}
            </ol>
          )}
          {error && <ErrorBox message={error} onRetry={generate} />}
        </Card>

        <Card className="min-h-[320px] p-5">
          {!result && !running && (
            <div className="grid h-full min-h-[280px] place-items-center text-center text-sm text-muted">
              <div>
                <div className="text-3xl">🔵</div>
                <p className="mt-3 max-w-sm">Pick a base problem and a weak skill, then press Generate.</p>
              </div>
            </div>
          )}
          {running && (
            <div className="space-y-3">
              <Skeleton className="h-7 w-2/3" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-11/12" />
              <Skeleton className="h-4 w-4/5" />
              <Skeleton className="h-28 w-full" />
            </div>
          )}
          {result && verified && (
            <div>
              <SectionTitle right={<LinkButton href={`/problem/${encodeURIComponent(result.variant_id)}`}>Solve this →</LinkButton>}>
                New problem
              </SectionTitle>
              <h2 className="text-2xl font-bold">{result.title}</h2>
              <div className="mt-2 flex flex-wrap gap-2">
                <Badge tone="accent">targets: {skillInfo(result.skill_targeted).name}</Badge>
                <Badge tone="ok">
                  ref = brute on {result.verified.passed}/{result.verified.tests_run} tests
                </Badge>
              </div>
              <div className="mt-4">
                <Markdown>{result.statement}</Markdown>
              </div>
            </div>
          )}
          {result && !verified && (
            <div className="space-y-3">
              <h2 className="text-xl font-semibold text-bad">Variant rejected</h2>
              <p className="text-sm text-muted">
                The reference and the brute force disagreed on {result.verified.tests_run - result.verified.passed} of{" "}
                {result.verified.tests_run} tests, so this problem may be wrong and was thrown away. Nothing unverified is
                ever shown to you.
                {result.reason ? ` (${result.reason})` : ""}
              </p>
              <Button variant="ghost" onClick={generate}>
                Generate another
              </Button>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

export default function MutatePage() {
  return (
    <Suspense fallback={<Skeleton className="h-96" />}>
      <Mutator />
    </Suspense>
  );
}

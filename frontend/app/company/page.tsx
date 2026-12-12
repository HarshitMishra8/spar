"use client";
import { useEffect, useState } from "react";
import { Badge, Card, ErrorBox, SectionTitle, Skeleton } from "@/components/ui";
import * as api from "@/lib/api";
import { skillInfo } from "@/lib/skills";
import type { CompanyHeatCell, CompanyInsights } from "@/lib/types";

/** Accepts the documented shape and fills gaps, so a slightly different seed file still renders. */
function normalize(raw: unknown): CompanyInsights {
  const r = (raw ?? {}) as Partial<CompanyInsights> & Record<string, unknown>;
  const heat = (Array.isArray(r.heatmap) ? r.heatmap : []).map((c: Partial<CompanyHeatCell>) => {
    const info = skillInfo(String(c.skill_id ?? "other"));
    return {
      skill_id: String(c.skill_id ?? ""),
      skill_name: c.skill_name ?? info.name,
      parent: c.parent ?? info.parent,
      attempts: Number(c.attempts ?? 0),
      failure_rate: Number(c.failure_rate ?? 0),
    };
  });
  return {
    cohort: {
      name: r.cohort?.name ?? "Sample cohort",
      students: r.cohort?.students ?? 0,
      submissions: r.cohort?.submissions ?? 0,
      sample: r.cohort?.sample ?? true,
    },
    heatmap: heat,
    top_failures: Array.isArray(r.top_failures) ? r.top_failures : [],
    question_twists: Array.isArray(r.question_twists) ? r.question_twists : [],
  };
}

// Sequential single-hue scale (violet), light → strong with failure rate.
function heatStyle(rate: number) {
  const a = 0.12 + Math.min(1, Math.max(0, rate)) * 0.78;
  return { background: `rgba(139, 123, 255, ${a.toFixed(2)})` };
}

export default function CompanyPage() {
  const [data, setData] = useState<CompanyInsights | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setError(null);
    try {
      setData(normalize(await api.companyInsights()));
    } catch (e) {
      setError(api.errorMessage(e));
    }
  };
  useEffect(() => {
    load();
  }, []);

  if (error) return <div className="mx-auto max-w-2xl pt-10"><ErrorBox message={error} onRetry={load} /></div>;
  if (!data) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-96" />
        <Skeleton className="h-64" />
        <div className="grid gap-4 lg:grid-cols-2">
          <Skeleton className="h-64" />
          <Skeleton className="h-64" />
        </div>
      </div>
    );
  }

  const groups = new Map<string, CompanyHeatCell[]>();
  for (const c of data.heatmap) groups.set(c.parent, [...(groups.get(c.parent) ?? []), c]);
  const maxShare = Math.max(0.01, ...data.top_failures.map((f) => f.share));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="text-sm text-muted">Company and college insights</div>
          <h1 className="mt-1 text-3xl font-bold">Where this cohort actually breaks</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {data.cohort.sample && <Badge tone="warn" className="text-sm">SAMPLE COHORT: seeded demo data</Badge>}
          <Badge>{data.cohort.name}</Badge>
          <Badge>{data.cohort.students} students</Badge>
          <Badge>{data.cohort.submissions.toLocaleString()} submissions</Badge>
        </div>
      </div>

      <Card className="p-5">
        <SectionTitle
          right={
            <span className="flex items-center gap-2 text-xs text-muted">
              low
              <span className="flex">
                {[0.05, 0.25, 0.45, 0.65, 0.85].map((v) => (
                  <span key={v} className="h-3 w-5" style={heatStyle(v)} />
                ))}
              </span>
              high failure rate
            </span>
          }
        >
          Mistake heatmap by micro-skill
        </SectionTitle>
        <div className="grid gap-x-4 gap-y-5 md:grid-cols-2 lg:grid-cols-3">
          {[...groups.entries()].map(([parent, cells]) => (
            <div key={parent}>
              <div className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-muted">{parent}</div>
              <div className="grid gap-1.5">
                {cells
                  .sort((a, b) => b.failure_rate - a.failure_rate)
                  .map((c) => (
                    <div
                      key={c.skill_id}
                      style={heatStyle(c.failure_rate)}
                      title={`${c.skill_name}\n${Math.round(c.failure_rate * 100)}% of ${c.attempts} attempts failed`}
                      className="flex items-center justify-between gap-3 rounded-md px-3 py-2 text-sm"
                    >
                      <span className="truncate">{c.skill_name}</span>
                      <span className="shrink-0 font-mono text-xs font-semibold">{Math.round(c.failure_rate * 100)}%</span>
                    </div>
                  ))}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <SectionTitle>Top 5 failure patterns</SectionTitle>
          <ol className="space-y-4">
            {data.top_failures.slice(0, 5).map((f, i) => (
              <li key={f.pattern}>
                <div className="mb-1 flex items-baseline justify-between gap-3 text-sm">
                  <span>
                    <span className="mr-2 text-muted">{i + 1}.</span>
                    {f.pattern}
                  </span>
                  <span className="shrink-0 font-mono text-xs text-muted">{Math.round(f.share * 100)}%</span>
                </div>
                <div className="h-2 w-full rounded-full bg-bg">
                  <div className="h-full rounded-full bg-accent" style={{ width: `${(f.share / maxShare) * 100}%` }} />
                </div>
                {f.example && <div className="mt-1 text-xs text-muted">seen in: {f.example}</div>}
              </li>
            ))}
          </ol>
        </Card>

        <Card className="p-5">
          <SectionTitle>Suggested question twists</SectionTitle>
          <p className="-mt-1 mb-4 text-xs text-muted">Turn these weak spots into assessment questions that test real understanding.</p>
          <ul className="space-y-3">
            {data.question_twists.map((t) => (
              <li key={t.skill_id + t.twist} className="rounded-lg border border-line bg-panel-2 p-3 text-sm">
                <Badge tone="accent" className="mb-2 !font-normal">{skillInfo(t.skill_id).name}</Badge>
                <p>{t.twist}</p>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <p className="text-xs text-muted">
        All insights are aggregated and anonymized. Individual data is shared only with the student&apos;s consent.
      </p>
    </div>
  );
}

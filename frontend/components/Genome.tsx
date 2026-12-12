"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, ErrorBox, SectionTitle, Skeleton } from "./ui";
import * as api from "@/lib/api";
import { skillInfo } from "@/lib/skills";
import type { GeneId, GenomeResponse, SkillInfo } from "@/lib/types";

// Categorical palette, fixed order, validated for colour-vision deficiency on the dark panel.
export const GENE_COLOR: Record<GeneId, string> = {
  misread: "#338ced",
  wrong_idea: "#e76624",
  edge_case: "#00a888",
  too_slow: "#d28e05",
  crash: "#e24d8b",
};
const GENE_ICON: Record<GeneId, string> = {
  misread: "👁",
  wrong_idea: "🧭",
  edge_case: "🧪",
  too_slow: "🐢",
  crash: "💥",
};

const monthLabel = (m: string) => {
  const [y, mo] = m.split("-").map(Number);
  return new Date(Date.UTC(y, mo - 1, 1)).toLocaleString("en", { month: "short", timeZone: "UTC" });
};

function Trend({ t }: { t: number | null }) {
  if (t === null) return <span className="text-xs text-muted">not enough data for a trend</span>;
  const pts = Math.round(t * 100);
  if (Math.abs(pts) < 2) return <span className="text-xs text-muted">→ steady over the last 90 days</span>;
  return pts > 0 ? (
    <span className="text-xs text-warn">▲ rising: +{pts} pts in the last 90 days</span>
  ) : (
    <span className="text-xs text-ok">▼ fading: {pts} pts in the last 90 days</span>
  );
}

export default function GenomeSection({
  handle,
  info,
}: {
  handle: string;
  info?: Record<string, SkillInfo>;
}) {
  const [data, setData] = useState<GenomeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setError(null);
    try {
      setData(await api.genome(handle));
    } catch (e) {
      setError(api.errorMessage(e));
    }
  };
  useEffect(() => {
    load();
  }, [handle]); // eslint-disable-line react-hooks/exhaustive-deps

  const title = (
    <SectionTitle right={<span className="text-xs text-muted">learned from your Codeforces verdicts</span>}>
      🧬 Bug Genome
    </SectionTitle>
  );

  if (error)
    return (
      <Card className="p-5">
        {title}
        <ErrorBox message={error} onRetry={load} />
      </Card>
    );
  if (!data)
    return (
      <Card className="space-y-3 p-5">
        {title}
        <Skeleton className="h-16" />
        <Skeleton className="h-56" />
      </Card>
    );
  if (data.total_mistakes === 0)
    return (
      <Card className="p-5">
        {title}
        <p className="text-sm text-muted">No failed submissions yet, so there is no mistake pattern to learn from.</p>
      </Card>
    );

  const dom = data.genes.find((g) => g.id === data.dominant)!;
  const genes = [...data.genes].sort((a, b) => b.count - a.count);
  const p = data.persistence;

  return (
    <Card className="p-5">
      {title}

      <div className="mb-6 rounded-lg border border-line bg-panel-2 p-4">
        <div className="text-xs uppercase tracking-wider text-muted">Your dominant mistake gene</div>
        <div className="mt-1 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <span className="text-2xl font-bold">
            {GENE_ICON[dom.id]} {dom.label}
          </span>
          <span className="text-sm text-muted">
            {Math.round(dom.share * 100)}% of your {data.total_mistakes} failed submissions
          </span>
        </div>
        <p className="mt-2 text-sm text-ink/85">{dom.description}</p>
        <div className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-xs text-muted">
          {p.avg_attempts_to_ac !== null && <span>Average attempts until AC: <b className="text-ink">{p.avg_attempts_to_ac}</b></span>}
          {p.gave_up_rate !== null && <span>Problems abandoned without AC: <b className="text-ink">{Math.round(p.gave_up_rate * 100)}%</b></span>}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <div>
          <div className="mb-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
            <span className="mr-1 uppercase tracking-wider">Mistakes per month</span>
            {data.genes.map((g) => (
              <span key={g.id} className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-sm" style={{ background: GENE_COLOR[g.id] }} />
                {g.label}
              </span>
            ))}
          </div>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.timeline} margin={{ left: -18, right: 4, top: 8, bottom: 0 }} barCategoryGap="22%">
                <CartesianGrid vertical={false} stroke="#232a38" />
                <XAxis dataKey="month" tickFormatter={monthLabel} tick={{ fill: "#8b93a7", fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fill: "#8b93a7", fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip
                  cursor={{ fill: "rgba(139,123,255,0.08)" }}
                  contentStyle={{ background: "#181c26", border: "1px solid #232a38", borderRadius: 8, color: "#e7e9ef", fontSize: 12 }}
                  labelFormatter={(m) => {
                    const [y] = String(m).split("-");
                    return `${monthLabel(String(m))} ${y}`;
                  }}
                />
                {data.genes.map((g, i) => (
                  <Bar
                    key={g.id}
                    dataKey={g.id}
                    name={g.label}
                    stackId="genome"
                    fill={GENE_COLOR[g.id]}
                    stroke="#12151d"
                    strokeWidth={2}
                    radius={i === data.genes.length - 1 ? [4, 4, 0, 0] : 0}
                  />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <ul className="space-y-2.5">
          {genes.map((g) => (
            <li key={g.id} className="rounded-lg border border-line bg-panel-2 p-3">
              <div className="flex items-center justify-between gap-3 text-sm">
                <span className="flex items-center gap-2 font-medium">
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ background: GENE_COLOR[g.id] }} />
                  {GENE_ICON[g.id]} {g.label}
                </span>
                <span className="font-mono text-xs text-muted">{Math.round(g.share * 100)}%</span>
              </div>
              <div className="mt-2 h-1.5 w-full rounded-full bg-bg">
                <div className="h-full rounded-full" style={{ width: `${g.share * 100}%`, background: GENE_COLOR[g.id] }} />
              </div>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                <Trend t={g.trend} />
                {g.top_skills[0] && (
                  <Link
                    href={`/mutate?skill=${encodeURIComponent(g.top_skills[0])}`}
                    className="text-xs font-medium text-accent hover:underline"
                    title={skillInfo(g.top_skills[0], info).name}
                  >
                    Train: {skillInfo(g.top_skills[0], info).name.split(":")[0]} →
                  </Link>
                )}
              </div>
              {g.id === dom.id && <p className="mt-2 text-xs text-ink/75">💡 {g.hint}</p>}
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}

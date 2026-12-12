"use client";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SkillInfo } from "@/lib/types";

const MIN = 800;
const MAX = 2400;

interface Row {
  id: string;
  name: string;
  parent: string;
  rating: number;
  attempts: number;
  weak: boolean;
}

/** Topic overview: mean micro-skill rating per parent tag (Recharts). */
export function TopicChart({ rows }: { rows: Row[] }) {
  const byParent = new Map<string, number[]>();
  for (const r of rows) byParent.set(r.parent, [...(byParent.get(r.parent) ?? []), r.rating]);
  const data = [...byParent.entries()]
    .map(([parent, rs]) => ({ parent, rating: Math.round(rs.reduce((a, b) => a + b, 0) / rs.length), n: rs.length }))
    .sort((a, b) => a.rating - b.rating);
  const weakParents = new Set(rows.filter((r) => r.weak).map((r) => r.parent));

  return (
    <div style={{ height: Math.max(300, data.length * 34 + 40) }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 8, right: 24, top: 4, bottom: 4 }} barCategoryGap={8}>
          <CartesianGrid horizontal={false} stroke="#232a38" />
          <XAxis
            type="number"
            domain={[MIN, "dataMax + 100"]}
            tick={{ fill: "#8b93a7", fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            type="category"
            dataKey="parent"
            width={110}
            tick={{ fill: "#e7e9ef", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            cursor={{ fill: "rgba(139,123,255,0.08)" }}
            contentStyle={{ background: "#181c26", border: "1px solid #232a38", borderRadius: 8, color: "#e7e9ef" }}
            labelStyle={{ color: "#e7e9ef", fontWeight: 600 }}
            formatter={(v, _n, p) => [`${v} (avg of ${(p?.payload as { n: number } | undefined)?.n ?? 0} skills)`, "Rating"]}
          />
          <Bar dataKey="rating" radius={[0, 4, 4, 0]} maxBarSize={18}>
            {data.map((d) => (
              <Cell key={d.parent} fill={weakParents.has(d.parent) ? "#f87171" : "#8b7bff"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Topic radar: the shape of a solver at a glance. Weak topics are marked with ⚠. */
export function TopicRadar({ rows }: { rows: Row[] }) {
  const byParent = new Map<string, number[]>();
  for (const r of rows) byParent.set(r.parent, [...(byParent.get(r.parent) ?? []), r.rating]);
  const weakParents = new Set(rows.filter((r) => r.weak).map((r) => r.parent));
  const data = [...byParent.entries()].map(([parent, rs]) => ({
    parent: weakParents.has(parent) ? `⚠ ${parent}` : parent,
    rating: Math.round(rs.reduce((a, b) => a + b, 0) / rs.length),
  }));
  const max = Math.max(...data.map((d) => d.rating), 1300);
  return (
    <div className="h-[420px]">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} outerRadius="76%">
          <PolarGrid stroke="#2b3242" />
          <PolarAngleAxis dataKey="parent" tick={{ fill: "#e7e9ef", fontSize: 12 }} />
          <PolarRadiusAxis domain={[800, Math.ceil(max / 100) * 100 + 100]} tick={false} axisLine={false} tickCount={5} />
          <Tooltip
            contentStyle={{ background: "#181c26", border: "1px solid #232a38", borderRadius: 8, color: "#e7e9ef" }}
            formatter={(v) => [v, "Avg rating"]}
          />
          <Radar dataKey="rating" stroke="#8b7bff" strokeWidth={2} fill="#8b7bff" fillOpacity={0.28} dot={{ r: 4, fill: "#8b7bff", stroke: "#12151d", strokeWidth: 2 }} isAnimationActive />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Micro-skill mastery map grouped by parent tag. Weakest skills are flagged. */
export function SkillGroups({
  skills,
  info,
  attempts,
  weakest,
}: {
  skills: Record<string, number>;
  info: (id: string) => SkillInfo;
  attempts?: Record<string, number>;
  weakest: string[];
}) {
  const rows: Row[] = Object.entries(skills).map(([id, rating]) => ({
    id,
    rating: Math.round(rating),
    attempts: attempts?.[id] ?? 0,
    weak: weakest.includes(id),
    ...info(id),
  }));
  const groups = new Map<string, Row[]>();
  for (const r of rows) groups.set(r.parent, [...(groups.get(r.parent) ?? []), r]);
  const ordered = [...groups.entries()].sort(
    (a, b) => Math.min(...a[1].map((r) => r.rating)) - Math.min(...b[1].map((r) => r.rating)),
  );

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {ordered.map(([parent, list]) => (
        <div key={parent} className="rounded-lg border border-line bg-panel-2 p-4">
          <div className="mb-3 text-xs font-semibold uppercase tracking-wider text-muted">{parent}</div>
          <ul className="space-y-3">
            {list
              .sort((a, b) => a.rating - b.rating)
              .map((r) => {
                const w = Math.max(4, Math.min(100, ((r.rating - MIN) / (MAX - MIN)) * 100));
                return (
                  <li key={r.id} className="group" title={`${r.name}\nRating ${r.rating}${r.attempts ? ` · ${r.attempts} problems` : ""}`}>
                    <div className="mb-1 flex items-baseline justify-between gap-3 text-sm">
                      <span className="flex items-center gap-2">
                        {r.weak && (
                          <span className="rounded bg-bad/15 px-1.5 text-[10px] font-bold uppercase text-bad">weak</span>
                        )}
                        <span className={r.weak ? "text-ink" : "text-ink/85"}>{r.name}</span>
                      </span>
                      <span className="shrink-0 font-mono text-xs text-muted">{r.rating}</span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-bg">
                      <div
                        className={`h-full rounded-full ${r.weak ? "bg-bad" : "bg-accent"}`}
                        style={{ width: `${w}%` }}
                      />
                    </div>
                    {r.weak && (
                      <Link
                        href={`/mutate?skill=${encodeURIComponent(r.id)}`}
                        className="mt-2 inline-block text-xs font-medium text-accent hover:underline"
                      >
                        Generate a problem that attacks this skill →
                      </Link>
                    )}
                  </li>
                );
              })}
          </ul>
        </div>
      ))}
    </div>
  );
}

export type { Row as SkillRow };

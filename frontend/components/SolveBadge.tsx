"use client";
import { Badge } from "./ui";
import { pct, zoneOf } from "@/lib/skills";

/** p_solve as a percentage; 55-70% is the green "learning zone". */
export default function SolveBadge({ p, compact = false }: { p: number; compact?: boolean }) {
  const zone = zoneOf(p);
  return (
    <Badge tone={zone === "learning" ? "ok" : zone === "comfort" ? "neutral" : "warn"} className="font-mono">
      {pct(p)}
      {!compact && zone === "learning" && <span className="ml-1 font-sans font-medium">learning zone</span>}
      {!compact && zone === "stretch" && <span className="ml-1 font-sans font-medium">stretch</span>}
    </Badge>
  );
}

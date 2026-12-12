import type { SkillInfo } from "./types";

// Fallback labels for micro-skills. The Twin endpoint sends `skill_info`
// with names from /data/taxonomy.json; this list is only used when it does not.
export const FALLBACK_SKILLS: Record<string, SkillInfo> = {
  sk_dp_state_prev: {
    name: "DP: choosing state when the transition depends on the previous element",
    parent: "dp",
  },
  sk_dp_knapsack: { name: "DP: knapsack-style capacity states", parent: "dp" },
  sk_greedy_exchange: { name: "Greedy: justifying a choice with an exchange argument", parent: "greedy" },
  sk_greedy_sort_key: { name: "Greedy: picking the right sort key", parent: "greedy" },
  sk_two_pointers_monotonic: { name: "Two pointers: monotonic window", parent: "two pointers" },
  sk_bs_on_answer: { name: "Binary search on the answer", parent: "binary search" },
  sk_math_overflow: { name: "Math: overflow-safe arithmetic (64-bit)", parent: "math" },
  sk_math_modular: { name: "Math: modular arithmetic", parent: "math" },
  sk_impl_edge_cases: { name: "Implementation: edge cases (n = 1, empty, equal values)", parent: "implementation" },
  sk_impl_multitest_reset: { name: "Implementation: resetting state between testcases", parent: "implementation" },
  sk_graph_bfs_grid: { name: "Graphs: BFS shortest path", parent: "graphs" },
  sk_graph_dsu: { name: "Graphs: DSU for connectivity", parent: "graphs" },
  sk_prefix_sums: { name: "Prefix sums and difference arrays", parent: "prefix sums" },
  sk_constructive_pattern: { name: "Constructive: find the pattern from small cases", parent: "constructive" },
};

/** Best-effort label for any skill id, even one we have never seen. */
export function skillInfo(id: string, served?: Record<string, SkillInfo>): SkillInfo {
  const hit = served?.[id] ?? FALLBACK_SKILLS[id];
  if (hit) return hit;
  const words = id.replace(/^sk_/, "").split("_");
  return {
    name: words.map((w, i) => (i === 0 ? w.charAt(0).toUpperCase() + w.slice(1) : w)).join(" "),
    parent: words[0] ?? "other",
  };
}

export function pct(p: number): string {
  return `${Math.round(p * 100)}%`;
}

export type Zone = "learning" | "comfort" | "stretch";

/** 55-70% is the learning zone; above is comfort, below is stretch. */
export function zoneOf(p: number): Zone {
  if (p >= 0.55 && p <= 0.7) return "learning";
  return p > 0.7 ? "comfort" : "stretch";
}

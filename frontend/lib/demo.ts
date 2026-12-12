// The guided live-demo order: Twin → Problem + Red Team → Divergence → Mutator → Company.
// Problem ids and handle can be changed with env vars without touching code.
export const DEMO_HANDLE = process.env.NEXT_PUBLIC_DEMO_HANDLE || "tourist";
export const DEMO_REDTEAM_PROBLEM = process.env.NEXT_PUBLIC_DEMO_REDTEAM_PROBLEM || "best_streak";
export const DEMO_REDTEAM_FILE = process.env.NEXT_PUBLIC_DEMO_REDTEAM_FILE || "buggy_overflow.cpp";
export const DEMO_DIVERGENCE_PROBLEM = process.env.NEXT_PUBLIC_DEMO_DIVERGENCE_PROBLEM || "fewest_coins";
export const DEMO_DIVERGENCE_FILE = process.env.NEXT_PUBLIC_DEMO_DIVERGENCE_FILE || "wrong_greedy.cpp";
export const DEMO_MUTATE_SKILL = process.env.NEXT_PUBLIC_DEMO_MUTATE_SKILL || "sk_dp_state_prev";

export interface DemoStep {
  title: string;
  hint: string;
  href: string;
}

export const DEMO_STEPS: DemoStep[] = [
  {
    title: "Solver Twin",
    hint: "The micro-skill map built from Codeforces history, the 5 weakest skills, and problems in the 55-70% learning zone.",
    href: `/twin/${encodeURIComponent(DEMO_HANDLE)}?demo=1`,
  },
  {
    title: "Red Team",
    hint: "Click Red Team. It names the hidden assumption and the exact input that breaks this code, never the fix.",
    href: `/problem/${DEMO_REDTEAM_PROBLEM}?demo=2&load=${encodeURIComponent(DEMO_REDTEAM_FILE)}`,
  },
  {
    title: "Divergence Coach",
    hint: "A wrong greedy attempt. Click Divergence: it highlights one line and asks one question.",
    href: `/problem/${DEMO_DIVERGENCE_PROBLEM}?demo=3&load=${encodeURIComponent(DEMO_DIVERGENCE_FILE)}`,
  },
  {
    title: "Mutator",
    hint: "Click Generate. A new problem aimed at the weak skill is accepted only if ref and brute agree on every test.",
    href: `/mutate?demo=4&problem=${DEMO_REDTEAM_PROBLEM}&skill=${DEMO_MUTATE_SKILL}`,
  },
  {
    title: "Company view",
    hint: "Aggregated, anonymized mistake patterns for a sample cohort.",
    href: `/company?demo=5`,
  },
];

/** Remember the last handle so other pages can show personal predictions. */
export function rememberHandle(handle: string) {
  try {
    localStorage.setItem("spar_handle", handle);
  } catch {
    /* storage unavailable */
  }
}

export function lastHandle(): string | null {
  try {
    return localStorage.getItem("spar_handle");
  } catch {
    return null;
  }
}

export function rememberWeakest(skills: string[]) {
  try {
    localStorage.setItem("spar_weakest", JSON.stringify(skills));
  } catch {
    /* storage unavailable */
  }
}

export function lastWeakest(): string[] {
  try {
    const v = JSON.parse(localStorage.getItem("spar_weakest") || "[]");
    return Array.isArray(v) ? v.filter((s) => typeof s === "string") : [];
  } catch {
    return [];
  }
}

// Realistic mock data so the whole UI works without the backend.
// Enabled with NEXT_PUBLIC_USE_MOCKS=1.
import type {
  CompanyInsights,
  DemoCode,
  DivergenceResponse,
  GenomeResponse,
  MutateResponse,
  PredictResponse,
  ProblemDetail,
  ProblemSummary,
  RedTeamResponse,
  RunResponse,
  TwinResponse,
} from "./types";
import { FALLBACK_SKILLS } from "./skills";

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

// ---------------------------------------------------------------- problems

const BEST_STREAK_STATEMENT = `You track a player's score changes over **n** rounds: the i-th change is $a_i$ (it can be negative).

A *streak* is a non-empty block of consecutive rounds. Find the largest total score of any streak.

### Input
The first line contains **t** ($1 \\le t \\le 10^4$), the number of testcases.
Each testcase has a line with **n** ($1 \\le n \\le 2 \\cdot 10^5$) and a line with $a_1, \\dots, a_n$ ($|a_i| \\le 10^9$).
The sum of **n** over all testcases does not exceed $2 \\cdot 10^5$.

### Output
For each testcase print one integer: the maximum streak total.

### Example
\`\`\`
Input
2
5
-1 3 -2 4 -7
3
-5 -2 -9

Output
5
-2
\`\`\``;

const FEWEST_COINS_STATEMENT = `A vending machine has **n** coin types with values $c_1, \\dots, c_n$ and an unlimited supply of each.

Pay exactly **x** using as few coins as possible, or report that it is impossible.

### Input
The first line contains **n** and **x** ($1 \\le n \\le 100$, $1 \\le x \\le 10^6$).
The second line contains $c_1, \\dots, c_n$ ($1 \\le c_i \\le 10^6$).

### Output
Print the minimum number of coins, or **-1** if **x** cannot be paid exactly.

### Example
\`\`\`
Input
3 6
1 3 4

Output
2
\`\`\``;

const VARIANT_STATEMENT = `The arena runs **n** rounds with score changes $a_1, \\dots, a_n$. You may pick one streak of consecutive rounds, but there is a twist: **you may skip at most one round inside your streak** (its score is not counted, and the streak must still contain at least one counted round).

Find the largest total you can get.

### Input
The first line contains **n** ($1 \\le n \\le 2 \\cdot 10^5$), the second line $a_1, \\dots, a_n$ ($|a_i| \\le 10^9$).

### Output
Print one integer, the best possible total.

### Example
\`\`\`
Input
5
4 -10 3 -1 2

Output
8
\`\`\``;

export const MOCK_PROBLEMS: ProblemDetail[] = [
  {
    id: "best_streak",
    title: "Best Streak",
    rating: 1300,
    micro_skills: ["sk_dp_state_prev", "sk_math_overflow", "sk_impl_edge_cases"],
    statement: BEST_STREAK_STATEMENT,
  },
  {
    id: "fewest_coins",
    title: "Fewest Coins",
    rating: 1500,
    micro_skills: ["sk_dp_knapsack", "sk_greedy_exchange"],
    statement: FEWEST_COINS_STATEMENT,
  },
];

const MOCK_VARIANTS: Record<string, ProblemDetail> = {};

// ---------------------------------------------------------------- demo code

const BUGGY_OVERFLOW = `#include <bits/stdc++.h>
using namespace std;

int main() {
    int t;
    scanf("%d", &t);
    while (t--) {
        int n;
        scanf("%d", &n);
        vector<int> a(n);
        for (auto &x : a) scanf("%d", &x);
        int best = a[0], cur = 0;
        for (int i = 0; i < n; i++) {
            cur = max(a[i], cur + a[i]);
            best = max(best, cur);
        }
        printf("%d\\n", best);
    }
}
`;

const BUGGY_ALLNEG = `#include <bits/stdc++.h>
using namespace std;

int main() {
    int t;
    scanf("%d", &t);
    while (t--) {
        int n;
        scanf("%d", &n);
        vector<long long> a(n);
        for (auto &x : a) scanf("%lld", &x);
        long long best = 0, cur = 0;
        for (int i = 0; i < n; i++) {
            cur = max(0LL, cur + a[i]);
            best = max(best, cur);
        }
        printf("%lld\\n", best);
    }
}
`;

const WRONG_GREEDY = `#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, x;
    cin >> n >> x;
    vector<int> c(n);
    for (auto &v : c) cin >> v;
    sort(c.rbegin(), c.rend());
    int coins = 0;
    for (int v : c) {
        coins += x / v;
        x %= v;
    }
    cout << (x == 0 ? coins : -1) << "\\n";
}
`;

export const MOCK_DEMO_CODE: Record<string, DemoCode[]> = {
  best_streak: [
    { name: "buggy_overflow.cpp", code: BUGGY_OVERFLOW },
    { name: "buggy_allneg.cpp", code: BUGGY_ALLNEG },
  ],
  fewest_coins: [{ name: "wrong_greedy.cpp", code: WRONG_GREEDY }],
};

// ---------------------------------------------------------------- twin

function hashStr(s: string): number {
  let h = 2166136261;
  for (const ch of s.toLowerCase()) {
    h ^= ch.charCodeAt(0);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function rng(seed: number) {
  let s = seed || 1;
  return () => {
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    return ((s >>> 0) % 10000) / 10000;
  };
}

// Real Codeforces problems, used as mock recommendations.
const CF_POOL: { problem_id: string; name: string; rating: number; micro_skills: string[] }[] = [
  { problem_id: "1272D", name: "Remove One Element", rating: 1500, micro_skills: ["sk_dp_state_prev"] },
  { problem_id: "1343C", name: "Alternating Subsequence", rating: 1200, micro_skills: ["sk_dp_state_prev", "sk_greedy_exchange"] },
  { problem_id: "1201C", name: "Maximum Median", rating: 1400, micro_skills: ["sk_bs_on_answer"] },
  { problem_id: "1324D", name: "Pair of Topics", rating: 1400, micro_skills: ["sk_two_pointers_monotonic", "sk_greedy_sort_key"] },
  { problem_id: "1398C", name: "Good Subarrays", rating: 1600, micro_skills: ["sk_prefix_sums"] },
  { problem_id: "1426D", name: "Non-zero Segments", rating: 1500, micro_skills: ["sk_prefix_sums", "sk_greedy_exchange"] },
  { problem_id: "1520D", name: "Same Differences", rating: 1200, micro_skills: ["sk_math_overflow"] },
  { problem_id: "1352C", name: "K-th Not Divisible by n", rating: 1200, micro_skills: ["sk_bs_on_answer"] },
  { problem_id: "1360E", name: "Polygon", rating: 1300, micro_skills: ["sk_impl_edge_cases"] },
  { problem_id: "1367C", name: "Social Distance", rating: 1300, micro_skills: ["sk_impl_edge_cases", "sk_greedy_exchange"] },
  { problem_id: "1399C", name: "Boats Competition", rating: 1200, micro_skills: ["sk_two_pointers_monotonic"] },
  { problem_id: "1335C", name: "Two Teams Composing", rating: 1100, micro_skills: ["sk_greedy_sort_key"] },
  { problem_id: "1365C", name: "Rotation Matching", rating: 1400, micro_skills: ["sk_impl_multitest_reset"] },
];

export function mockTwin(handle: string): TwinResponse {
  const rand = rng(hashStr(handle));
  const skills: Record<string, number> = {};
  const attempts: Record<string, number> = {};
  for (const id of Object.keys(FALLBACK_SKILLS)) {
    skills[id] = Math.round(1050 + rand() * 650);
    attempts[id] = Math.round(3 + rand() * 40);
  }
  // Make the demo story land: DP-with-previous-state is weak.
  skills["sk_dp_state_prev"] = Math.min(skills["sk_dp_state_prev"], 1080);
  const weakest = Object.entries(skills)
    .sort((a, b) => a[1] - b[1])
    .slice(0, 5)
    .map(([id]) => id);
  const recommended = CF_POOL.slice(0, 10)
    .map((p, i) => ({ ...p, p_solve: Math.round((0.56 + ((i * 7 + rand() * 10) % 14) / 100) * 100) / 100 }))
    .sort((a, b) => {
      const aw = a.micro_skills.some((s) => weakest.includes(s)) ? 0 : 1;
      const bw = b.micro_skills.some((s) => weakest.includes(s)) ? 0 : 1;
      return aw - bw;
    });
  return {
    handle,
    skills,
    weakest,
    recommended,
    skill_info: FALLBACK_SKILLS,
    attempts,
    stats: { submissions: 412, attempted: 236, solved: 201, low_data: false, source: "mock" },
  };
}

export function mockPredict(handle: string, problemId: string): PredictResponse {
  const r = rng(hashStr(handle + problemId))();
  return { p_solve: Math.round((0.35 + r * 0.5) * 100) / 100 };
}

// ---------------------------------------------------------------- engines

export function mockRun(code: string, input: string): RunResponse {
  if (!code.includes("main")) {
    return { stdout: "", time_ms: 0, verdict: "CE", stderr: "error: 'main' was not declared" };
  }
  const firstLine = input.trim().split("\n")[0] ?? "";
  return { stdout: firstLine ? "5\n-2\n" : "", time_ms: 14, verdict: "OK" };
}

function lineOf(code: string, needle: string, fallback: number): number {
  const idx = code.split("\n").findIndex((l) => l.includes(needle));
  return idx >= 0 ? idx + 1 : fallback;
}

export function mockRedTeam(problemId: string, code: string): RedTeamResponse {
  if (code.includes("best = 0")) {
    return {
      assumptions: [
        {
          id: "a1",
          description: "Assumes the best streak is never negative: the answer starts at 0, so an all-negative array prints 0.",
          line: lineOf(code, "best = 0", 12),
          category: "boundary",
        },
        {
          id: "a2",
          description: "Assumes the running total fits in the chosen type.",
          line: lineOf(code, "cur + a[i]", 14),
          category: "overflow",
        },
      ],
      tests: [
        { assumption_id: "a1", input: "1\n3\n-5 -2 -9\n", expected: "-2", got: "0", verdict: "WA", broke: true },
        { assumption_id: "a1", input: "1\n1\n-7\n", expected: "-7", got: "0", verdict: "WA", broke: true },
        { assumption_id: "a2", input: "1\n3\n1000000000 1000000000 1000000000\n", expected: "3000000000", got: "3000000000", verdict: "OK", broke: false },
      ],
    };
  }
  if (problemId === "fewest_coins" || code.includes("x / v")) {
    return {
      assumptions: [
        {
          id: "a1",
          description: "Assumes taking the largest coin first is always optimal.",
          line: lineOf(code, "x / v", 11),
          category: "ordering",
        },
        { id: "a2", description: "Assumes an exact payment exists when a small coin is present.", line: lineOf(code, "x == 0", 14), category: "boundary" },
      ],
      tests: [
        { assumption_id: "a1", input: "3 6\n1 3 4\n", expected: "2", got: "3", verdict: "WA", broke: true },
        { assumption_id: "a1", input: "2 6\n4 3\n", expected: "2", got: "-1", verdict: "WA", broke: true },
        { assumption_id: "a2", input: "1 5\n1\n", expected: "5", got: "5", verdict: "OK", broke: false },
      ],
    };
  }
  return {
    assumptions: [
      {
        id: "a1",
        description: "Assumes the running sum fits in a 32-bit int. Three values of 10^9 already exceed 2^31 - 1.",
        line: lineOf(code, "cur + a[i]", 14),
        category: "overflow",
      },
      {
        id: "a2",
        description: "Assumes n ≥ 1 so a[0] exists (guaranteed by the constraints).",
        line: lineOf(code, "a[0]", 12),
        category: "boundary",
      },
      {
        id: "a3",
        description: "Assumes nothing carries over between testcases.",
        line: lineOf(code, "while (t--)", 7),
        category: "reset",
      },
    ],
    tests: [
      { assumption_id: "a1", input: "1\n3\n1000000000 1000000000 1000000000\n", expected: "3000000000", got: "-1294967296", verdict: "WA", broke: true },
      { assumption_id: "a2", input: "1\n1\n-5\n", expected: "-5", got: "-5", verdict: "OK", broke: false },
      { assumption_id: "a3", input: "2\n2\n5 5\n1\n-3\n", expected: "10\n-3", got: "10\n-3", verdict: "OK", broke: false },
    ],
  };
}

export function mockDivergence(problemId: string, code: string): DivergenceResponse {
  if (problemId === "fewest_coins" || code.includes("sort(c.rbegin()")) {
    return {
      divergence_line: lineOf(code, "x / v", 11),
      wrong_decision: "You decided the largest coin should always be used as many times as possible, and never revisited that choice.",
      question: "With coins 1, 3 and 4, how would you pay 6, and does your first move match what your code does?",
    };
  }
  return {
    divergence_line: lineOf(code, "best", 12),
    wrong_decision: "You fixed the starting value of the answer before thinking about what the smallest possible answer is.",
    question: "If every round loses points, which streak should win, and what would your program print for it?",
  };
}

export function mockMutate(problemId: string, weakSkill: string): MutateResponse {
  const variant_id = `${problemId}_v${(hashStr(weakSkill) % 90) + 10}`;
  const detail: ProblemDetail = {
    id: variant_id,
    title: "Streak With One Skip",
    rating: 1600,
    micro_skills: [weakSkill],
    statement: VARIANT_STATEMENT,
  };
  MOCK_VARIANTS[variant_id] = detail;
  return {
    variant_id,
    title: detail.title,
    statement: detail.statement,
    skill_targeted: weakSkill,
    verified: { tests_run: 1000, passed: 1000 },
    status: "verified",
  };
}

export function mockProblems(): ProblemSummary[] {
  return MOCK_PROBLEMS.map((p) => ({ id: p.id, title: p.title, rating: p.rating, micro_skills: p.micro_skills }));
}

export function mockProblem(id: string): ProblemDetail | null {
  return MOCK_PROBLEMS.find((p) => p.id === id) ?? MOCK_VARIANTS[id] ?? (id.includes("_v") ? {
    id,
    title: "Streak With One Skip",
    rating: 1600,
    micro_skills: ["sk_dp_state_prev"],
    statement: VARIANT_STATEMENT,
  } : null);
}

// ---------------------------------------------------------------- company

export const MOCK_COMPANY: CompanyInsights = {
  cohort: { name: "Sample cohort: 2nd-year CS batch", students: 184, submissions: 9312, sample: true },
  heatmap: Object.entries(FALLBACK_SKILLS).map(([id, info], i) => ({
    skill_id: id,
    skill_name: info.name,
    parent: info.parent,
    attempts: 300 + ((i * 137) % 900),
    failure_rate: [0.62, 0.41, 0.55, 0.33, 0.29, 0.47, 0.58, 0.36, 0.51, 0.44, 0.24, 0.31, 0.27, 0.39][i % 14],
  })),
  top_failures: [
    { pattern: "Answer initialised to 0 when every value can be negative", share: 0.21, example: "max subarray, best gain" },
    { pattern: "32-bit overflow in running sums and products", share: 0.18, example: "sum of n values up to 1e9" },
    { pattern: "Greedy choice taken without an exchange argument", share: 0.15, example: "coin change with arbitrary coins" },
    { pattern: "Global arrays not reset between testcases", share: 0.12, example: "visited[], counters" },
    { pattern: "Off-by-one on inclusive window bounds", share: 0.09, example: "two pointers, prefix sums" },
  ],
  question_twists: [
    { skill_id: "sk_dp_state_prev", twist: "Allow skipping exactly one element, so the state must remember whether the skip was used." },
    { skill_id: "sk_greedy_exchange", twist: "Use non-canonical coin sets so 'largest first' fails on small amounts." },
    { skill_id: "sk_math_overflow", twist: "Raise value bounds to 10^9 with n up to 2·10^5 so int sums overflow." },
    { skill_id: "sk_impl_multitest_reset", twist: "Add many tiny testcases after one large one, so stale state shows up." },
  ],
};

// ---------------------------------------------------------------- bug genome

const GENE_META: Omit<GenomeResponse["genes"][number], "count" | "share" | "trend" | "top_skills">[] = [
  { id: "misread", label: "Fails on test 1", description: "Wrong answer on the very first test: the statement or the sample was misread, or the code was never run on it.", hint: "Before submitting, run every sample and write one tiny case of your own by hand." },
  { id: "wrong_idea", label: "Wrong core idea", description: "Passes a few tests, then fails: the approach itself does not hold in general.", hint: "Try to break your idea on paper with a small case before you write code." },
  { id: "edge_case", label: "Hidden edge cases", description: "Passes most tests, then fails late or gets hacked: an edge case, overflow or bound slipped through.", hint: "Run Red Team before submitting and check n = 1, max values and 64-bit sums." },
  { id: "too_slow", label: "Too slow", description: "Time limit exceeded: the complexity was underestimated for the constraints.", hint: "Estimate operations from the constraints first: 10^8 simple steps is about one second." },
  { id: "crash", label: "Crashes", description: "Runtime error or memory limit: out-of-bounds access, too much memory or too-deep recursion.", hint: "Check array sizes against the maximum n and avoid recursion depth above ~10^5." },
];

export function mockGenome(handle: string): GenomeResponse {
  const rand = rng(hashStr(handle + "genome"));
  const weights = { misread: 0.14, wrong_idea: 0.22, edge_case: 0.38, too_slow: 0.16, crash: 0.1 };
  const timeline = Array.from({ length: 12 }, (_, i) => {
    const d = new Date(Date.UTC(2026, 0 + i, 1));
    const total = Math.round(6 + rand() * 18);
    const row: Record<string, number | string> = { month: d.toISOString().slice(0, 7) };
    for (const [k, w] of Object.entries(weights)) {
      // edge cases fade over the year, too-slow rises: a story worth showing
      const drift = k === "edge_case" ? 1.3 - i * 0.06 : k === "too_slow" ? 0.6 + i * 0.08 : 1;
      row[k] = Math.round(total * w * drift * (0.7 + rand() * 0.6));
    }
    return row as GenomeResponse["timeline"][number];
  });
  const counts = Object.fromEntries(GENE_META.map((g) => [g.id, timeline.reduce((a, r) => a + r[g.id], 0)]));
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  const topSkills: Record<string, string[]> = {
    misread: ["sk_impl_edge_cases", "sk_constructive_pattern"],
    wrong_idea: ["sk_greedy_exchange", "sk_dp_state_prev"],
    edge_case: ["sk_math_overflow", "sk_impl_edge_cases"],
    too_slow: ["sk_bs_on_answer", "sk_two_pointers_monotonic"],
    crash: ["sk_graph_bfs_grid", "sk_impl_multitest_reset"],
  };
  const trends: Record<string, number> = { misread: -0.02, wrong_idea: 0.01, edge_case: -0.09, too_slow: 0.08, crash: 0.02 };
  const genes = GENE_META.map((g) => ({
    ...g,
    count: counts[g.id],
    share: Math.round((counts[g.id] / total) * 1000) / 1000,
    trend: trends[g.id],
    top_skills: topSkills[g.id],
  }));
  const dominant = [...genes].sort((a, b) => b.count - a.count)[0].id;
  return {
    handle,
    source: "mock",
    total_submissions: 412,
    total_mistakes: total,
    dominant,
    genes,
    timeline,
    persistence: { problems: 236, avg_attempts_to_ac: 1.84, gave_up_rate: 0.15 },
  };
}

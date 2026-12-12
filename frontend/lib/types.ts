// Types that mirror the backend API contract.
// Optional fields are additive extras; the UI works without them.

export type RunVerdict = "OK" | "TLE" | "RE" | "CE";

export interface RunRequest {
  code: string;
  input: string;
}

export interface RunResponse {
  stdout: string;
  time_ms: number;
  verdict: RunVerdict;
  stderr?: string;
}

export type AssumptionCategory =
  | "boundary"
  | "overflow"
  | "ordering"
  | "reset"
  | "complexity"
  | "other";

export interface Assumption {
  id: string;
  description: string;
  line: number;
  category: AssumptionCategory | string;
}

export interface RedTeamTest {
  assumption_id: string;
  input: string;
  expected: string;
  got: string;
  verdict: string;
  broke: boolean;
}

export interface RedTeamResponse {
  assumptions: Assumption[];
  tests: RedTeamTest[];
}

export interface MutateResponse {
  variant_id: string;
  title: string;
  statement: string;
  skill_targeted: string;
  verified: { tests_run: number; passed: number };
  status: "verified" | "rejected";
  reason?: string;
}

export interface DivergenceResponse {
  divergence_line: number;
  wrong_decision: string;
  question: string;
}

export interface SkillInfo {
  name: string;
  parent: string;
}

export interface Recommendation {
  problem_id: string;
  name: string;
  rating: number;
  p_solve: number;
  micro_skills?: string[];
}

export interface TwinResponse {
  handle: string;
  skills: Record<string, number>;
  weakest: string[];
  recommended: Recommendation[];
  // Additive extras served by the Twin module (optional).
  skill_info?: Record<string, SkillInfo>;
  attempts?: Record<string, number>;
  stats?: {
    submissions: number;
    attempted: number;
    solved: number;
    low_data: boolean;
    source: "live" | "cache" | "mock";
  };
  note?: string;
}

export interface PredictResponse {
  p_solve: number;
}

export interface ProblemSummary {
  id: string;
  title: string;
  rating: number;
  micro_skills: string[];
}

export interface ProblemDetail extends ProblemSummary {
  statement: string;
}

export interface DemoCode {
  name: string; // file name, e.g. buggy_n1.cpp
  code: string;
}

export interface CompanyHeatCell {
  skill_id: string;
  skill_name: string;
  parent: string;
  attempts: number;
  failure_rate: number; // 0..1
}

export interface CompanyFailure {
  pattern: string;
  share: number; // 0..1 of all failures
  example?: string;
}

export interface CompanyTwist {
  skill_id: string;
  twist: string;
}

export interface CompanyInsights {
  cohort: { name: string; students: number; submissions: number; sample: boolean };
  heatmap: CompanyHeatCell[];
  top_failures: CompanyFailure[];
  question_twists: CompanyTwist[];
}

export type GeneId = "misread" | "wrong_idea" | "edge_case" | "too_slow" | "crash";

export interface Gene {
  id: GeneId;
  label: string;
  description: string;
  hint: string;
  count: number;
  share: number; // 0..1 of all mistakes
  trend: number | null; // change in share, last 90 days vs before
  top_skills: string[];
}

export type GenomeMonth = { month: string } & Record<GeneId, number>;

export interface GenomeResponse {
  handle: string;
  source?: string;
  total_submissions: number;
  total_mistakes: number;
  dominant: GeneId | null;
  genes: Gene[];
  timeline: GenomeMonth[];
  persistence: { problems: number; avg_attempts_to_ac: number | null; gave_up_rate: number | null };
}

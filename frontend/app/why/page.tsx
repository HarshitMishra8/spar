import Link from "next/link";
import { Card, LinkButton } from "@/components/ui";
import { DEMO_STEPS } from "@/lib/demo";

export const metadata = { title: "Why SPAR" };

const PROBLEMS = [
  ["❌", "The judge says only “wrong”", "No hint about which assumption broke, where the reasoning diverged, or which skill is actually weak."],
  ["📖", "Editorials reveal everything", "Students read the full solution after one WA and learn very little from it."],
  ["🤖", "AI made answers free", "Getting answers has never been easier. Becoming a better problem solver has never been harder."],
];

const PARTS = [
  ["🧠", "Solver Twin", "Elo per micro-skill from Codeforces history. Predicts solve chance and keeps practice in the 55–70% learning zone.", "a black-box score"],
  ["🔴", "Red Team", "Finds hidden assumptions, builds validated adversarial inputs, and shows only the input that breaks you.", "the fix"],
  ["🟡", "Divergence Coach", "Finds the single line where your reasoning went wrong and asks one Socratic question.", "code or the solution"],
  ["🔵", "Mutator", "Generates a new problem aimed at your weakest skill, accepted only if ref and brute force agree.", "unverified problems"],
  ["🧬", "Bug Genome", "Learns your recurring mistake patterns from your own verdicts and tracks whether they fade.", "guesses about you"],
];

const COMPARE: [string, string, string, string][] = [
  ["Gives you the full solution", "Yes", "Yes", "Never"],
  ["Shows the input that breaks your code", "No", "Sometimes", "Yes, verified"],
  ["Knows your weak micro-skills", "No", "No", "Yes"],
  ["Practice tuned to your level", "No", "No", "55–70% zone"],
  ["Checks its own output", "n/a", "No", "Brute force + validator"],
];

const TRACKS = [
  ["01", "Training infrastructure", "Mutator practice + learning-zone recommendations"],
  ["02", "Learning analytics", "Micro-skill mastery map, Bug Genome, divergence insights"],
  ["03", "Problem setting", "Verified variants that target a specific skill"],
  ["04", "Testing systems", "Assumption-driven adversarial tests, stress + shrink"],
  ["05", "Contest integrity", "A unique verified variant per candidate: nothing to leak"],
  ["06", "Quality assurance", "Differential verification of every generated problem"],
];

const AUDIENCES = [
  ["Students", "Free core", "A personal sparring partner that makes them stronger instead of solving for them."],
  ["Colleges & coaching", "Per-seat licence", "Cohort view of where students actually break, and practice sets generated for the batch's weak skills."],
  ["Companies", "Per-assessment", "Leak-proof, difficulty-calibrated variants per candidate, plus anonymized mistake intelligence."],
];

export default function WhyPage() {
  return (
    <div className="space-y-20 pb-10 pt-6">
      <section className="mx-auto max-w-3xl text-center">
        <div className="text-sm font-medium text-accent">HOL0CRON 2026 · KIIT University</div>
        <h1 className="mt-3 text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
          Everyone built an AI assistant.
          <br />
          <span className="text-accent">We built an AI opponent.</span>
        </h1>
        <p className="mx-auto mt-5 max-w-xl text-muted">
          Platforms store your <b className="text-ink">results</b>. Nobody models your <b className="text-ink">skill</b>. SPAR does,
          and then attacks exactly where you are weak, without ever writing the solution for you.
        </p>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-semibold uppercase tracking-wider text-muted">The problem</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {PROBLEMS.map(([icon, t, d]) => (
            <Card key={t} className="p-6">
              <div className="text-2xl">{icon}</div>
              <h3 className="mt-3 font-semibold">{t}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{d}</p>
            </Card>
          ))}
        </div>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-semibold uppercase tracking-wider text-muted">One brain, adversarial agents</h2>
        <div className="grid gap-3 lg:grid-cols-5">
          {PARTS.map(([icon, name, what, never]) => (
            <Card key={name} className="flex flex-col p-5">
              <div className="text-2xl">{icon}</div>
              <h3 className="mt-3 font-semibold">{name}</h3>
              <p className="mt-2 flex-1 text-sm leading-relaxed text-muted">{what}</p>
              <div className="mt-4 rounded-md border border-line bg-panel-2 px-2.5 py-1.5 text-xs">
                <span className="text-bad">Never gives:</span> <span className="text-ink/85">{never}</span>
              </div>
            </Card>
          ))}
        </div>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-semibold uppercase tracking-wider text-muted">The loop</h2>
        <div className="flex flex-col items-stretch gap-2 md:flex-row md:items-center">
          {["Twin finds your weakness", "Mutator builds a verified problem", "You solve it yourself", "Red Team tries to break it", "Coach shows where you diverged", "Twin + Genome update"].map(
            (s, i, arr) => (
              <div key={s} className="flex flex-1 items-center gap-2">
                <div className="flex-1 rounded-lg border border-line bg-panel p-3 text-center text-sm">
                  <div className="text-xs text-accent">{i + 1}</div>
                  {s}
                </div>
                {i < arr.length - 1 && <span className="hidden text-muted md:inline">→</span>}
              </div>
            ),
          )}
        </div>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-semibold uppercase tracking-wider text-muted">How it compares</h2>
        <Card className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs uppercase tracking-wider text-muted">
                <th className="p-4 font-medium"></th>
                <th className="p-4 font-medium">Editorial</th>
                <th className="p-4 font-medium">AI assistant</th>
                <th className="p-4 font-medium text-accent">SPAR</th>
              </tr>
            </thead>
            <tbody>
              {COMPARE.map(([row, a, b, c]) => (
                <tr key={row} className="border-b border-line/60 last:border-0">
                  <td className="p-4">{row}</td>
                  <td className="p-4 text-muted">{a}</td>
                  <td className="p-4 text-muted">{b}</td>
                  <td className="p-4 font-medium text-ink">{c}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-semibold uppercase tracking-wider text-muted">All six HOL0CRON tracks</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {TRACKS.map(([n, t, d]) => (
            <Card key={n} className="flex gap-4 p-5">
              <span className="font-mono text-2xl font-bold text-accent/70">{n}</span>
              <div>
                <h3 className="font-semibold">{t}</h3>
                <p className="mt-1 text-sm text-muted">{d}</p>
              </div>
            </Card>
          ))}
        </div>
      </section>

      <section>
        <h2 className="mb-5 text-sm font-semibold uppercase tracking-wider text-muted">Who it&apos;s for</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {AUDIENCES.map(([who, model, d]) => (
            <Card key={who} className="p-6">
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-semibold">{who}</h3>
                <span className="rounded-md border border-accent/40 bg-accent/10 px-2 py-0.5 text-xs text-accent">{model}</span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted">{d}</p>
            </Card>
          ))}
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <Card className="p-6">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted">Our principles</h2>
          <ul className="mt-4 space-y-3 text-sm">
            <li><b>Never solve for the student.</b> <span className="text-muted">No agent outputs corrected code. Coach output with code is rejected.</span></li>
            <li><b>Never report a false failure.</b> <span className="text-muted">Every attack is validated and checked with a brute force.</span></li>
            <li><b>Privacy first.</b> <span className="text-muted">Institution views are aggregated and anonymized; individual data only with consent.</span></li>
            <li><b>Honest models.</b> <span className="text-muted">Elo per micro-skill: simple, explainable, a baseline that improves with data.</span></li>
          </ul>
        </Card>
        <Card className="p-6">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted">What&apos;s next</h2>
          <ul className="mt-4 space-y-3 text-sm text-muted">
            <li>🧩 VS Code and browser extensions on Codeforces, AtCoder and LeetCode</li>
            <li>🔁 Spaced-repetition revision and “spot the bug” quizzes from your own code</li>
            <li>🏅 Verified-solve profiles for hiring</li>
            <li>🔌 Public API so judges and platforms can plug in SPAR</li>
          </ul>
        </Card>
      </section>

      <section className="text-center">
        <h2 className="text-2xl font-bold">Ready to get hit?</h2>
        <div className="mt-5 flex flex-wrap justify-center gap-3">
          <LinkButton href={DEMO_STEPS[0].href}>▶ Run the demo</LinkButton>
          <Link href="/" className="rounded-lg border border-line px-4 py-2 text-sm hover:border-muted">
            Build your Solver Twin
          </Link>
        </div>
      </section>
    </div>
  );
}

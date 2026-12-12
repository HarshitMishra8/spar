"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import HeroSpar from "@/components/HeroSpar";
import { Button, Card, LinkButton } from "@/components/ui";
import { DEMO_STEPS, lastHandle } from "@/lib/demo";

const AGENTS = [
  {
    icon: "🔴",
    name: "Red Team",
    line: "Hack yourself before the judge does.",
    body: "Reads your code, finds the hidden assumptions (n ≥ 2, sums fit in int, state reset between testcases…) and shows the exact input that breaks it. Every input is validated and checked against a brute force. The fix is your job.",
    tone: "text-bad",
  },
  {
    icon: "🔵",
    name: "Mutator",
    line: "New problems aimed at your weakest skill.",
    body: "Turns a problem you solved into a fresh variant that targets the micro-skill you struggle with. A variant is accepted only if the reference and brute-force solutions agree on hundreds of random tests.",
    tone: "text-sky-400",
  },
  {
    icon: "🟡",
    name: "Divergence Coach",
    line: "An editorial that reveals one step at a time.",
    body: "Compares your wrong attempt with a correct approach, finds the single line where your reasoning went wrong, and asks you one Socratic question. No code. No full solution.",
    tone: "text-warn",
  },
];

export default function Home() {
  const router = useRouter();
  const [handle, setHandle] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const h = lastHandle();
    if (h) setHandle(h);
  }, []);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const h = handle.trim();
    if (!/^[A-Za-z0-9_.-]{2,24}$/.test(h)) {
      setError("Enter a Codeforces handle (letters, digits, _ . -).");
      return;
    }
    router.push(`/twin/${encodeURIComponent(h)}`);
  };

  return (
    <div className="space-y-16 pt-8">
      <section className="mx-auto max-w-3xl text-center">
        <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-line bg-panel px-3 py-1 text-xs text-muted">
          <span className="h-1.5 w-1.5 rounded-full bg-accent" /> An AI sparring partner for competitive programmers
        </div>
        <h1 className="text-4xl font-bold leading-tight tracking-tight sm:text-6xl">
          AI that <span className="text-accent">fights you</span>,<br />so you get better.
        </h1>
        <p className="mx-auto mt-5 max-w-xl text-muted">
          SPAR models your skill at the micro-skill level, attacks exactly where you are weak, and helps you find your own
          mistakes. It never writes the solution for you.
        </p>

        <form onSubmit={submit} className="mx-auto mt-8 flex max-w-md flex-col gap-2 sm:flex-row">
          <input
            value={handle}
            onChange={(e) => {
              setHandle(e.target.value);
              setError("");
            }}
            placeholder="Your Codeforces handle"
            aria-label="Codeforces handle"
            className="h-11 flex-1 rounded-lg border border-line bg-panel px-4 text-sm outline-none transition placeholder:text-muted focus:border-accent"
          />
          <Button type="submit" className="h-11 whitespace-nowrap">
            Build my Solver Twin →
          </Button>
        </form>
        {error && <p className="mt-2 text-sm text-warn">{error}</p>}

        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <LinkButton href={DEMO_STEPS[0].href} variant="ghost">
            ▶ Run the demo
          </LinkButton>
          <LinkButton href="/why" variant="ghost">
            Why SPAR?
          </LinkButton>
        </div>
      </section>

      <HeroSpar />

      <section className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line md:grid-cols-4">
        {[
          ["0", "lines of solution code written for you"],
          ["55–70%", "learning zone where every practice problem lands"],
          ["500+", "random tests before a generated problem is accepted"],
          ["5", "mistake genes learned from your own verdicts"],
        ].map(([big, small]) => (
          <div key={small} className="bg-panel p-5">
            <div className="text-2xl font-bold text-accent">{big}</div>
            <div className="mt-1 text-xs text-muted">{small}</div>
          </div>
        ))}
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        {AGENTS.map((a) => (
          <Card key={a.name} className="p-6">
            <div className="text-2xl">{a.icon}</div>
            <h3 className={`mt-3 text-lg font-semibold ${a.tone}`}>{a.name}</h3>
            <p className="mt-1 text-sm font-medium text-ink">{a.line}</p>
            <p className="mt-3 text-sm leading-relaxed text-muted">{a.body}</p>
          </Card>
        ))}
      </section>

      <section>
        <Card className="p-6">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-muted">The loop</h3>
          <ol className="mt-4 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-5">
            {[
              ["🧠", "Solver Twin finds your weakness"],
              ["🔵", "Mutator builds a verified problem that attacks it"],
              ["⌨️", "You solve it yourself"],
              ["🔴", "Red Team tries to break your code"],
              ["🟡", "Divergence Coach shows where your thinking went wrong"],
            ].map(([icon, text], i) => (
              <li key={text} className="flex items-start gap-3 rounded-lg border border-line bg-panel-2 p-3">
                <span className="text-lg">{icon}</span>
                <span>
                  <span className="mr-1 text-muted">{i + 1}.</span>
                  {text}
                </span>
              </li>
            ))}
          </ol>
        </Card>
      </section>
    </div>
  );
}

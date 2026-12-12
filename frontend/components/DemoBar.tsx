"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { DEMO_STEPS } from "@/lib/demo";

/** Shown while walking through the demo (?demo=N in the URL). */
export default function DemoBar() {
  const params = useSearchParams();
  const n = Number(params.get("demo"));
  if (!n || n < 1 || n > DEMO_STEPS.length) return null;
  const step = DEMO_STEPS[n - 1];
  const prev = DEMO_STEPS[n - 2];
  const next = DEMO_STEPS[n];

  return (
    <div className="border-b border-accent/30 bg-accent/10">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-3 px-5 py-2.5 text-sm">
        <span className="rounded-md bg-accent px-2 py-0.5 text-xs font-bold text-accent-ink">
          DEMO {n}/{DEMO_STEPS.length}
        </span>
        <span className="font-semibold">{step.title}</span>
        <span className="hidden text-muted md:inline">{step.hint}</span>
        <div className="ml-auto flex items-center gap-2">
          {prev && (
            <Link href={prev.href} className="rounded-md px-3 py-1 text-muted hover:text-ink">
              ← {prev.title}
            </Link>
          )}
          {next ? (
            <Link href={next.href} className="rounded-md bg-accent px-3 py-1 font-medium text-accent-ink hover:brightness-110">
              Next: {next.title} →
            </Link>
          ) : (
            <Link href="/" className="rounded-md bg-accent px-3 py-1 font-medium text-accent-ink">
              Finish demo
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}

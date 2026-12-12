"""Bug Genome: the user's recurring mistake patterns, learned from Codeforces verdicts.

Every failed submission is sorted into one "gene" using only what the judge
reports (verdict + number of tests passed), so the result is explainable:

    misread     WA on test 1          the sample was misread or never run
    wrong_idea  WA after 1-4 tests    the core idea is wrong
    edge_case   WA after 5+ tests     a hidden edge case, overflow or bound
                (or hacked)
    too_slow    TLE                   complexity was underestimated
    crash       RE / MLE              out of bounds, memory, deep recursion

Pure functions; the router feeds it submissions from the Codeforces client.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Callable, Iterable, Mapping, Sequence

from . import model

GENES: list[dict[str, str]] = [
    {
        "id": "misread",
        "label": "Fails on test 1",
        "description": "Wrong answer on the very first test: the statement or the sample was misread, or the code was never run on it.",
        "hint": "Before submitting, run every sample and write one tiny case of your own by hand.",
    },
    {
        "id": "wrong_idea",
        "label": "Wrong core idea",
        "description": "Passes a few tests, then fails: the approach itself does not hold in general.",
        "hint": "Try to break your idea on paper with a small case before you write code.",
    },
    {
        "id": "edge_case",
        "label": "Hidden edge cases",
        "description": "Passes most tests, then fails late or gets hacked: an edge case, overflow or bound slipped through.",
        "hint": "Run Red Team before submitting and check n = 1, max values and 64-bit sums.",
    },
    {
        "id": "too_slow",
        "label": "Too slow",
        "description": "Time limit exceeded: the complexity was underestimated for the constraints.",
        "hint": "Estimate operations from the constraints first: 10^8 simple steps is about one second.",
    },
    {
        "id": "crash",
        "label": "Crashes",
        "description": "Runtime error or memory limit: out-of-bounds access, too much memory or too-deep recursion.",
        "hint": "Check array sizes against the maximum n and avoid recursion depth above ~10^5.",
    },
]
GENE_IDS = [g["id"] for g in GENES]

LATE_WA_TESTS = 5
RECENT_DAYS = 90
TIMELINE_MONTHS = 12


def classify(sub: Mapping) -> str | None:
    """Gene of one submission, or None if it is not a mistake we count."""
    verdict = sub.get("verdict")
    passed = int(sub.get("passedTestCount") or 0)
    if verdict == "WRONG_ANSWER":
        if passed == 0:
            return "misread"
        return "edge_case" if passed >= LATE_WA_TESTS else "wrong_idea"
    if verdict == "CHALLENGED":
        return "edge_case"
    if verdict in ("TIME_LIMIT_EXCEEDED", "IDLENESS_LIMIT_EXCEEDED"):
        return "too_slow"
    if verdict in ("RUNTIME_ERROR", "MEMORY_LIMIT_EXCEEDED"):
        return "crash"
    return None  # OK, compile errors, skipped, still testing...


def _month(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m")


def _last_months(end_ts: int, n: int) -> list[str]:
    d = datetime.fromtimestamp(end_ts, tz=timezone.utc)
    y, m = d.year, d.month
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return out[::-1]


def build_genome(
    submissions: Sequence[Mapping],
    skills_of: Callable[[str, Iterable[str]], list[str]],
) -> dict:
    subs = [s for s in submissions if s.get("creationTimeSeconds")]
    latest = max((int(s["creationTimeSeconds"]) for s in subs), default=0)
    recent_cut = latest - RECENT_DAYS * 86400

    counts: Counter[str] = Counter()
    recent: Counter[str] = Counter()
    earlier: Counter[str] = Counter()
    skill_hits: dict[str, Counter[str]] = defaultdict(Counter)
    monthly: dict[str, Counter[str]] = defaultdict(Counter)

    for s in subs:
        gene = classify(s)
        if gene is None:
            continue
        t = int(s["creationTimeSeconds"])
        counts[gene] += 1
        (recent if t >= recent_cut else earlier)[gene] += 1
        monthly[_month(t)][gene] += 1
        prob = s.get("problem") or {}
        key = model.problem_key(prob)
        if key:
            for sk in skills_of(key, prob.get("tags") or ()):
                skill_hits[gene][sk] += 1

    total = sum(counts.values())
    n_recent, n_earlier = sum(recent.values()), sum(earlier.values())
    genes = []
    for g in GENES:
        gid = g["id"]
        share = counts[gid] / total if total else 0.0
        trend = None
        if n_recent >= 5 and n_earlier >= 5:
            trend = round(recent[gid] / n_recent - earlier[gid] / n_earlier, 3)
        genes.append(
            {
                **g,
                "count": counts[gid],
                "share": round(share, 3),
                "trend": trend,  # change in share, last 90 days vs before; None if too little data
                "top_skills": [sk for sk, _ in skill_hits[gid].most_common(2)],
            }
        )

    # Persistence: attempts until AC, and problems abandoned without AC.
    per_problem: dict[str, list[Mapping]] = defaultdict(list)
    for s in subs:
        key = model.problem_key(s.get("problem") or {})
        if key:
            per_problem[key].append(s)
    tries_to_ac, gave_up = [], 0
    for lst in per_problem.values():
        lst.sort(key=lambda s: int(s["creationTimeSeconds"]))
        idx = next((i for i, s in enumerate(lst) if s.get("verdict") == "OK"), None)
        if idx is None:
            gave_up += 1
        else:
            tries_to_ac.append(idx + 1)

    timeline = []
    if latest:
        for month in _last_months(latest, TIMELINE_MONTHS):
            row = {"month": month}
            row.update({gid: monthly[month][gid] for gid in GENE_IDS})
            timeline.append(row)

    dominant = max(genes, key=lambda g: g["count"])["id"] if total else None
    return {
        "total_submissions": len(subs),
        "total_mistakes": total,
        "dominant": dominant,
        "genes": genes,
        "timeline": timeline,
        "persistence": {
            "problems": len(per_problem),
            "avg_attempts_to_ac": round(sum(tries_to_ac) / len(tries_to_ac), 2) if tries_to_ac else None,
            "gave_up_rate": round(gave_up / len(per_problem), 3) if per_problem else None,
        },
    }

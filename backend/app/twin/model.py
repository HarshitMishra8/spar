"""Solver Twin model: Elo per micro-skill (pure functions, no I/O).

For each problem the user attempted, with rating D, skill set S and
first-attempt outcome o (1 if eventually AC, 0 if never AC):
    E   = 1 / (1 + 10^((D - R_s) / 400))
    R_s += K * (o - E) / |S|                  (K = 32, R_s starts at 1200)
Prediction for a problem P:
    R_eff   = 0.5 * min(R_s) + 0.5 * mean(R_s)   over P's skills
    p_solve = 1 / (1 + 10^((D - R_eff) / 400))
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Sequence

START_RATING = 1200.0
K = 32.0


@dataclass(frozen=True)
class Attempt:
    problem_id: str      # e.g. "1520D"
    name: str
    rating: int          # problem difficulty D
    tags: tuple[str, ...]
    outcome: int         # 1 if eventually AC, 0 if never AC
    first_time: int      # creationTimeSeconds of the first submission


def expected(skill_rating: float, difficulty: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((difficulty - skill_rating) / 400.0))


def update(
    ratings: Mapping[str, float], skills: Sequence[str], difficulty: float, outcome: int, k: float = K
) -> dict[str, float]:
    """Returns new ratings after one attempt. Each skill moves by K*(o-E)/|S|."""
    new = dict(ratings)
    if not skills:
        return new
    share = k / len(skills)
    for s in skills:
        r = ratings.get(s, START_RATING)
        new[s] = r + share * (outcome - expected(r, difficulty))
    return new


def effective_rating(ratings: Mapping[str, float], skills: Sequence[str]) -> float:
    vals = [ratings.get(s, START_RATING) for s in skills] or [START_RATING]
    return 0.5 * min(vals) + 0.5 * (sum(vals) / len(vals))


def p_solve(ratings: Mapping[str, float], skills: Sequence[str], difficulty: float) -> float:
    return expected(effective_rating(ratings, skills), difficulty)


def problem_key(problem: Mapping) -> str | None:
    cid, idx = problem.get("contestId"), problem.get("index")
    if cid is None or idx is None:
        return None
    return f"{cid}{idx}"


def first_attempt_outcomes(submissions: Iterable[Mapping]) -> list[Attempt]:
    """One Attempt per problem, oldest first. Unrated problems are skipped."""
    first: dict[str, dict] = {}
    solved: set[str] = set()
    for sub in submissions:
        prob = sub.get("problem") or {}
        key = problem_key(prob)
        if key is None:
            continue
        t = int(sub.get("creationTimeSeconds") or 0)
        if key not in first or t < first[key]["t"]:
            first[key] = {"t": t, "problem": prob}
        if sub.get("verdict") == "OK":
            solved.add(key)
    out = []
    for key, info in first.items():
        prob = info["problem"]
        rating = prob.get("rating")
        if not rating:
            continue
        out.append(
            Attempt(
                problem_id=key,
                name=str(prob.get("name", key)),
                rating=int(rating),
                tags=tuple(prob.get("tags") or ()),
                outcome=1 if key in solved else 0,
                first_time=info["t"],
            )
        )
    out.sort(key=lambda a: (a.first_time, a.problem_id))
    return out


def build_ratings(
    attempts: Iterable[Attempt],
    skills_of: Callable[[Attempt], Sequence[str]],
    all_skills: Iterable[str] = (),
) -> tuple[dict[str, float], dict[str, int]]:
    """Replays attempts in time order. Returns (ratings, problems counted per skill)."""
    ratings = {s: START_RATING for s in all_skills}
    counts = {s: 0 for s in ratings}
    for a in attempts:
        sks = list(skills_of(a))
        if not sks:
            continue
        ratings = update(ratings, sks, a.rating, a.outcome)
        for s in sks:
            counts[s] = counts.get(s, 0) + 1
    return ratings, counts


def weakest(ratings: Mapping[str, float], counts: Mapping[str, int], n: int = 5) -> list[str]:
    """Lowest-rated skills, preferring skills we actually have evidence for."""
    seen = sorted((s for s in ratings if counts.get(s, 0) > 0), key=lambda s: (ratings[s], s))
    unseen = sorted((s for s in ratings if counts.get(s, 0) == 0), key=lambda s: s)
    return (seen + unseen)[:n]

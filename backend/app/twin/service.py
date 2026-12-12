"""Builds a user's Solver Twin and picks practice problems from the learning zone."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from . import cf_client, genome, model, skills

LEARNING_ZONE = (0.55, 0.70)
RATING_WINDOW = 300
N_RECOMMEND = 10
LOW_DATA_ATTEMPTS = 10
TWIN_TTL_S = 10 * 60
MAX_PER_SKILL = 3


class ProblemNotFound(Exception):
    pass


@dataclass
class Twin:
    handle: str
    ratings: dict[str, float]
    counts: dict[str, int]
    weakest: list[str]
    solved: set[str]
    attempted: set[str]
    submissions: int
    source: str
    built_at: float


_cache: dict[str, Twin] = {}
_cache_lock = threading.Lock()


def _skills_of_attempt(a: model.Attempt) -> list[str]:
    return skills.skills_for(a.problem_id, a.tags)


def get_twin(handle: str) -> Twin:
    key = handle.lower()
    with _cache_lock:
        hit = _cache.get(key)
    if hit and time.time() - hit.built_at < TWIN_TTL_S:
        return hit

    subs, source = cf_client.user_status(handle)
    attempts = model.first_attempt_outcomes(subs)
    ratings, counts = model.build_ratings(attempts, _skills_of_attempt, skills.taxonomy().keys())
    canonical = handle
    for s in subs:
        members = (s.get("author") or {}).get("members") or []
        if members and members[0].get("handle"):
            canonical = members[0]["handle"]
            break
    twin = Twin(
        handle=canonical,
        ratings=ratings,
        counts=counts,
        weakest=model.weakest(ratings, counts, 5),
        solved={a.problem_id for a in attempts if a.outcome == 1},
        attempted={a.problem_id for a in attempts},
        submissions=len(subs),
        source=source,
        built_at=time.time(),
    )
    with _cache_lock:
        _cache[key] = twin
    return twin


def average_skill(twin: Twin) -> float:
    seen = [r for s, r in twin.ratings.items() if twin.counts.get(s, 0) > 0]
    return sum(seen) / len(seen) if seen else model.START_RATING


def recommend(twin: Twin, problems: list[dict], n: int = N_RECOMMEND) -> list[dict]:
    """Unsolved problems in the learning zone, preferring the weakest skills."""
    avg = average_skill(twin)
    weak_rank = {s: i for i, s in enumerate(twin.weakest)}
    mid = sum(LEARNING_ZONE) / 2
    candidates = []
    for order, prob in enumerate(problems):
        key = model.problem_key(prob)
        rating = prob.get("rating")
        if key is None or not rating or key in twin.solved:
            continue
        if abs(rating - avg) > RATING_WINDOW:
            continue
        sks = skills.skills_for(key, prob.get("tags") or ())
        if not sks:
            continue
        p = model.p_solve(twin.ratings, sks, rating)
        hits = [weak_rank[s] for s in sks if s in weak_rank]
        candidates.append(
            {
                "problem_id": key,
                "name": str(prob.get("name", key)),
                "rating": int(rating),
                "p_solve": round(p, 3),
                "micro_skills": sks,
                "_weak": min(hits) if hits else 99,
                "_dist": abs(p - mid),
                "_order": order,  # problemset is newest first
            }
        )

    def pick(pool: list[dict], picked: list[dict]) -> None:
        per_skill: dict[str, int] = {}
        for c in picked:
            per_skill[c["micro_skills"][0]] = per_skill.get(c["micro_skills"][0], 0) + 1
        ids = {c["problem_id"] for c in picked}
        for c in pool:
            if len(picked) >= n:
                return
            main = c["micro_skills"][0]
            if c["problem_id"] in ids or per_skill.get(main, 0) >= MAX_PER_SKILL:
                continue
            picked.append(c)
            ids.add(c["problem_id"])
            per_skill[main] = per_skill.get(main, 0) + 1

    lo, hi = LEARNING_ZONE
    in_zone = sorted(
        (c for c in candidates if lo <= c["p_solve"] <= hi),
        key=lambda c: (c["_weak"], c["_dist"], c["_order"]),
    )
    picked: list[dict] = []
    pick(in_zone, picked)
    if len(picked) < n:  # few candidates: take the closest to the zone
        rest = sorted(candidates, key=lambda c: (c["_dist"], c["_weak"], c["_order"]))
        pick(rest, picked)
    return [{k: v for k, v in c.items() if not k.startswith("_")} for c in picked]


def twin_payload(handle: str) -> dict:
    twin = get_twin(handle)
    note = None
    recommended: list[dict] = []
    try:
        ps, _ = cf_client.problemset()
        recommended = recommend(twin, ps.get("problems", []))
    except cf_client.CFError:
        note = "Codeforces problemset is unavailable right now, so there are no recommendations yet."

    n_attempted = len(twin.attempted)
    low_data = n_attempted < LOW_DATA_ATTEMPTS
    if n_attempted == 0:
        note = "No rated Codeforces submissions yet, so every skill starts at 1200. Solve a few problems and come back."
    elif low_data and note is None:
        note = f"Only {n_attempted} rated problems attempted so far, so these ratings are rough."

    return {
        "handle": twin.handle,
        "skills": {s: round(r, 1) for s, r in twin.ratings.items()},
        "weakest": twin.weakest,
        "recommended": recommended,
        # Additive extras (not in the core contract, safe to ignore):
        "skill_info": skills.skill_info(),
        "attempts": twin.counts,
        "stats": {
            "submissions": twin.submissions,
            "attempted": n_attempted,
            "solved": len(twin.solved),
            "low_data": low_data,
            "source": twin.source,
        },
        "note": note,
    }


def _lookup_problem(problem_id: str) -> tuple[int, list[str]]:
    local = skills.local_problem(problem_id)
    if local:
        sks = [s for s in local.get("micro_skills", []) if s in skills.taxonomy()]
        return int(local["rating"]), sks
    pid = problem_id.upper()
    try:
        ps, _ = cf_client.problemset()
    except cf_client.CFError as e:
        raise ProblemNotFound(f"Problem {problem_id} could not be looked up right now.") from e
    for prob in ps.get("problems", []):
        if model.problem_key(prob) == pid:
            if not prob.get("rating"):
                raise ProblemNotFound(f"Problem {problem_id} has no difficulty rating yet.")
            return int(prob["rating"]), skills.skills_for(pid, prob.get("tags") or ())
    raise ProblemNotFound(f"Problem {problem_id} was not found.")


def predict(handle: str, problem_id: str) -> float:
    twin = get_twin(handle)
    rating, sks = _lookup_problem(problem_id)
    if not sks:  # unknown skills: use the user's overall level
        return round(model.expected(average_skill(twin), rating), 3)
    return round(model.p_solve(twin.ratings, sks, rating), 3)


def genome_payload(handle: str) -> dict:
    subs, source = cf_client.user_status(handle)
    canonical = handle
    for s in subs:
        members = (s.get("author") or {}).get("members") or []
        if members and members[0].get("handle"):
            canonical = members[0]["handle"]
            break
    out = genome.build_genome(subs, skills.skills_for)
    return {"handle": canonical, "source": source, **out}


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()

"""Micro-skill taxonomy and problem → micro-skill tags.

Reads /data/taxonomy.json and /data/problem_skills.json. A problem with no entry
falls back to mapping its Codeforces tags through each skill's `cf_tags`.
If the data files are missing, a small built-in taxonomy is used.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Iterable

from .paths import DATA_DIR, DEMO_DIR


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    parent: str
    cf_tags: tuple[str, ...] = field(default_factory=tuple)


PLACEHOLDER_TAXONOMY: list[dict[str, Any]] = [
    {"id": "sk_dp_state_prev", "name": "DP: choosing state when the transition depends on the previous element", "parent": "dp", "cf_tags": ["dp"]},
    {"id": "sk_dp_knapsack", "name": "DP: knapsack-style capacity states", "parent": "dp", "cf_tags": ["dp"]},
    {"id": "sk_greedy_exchange", "name": "Greedy: justifying a choice with an exchange argument", "parent": "greedy", "cf_tags": ["greedy"]},
    {"id": "sk_greedy_sort_key", "name": "Greedy: picking the right sort key", "parent": "greedy", "cf_tags": ["sortings"]},
    {"id": "sk_two_pointers_monotonic", "name": "Two pointers: monotonic window", "parent": "two pointers", "cf_tags": ["two pointers"]},
    {"id": "sk_bs_on_answer", "name": "Binary search on the answer", "parent": "binary search", "cf_tags": ["binary search", "ternary search"]},
    {"id": "sk_math_overflow", "name": "Math: overflow-safe arithmetic (64-bit)", "parent": "math", "cf_tags": ["math"]},
    {"id": "sk_math_modular", "name": "Math: modular arithmetic", "parent": "math", "cf_tags": ["number theory", "combinatorics"]},
    {"id": "sk_impl_edge_cases", "name": "Implementation: edge cases (n = 1, empty, equal values)", "parent": "implementation", "cf_tags": ["implementation", "brute force"]},
    {"id": "sk_impl_multitest_reset", "name": "Implementation: resetting state between testcases", "parent": "implementation", "cf_tags": ["implementation"]},
    {"id": "sk_graph_bfs_grid", "name": "Graphs: BFS shortest path", "parent": "graphs", "cf_tags": ["graphs", "shortest paths", "dfs and similar"]},
    {"id": "sk_graph_dsu", "name": "Graphs: DSU for connectivity", "parent": "graphs", "cf_tags": ["dsu", "trees"]},
    {"id": "sk_prefix_sums", "name": "Prefix sums and difference arrays", "parent": "prefix sums", "cf_tags": ["data structures"]},
    {"id": "sk_constructive_pattern", "name": "Constructive: find the pattern from small cases", "parent": "constructive", "cf_tags": ["constructive algorithms"]},
]


def _read_json(path) -> Any:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _parse_taxonomy(raw: Any) -> list[Skill]:
    # Accepts a list of skills, {"skills": [...]}, or {skill_id: {...}}.
    if isinstance(raw, dict) and isinstance(raw.get("skills"), list):
        raw = raw["skills"]
    if isinstance(raw, dict):
        raw = [{"id": k, **v} for k, v in raw.items() if isinstance(v, dict)]
    out: list[Skill] = []
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            sid = str(item["id"])
            out.append(
                Skill(
                    id=sid,
                    name=str(item.get("name") or item.get("description") or sid),
                    parent=str(item.get("parent") or item.get("tag") or "other"),
                    cf_tags=tuple(str(t).lower() for t in item.get("cf_tags", []) or []),
                )
            )
    return out


@lru_cache(maxsize=1)
def taxonomy() -> dict[str, Skill]:
    skills = _parse_taxonomy(_read_json(DATA_DIR / "taxonomy.json"))
    if not skills:
        skills = _parse_taxonomy(PLACEHOLDER_TAXONOMY)
    return {s.id: s for s in skills}


@lru_cache(maxsize=1)
def _tag_index() -> dict[str, list[str]]:
    index: dict[str, list[str]] = {}
    for s in taxonomy().values():
        for t in s.cf_tags:
            index.setdefault(t, []).append(s.id)
    return index


@lru_cache(maxsize=1)
def problem_skills() -> dict[str, list[str]]:
    """problem_id → micro-skill ids, from /data/problem_skills.json."""
    raw = _read_json(DATA_DIR / "problem_skills.json")
    if isinstance(raw, dict) and isinstance(raw.get("problems"), list):
        raw = raw["problems"]
    known = taxonomy()
    out: dict[str, list[str]] = {}
    items: Iterable[tuple[str, Any]] = []
    if isinstance(raw, list):  # list of tagging records
        items = [(str(r.get("problem_id", "")), r.get("micro_skills")) for r in raw if isinstance(r, dict)]
    elif isinstance(raw, dict):  # {problem_id: [skills]} or {problem_id: record}
        items = [(k, v.get("micro_skills") if isinstance(v, dict) else v) for k, v in raw.items()]
    for pid, sks in items:
        if pid and isinstance(sks, list):
            valid = [str(s) for s in sks if str(s) in known]
            if valid:
                out[pid.upper()] = valid
    return out


def skills_for(problem_id: str, cf_tags: Iterable[str] = ()) -> list[str]:
    """Micro-skills of a problem: explicit tags first, then the CF-tag fallback."""
    explicit = problem_skills().get(problem_id.upper())
    if explicit:
        return explicit
    seen: dict[str, None] = {}
    index = _tag_index()
    for t in cf_tags:
        for sid in index.get(str(t).lower(), []):
            seen[sid] = None
    return list(seen)


def skill_info() -> dict[str, dict[str, str]]:
    return {s.id: {"name": s.name, "parent": s.parent} for s in taxonomy().values()}


def local_problem(problem_id: str) -> dict | None:
    """meta.json of a demo or Mutator-generated problem, if one exists."""
    if not problem_id.replace("_", "").replace("-", "").isalnum():
        return None
    for sub in ("problems", "generated"):
        meta = _read_json(DEMO_DIR / sub / problem_id / "meta.json")
        if isinstance(meta, dict) and meta.get("rating"):
            return meta
    return None


def reload() -> None:
    """Forget cached data files (e.g. after the tagging script runs)."""
    taxonomy.cache_clear()
    _tag_index.cache_clear()
    problem_skills.cache_clear()

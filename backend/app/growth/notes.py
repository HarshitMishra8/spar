"""Feature 3: Auto Notes.
POST /notes/draft          {handle, problem_id, statement, final_code, redteam_findings?}
PUT  /notes/{note_id}      {handle, title?, key_observation?, mistake_fixed?, complexity?, skills?, revise_question?}
GET  /notes/{handle}?skill=&q=
Notes never contain code. Skills are always valid taxonomy ids.
"""
import json, os, re, time, uuid
from functools import lru_cache
from pathlib import Path
from typing import Any, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import store
from .llm_compat import call_json

router = APIRouter()
FIELDS = ["title", "key_observation", "mistake_fixed", "complexity", "revise_question"]
MAXLEN = {"title": 120, "key_observation": 300, "mistake_fixed": 300, "complexity": 80, "revise_question": 300}


@lru_cache(maxsize=1)
def taxonomy() -> dict:
    p = Path(os.environ.get("SPAR_TAXONOMY") or Path(__file__).resolve().parents[3] / "data" / "taxonomy.json")
    try:
        return {s["id"]: s for s in json.loads(p.read_text(encoding="utf-8"))["skills"]}
    except Exception:
        return {}


def clean_text(x: Any, field: str) -> str:
    t = re.sub(r"```.*?```", "", str(x or ""), flags=re.S)
    t = t.replace("`", "").strip()
    return t[:MAXLEN[field]]


def clean_skills(skills) -> List[str]:
    tax = taxonomy()
    out = [s for s in (skills or []) if isinstance(s, str) and (s in tax or not tax)]
    return list(dict.fromkeys(out))[:3]


def findings_text(rf: Any) -> str:
    if not rf:
        return ""
    if isinstance(rf, str):
        return rf
    if isinstance(rf, dict) and "assumptions" in rf:
        return "; ".join(a.get("description", "") for a in rf["assumptions"] if isinstance(a, dict))
    if isinstance(rf, list):
        return "; ".join(a.get("description", str(a)) if isinstance(a, dict) else str(a) for a in rf)
    return str(rf)


# ---------- fallback draft (used when the LLM is unavailable) ----------
def guess_complexity(code: str) -> str:
    depth, best = 0, 0
    for l in code.splitlines():
        if re.search(r"\b(for|while)\s*\(", l):
            depth += 1
            best = max(best, depth)
        depth = max(0, depth - l.count("}") ) if l.strip().startswith("}") else depth
    if best >= 2:
        return "O(n^2) time (nested loops)"
    if re.search(r"\bsort\s*\(|priority_queue|set<|map<", code):
        return "O(n log n) time"
    return "O(n) time"


def guess_skills(code: str, statement: str) -> List[str]:
    rules = [(r"\bdp\s*\[|dp\(", "sk_dp_state_prev"), (r"\bsort\s*\(", "sk_sort_then_scan"),
             (r"prefix|\bpre\s*\[|\bps\s*\[", "sk_prefix_1d"), (r"queue<|bfs", "sk_graph_bfs"),
             (r"lower_bound|upper_bound|\bmid\b", "sk_bs_boundaries"), (r"__gcd|gcd\(", "sk_nt_gcd_lcm"),
             (r"\bmap<|unordered_map", "sk_ds_map_set"), (r"long long", "sk_math_overflow")]
    return clean_skills([sid for pat, sid in rules if re.search(pat, code)])[:2]


def fallback_draft(body, rf_text: str) -> dict:
    first = next((l.strip("# ").strip() for l in body.statement.splitlines() if l.strip()), body.problem_id or "Problem")
    return {"title": first[:100] or "Problem note",
            "key_observation": "(Edit me) Write the one insight that made this problem solvable.",
            "mistake_fixed": (rf_text.split(";")[0].strip() if rf_text else "none recorded"),
            "complexity": guess_complexity(body.final_code),
            "skills": guess_skills(body.final_code, body.statement),
            "revise_question": "(Edit me) In one sentence, why does your approach work, and what input breaks the naive one?"}


class DraftIn(BaseModel):
    handle: str
    problem_id: str = ""
    statement: str = ""
    final_code: str = ""
    redteam_findings: Any = None


@router.post("/notes/draft")
def draft(body: DraftIn):
    rf = findings_text(body.redteam_findings)
    source = "llm"
    try:
        raw = call_json("notes", {"statement": body.statement, "final_code": body.final_code,
                                  "redteam_findings": rf or "none"})
        if not raw.get("key_observation"):
            raise ValueError("empty")
    except Exception:
        raw, source = fallback_draft(body, rf), "fallback"
    now = time.time()
    note = {f: clean_text(raw.get(f), f) for f in FIELDS}
    note.update({"skills": clean_skills(raw.get("skills")), "problem_id": body.problem_id,
                 "source": source, "created": now, "updated": now})

    def put(d):
        for old in d["notes"]:  # one note per problem: redraft replaces it
            if body.problem_id and old.get("problem_id") == body.problem_id:
                note["id"], note["created"] = old["id"], old.get("created", now)
                old.clear(); old.update(note)
                return
        note["id"] = uuid.uuid4().hex[:8]
        d["notes"].append(note)
    try:
        store.update(body.handle, put)
    except ValueError:
        raise HTTPException(400, "invalid handle")
    return note


class EditIn(BaseModel):
    handle: str
    title: Optional[str] = None
    key_observation: Optional[str] = None
    mistake_fixed: Optional[str] = None
    complexity: Optional[str] = None
    revise_question: Optional[str] = None
    skills: Optional[List[str]] = None


@router.put("/notes/{note_id}")
def edit(note_id: str, body: EditIn):
    result = {}

    def put(d):
        for n in d["notes"]:
            if n["id"] == note_id:
                for f in FIELDS:
                    v = getattr(body, f)
                    if v is not None:
                        n[f] = clean_text(v, f)
                if body.skills is not None:
                    n["skills"] = clean_skills(body.skills)
                n["updated"], n["source"] = time.time(), "edited"
                result.update(n)
                return
    try:
        store.update(body.handle, put)
    except ValueError:
        raise HTTPException(400, "invalid handle")
    if not result:
        raise HTTPException(404, "note not found")
    return result


@router.get("/notes/{handle}")
def list_notes(handle: str, skill: str = "", q: str = ""):
    try:
        notes = store.load(handle)["notes"]
    except ValueError:
        raise HTTPException(400, "invalid handle")
    if skill:
        tax = taxonomy()
        ok = {s for s, v in tax.items() if s == skill or v.get("parent", "").lower() == skill.lower()} or {skill}
        notes = [n for n in notes if ok & set(n.get("skills", []))]
    if q:
        ql = q.lower()
        notes = [n for n in notes if any(ql in str(n.get(f, "")).lower() for f in FIELDS)]
    notes = sorted(notes, key=lambda n: n.get("updated", 0), reverse=True)
    return {"handle": handle, "count": len(notes), "notes": notes}

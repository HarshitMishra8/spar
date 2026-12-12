"""Company page backend.  GET /company/insights
Reads data/seed_company.json (synthetic cohort) and enriches it with skill names + parent groups.
The response always carries synthetic=true and a visible label, so the UI can show it.
"""
import json, os
from collections import defaultdict
from pathlib import Path
from fastapi import APIRouter, HTTPException

from .notes import taxonomy

router = APIRouter()


def _seed_path() -> Path:
    env = os.environ.get("SPAR_COMPANY_SEED")
    return Path(env) if env else Path(__file__).resolve().parents[3] / "data" / "seed_company.json"


@router.get("/company/insights")
def insights():
    try:
        raw = json.loads(_seed_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        raise HTTPException(500, "seed_company.json missing or invalid")
    tax = taxonomy()

    def info(sid):
        s = tax.get(sid, {})
        return {"skill_name": s.get("name", sid), "parent": s.get("parent", "other")}

    skills = sorted(({**s, **info(s["skill_id"])} for s in raw.get("skills", [])),
                    key=lambda s: s["fail_rate"], reverse=True)
    groups = defaultdict(list)
    for s in skills:
        groups[s["parent"]].append(s["fail_rate"])
    heatmap = sorted(({"parent": p, "avg_fail_rate": round(sum(v) / len(v), 2), "skills": len(v)}
                      for p, v in groups.items()), key=lambda g: g["avg_fail_rate"], reverse=True)
    return {"cohort": raw.get("cohort", "Sample cohort (synthetic)"), "label": "Sample cohort (synthetic data)",
            "synthetic": True, "students": raw.get("students", 0), "skills": skills, "heatmap": heatmap,
            "patterns": sorted(raw.get("patterns", []), key=lambda p: p["share"], reverse=True),
            "suggested_twists": [{**t, **info(t["skill_id"])} for t in raw.get("suggested_twists", [])]}
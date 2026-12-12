"""Feature 4: spaced-repetition revision queue + weekly report.
GET  /revise/{handle}/today            -> "today's 10 minutes": <=2 quizzes, 1 note, 1 problem
POST /revise/{handle}/review           {item_id, grade: again|hard|good|easy | 0-3}
GET  /report/{handle}/weekly           -> summary, improved, still_weak, plan (+stats)
Items live in the user's file under "reviews". Simplified SM-2.
"""
import json, os, re, time, urllib.request
from collections import Counter
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Union

from . import store
from .llm_compat import call_json
from .notes import taxonomy

router = APIRouter()
DAY = 86400
GRADES = {"again": 0, "hard": 1, "good": 2, "easy": 3}
QUIZ_SUFFIXES = (":spot_the_bug", ":edge_case", ":trick_recall")
# genome category -> taxonomy skill (None = no clear skill)
CAT_SKILL = {"reset_multitest": "sk_impl_multitest_reset", "overflow": "sk_math_overflow",
             "off_by_one": "sk_impl_indexing", "boundary": "sk_impl_indexing",
             "wrong_greedy": "sk_greedy_vs_dp"}


def _now() -> float:
    return time.time()


# ---------------- SM-2 (simplified) ----------------
def parse_grade(g) -> int:
    if isinstance(g, int) and 0 <= g <= 3:
        return g
    if isinstance(g, str) and g.strip().lower() in GRADES:
        return GRADES[g.strip().lower()]
    raise ValueError("grade must be again/hard/good/easy or 0-3")


def apply_grade(item: dict, g: int, now: float) -> dict:
    ease, reps, ivl = item["ease"], item["reps"], item["interval_days"]
    if g == 0:
        reps, ivl, ease = 0, 1, ease - 0.2
    elif g == 1:
        ivl, ease, reps = max(1, round(ivl * 1.2)), ease - 0.15, reps + 1
    elif g == 2:
        ivl = 1 if reps == 0 else 3 if reps == 1 else max(ivl + 1, round(ivl * ease))
        reps += 1
    else:
        ivl = 3 if reps == 0 else max(ivl + 1, round(ivl * ease * 1.3))
        ease, reps = ease + 0.15, reps + 1
    item.update({"ease": round(max(1.3, min(3.0, ease)), 2), "reps": reps, "interval_days": ivl,
                 "due": now + ivl * DAY, "last_review": now})
    item.setdefault("history", []).append({"ts": now, "grade": g})
    return item


def new_item(item_id, kind, title, skills, now):
    return {"id": item_id, "kind": kind, "title": title, "skills": [s for s in skills if s], "ease": 2.5,
            "interval_days": 0, "reps": 0, "due": now, "last_review": None, "history": []}


def sync_items(d: dict, now: float) -> None:
    """Create queue items for every note, quiz question and failed problem that has none yet."""
    have = {i["id"] for i in d["reviews"]}

    def add(*args):
        if args[0] not in have:
            d["reviews"].append(new_item(*args, now))
            have.add(args[0])
    for n in d["notes"]:
        add(f"note:{n['id']}", "note", n.get("title", "Note"), n.get("skills", []))
        if n.get("key_observation"):
            add(f"note:{n['id']}:trick_recall", "quiz", f"Recall: {n.get('title', '')}", n.get("skills", []))
    for r in d["genome"]:
        sk = [CAT_SKILL.get(r["category"])]
        add(f"genome:{r['id']}:spot_the_bug", "quiz", f"Your old bug ({r['category']}) in {r.get('problem_id', '')}", sk)
        if r.get("problem_id"):
            add(f"problem:{r['problem_id']}", "problem", f"Re-solve {r['problem_id']}", sk)


# ---------------- weakest skills (Twin if available) ----------------
def weakest_skills(handle: str, d: dict) -> list:
    base = os.environ.get("SPAR_API_BASE", "http://127.0.0.1:8000")
    if base:
        try:
            with urllib.request.urlopen(f"{base}/twin/{handle}", timeout=0.4) as r:
                w = json.loads(r.read()).get("weakest") or []
            ids = [x if isinstance(x, str) else (x.get("skill_id") or x.get("id") or x.get("skill")) for x in w]
            ids = [i for i in ids if i]
            if ids:
                return ids
        except Exception:
            pass
    score = Counter()
    for r in d["genome"]:
        if CAT_SKILL.get(r["category"]):
            score[CAT_SKILL[r["category"]]] += 1
    for it in d["reviews"]:
        bad = sum(1 for h in it.get("history", []) if h["grade"] <= 1)
        for s in it["skills"]:
            score[s] += bad
    return [s for s, _ in score.most_common()]


def _weak_score(item, weakest):
    return max([len(weakest) - weakest.index(s) for s in item["skills"] if s in weakest] or [0])


def _enrich(item, d):
    out = {k: item[k] for k in ("id", "kind", "title", "skills", "due", "interval_days", "reps")}
    if item["kind"] == "note":
        n = next((x for x in d["notes"] if f"note:{x['id']}" == item["id"]), {})
        out.update(prompt=n.get("revise_question", ""), answer=n.get("key_observation", ""))
    elif item["kind"] == "quiz":
        out["question_id"] = item["id"]
    else:
        out["problem_id"] = item["id"].split(":", 1)[1]
        out["prompt"] = "Solve it again from scratch, without looking at your old code."
    return out


# ---------------- endpoints ----------------
def _load(handle):
    try:
        return store.load(handle)
    except ValueError:
        raise HTTPException(400, "invalid handle")


@router.get("/revise/{handle}/today")
def today(handle: str):
    now = _now()
    result = {}

    def work(d):
        sync_items(d, now)
        weakest = weakest_skills(handle, d)
        due = [i for i in d["reviews"] if i["due"] <= now]
        due.sort(key=lambda i: (-_weak_score(i, weakest), i["due"]))
        picked = [i for i in due if i["kind"] == "quiz"][:2] + [i for i in due if i["kind"] == "note"][:1] \
            + [i for i in due if i["kind"] == "problem"][:1]
        result.update(items=[_enrich(i, d) for i in picked], due_total=len(due), weakest=weakest[:5])
    try:
        store.update(handle, work)
    except ValueError:
        raise HTTPException(400, "invalid handle")
    return {"handle": handle, "minutes": 10, **result}


class ReviewIn(BaseModel):
    item_id: str
    grade: Union[str, int]


@router.post("/revise/{handle}/review")
def review(handle: str, body: ReviewIn):
    try:
        g = parse_grade(body.grade)
    except ValueError as e:
        raise HTTPException(400, str(e))
    now, out = _now(), {}

    def work(d):
        item = next((i for i in d["reviews"] if i["id"] == body.item_id), None)
        if item is None:  # e.g. a quiz question answered in the quiz page
            iid = body.item_id
            if iid.endswith(QUIZ_SUFFIXES) or iid.startswith("demo:"):
                item = new_item(iid, "quiz", "Quiz question", [], now)
            elif iid.startswith("problem:"):
                item = new_item(iid, "problem", f"Re-solve {iid.split(':', 1)[1]}", [], now)
            else:
                return
            d["reviews"].append(item)
        apply_grade(item, g, now)
        out.update(item)
    try:
        store.update(handle, work)
    except ValueError:
        raise HTTPException(400, "invalid handle")
    if not out:
        raise HTTPException(404, "unknown item_id")
    return {k: out[k] for k in ("id", "kind", "ease", "interval_days", "reps", "due")}


# ---------------- weekly report ----------------
def _skill_name(sid):
    return taxonomy().get(sid, {}).get("name", sid)


def build_facts(d: dict, now: float) -> dict:
    wk, prev = now - 7 * DAY, now - 14 * DAY
    this_c = Counter(r["category"] for r in d["genome"] if r["ts"] >= wk)
    prev_c = Counter(r["category"] for r in d["genome"] if prev <= r["ts"] < wk)
    revs = [(i, h) for i in d["reviews"] for h in i.get("history", []) if h["ts"] >= wk]
    good = sum(1 for _, h in revs if h["grade"] >= 2)
    by_skill = {}
    for i, h in revs:
        for s in i["skills"]:
            by_skill.setdefault(s, []).append(h["grade"])
    improved, weak = [], []
    for cat in prev_c:
        if this_c.get(cat, 0) < prev_c[cat]:
            improved.append(f"{cat}: {prev_c[cat]} mistake(s) the week before, {this_c.get(cat, 0)} this week")
    for s, gr in by_skill.items():
        if len(gr) >= 2 and min(gr) >= 2:
            improved.append(f"{_skill_name(s)}: reviewed {len(gr)} times and remembered every time")
        if 0 in gr:
            weak.append(f"{_skill_name(s)}: you forgot it in revision this week")
    for cat, k in this_c.most_common():
        if k >= 2 or prev_c.get(cat, 0) >= 1 and k >= 1:
            weak.append(f"{cat}: {k} mistake(s) this week, a repeat pattern")
    if not weak and d["genome"]:
        cat, k = Counter(r["category"] for r in d["genome"]).most_common(1)[0]
        weak.append(f"{cat}: your most frequent mistake overall ({k} times)")
    top_cat = (this_c or Counter(r["category"] for r in d["genome"])).most_common(1)
    return {"reviews_done": len(revs), "remembered_pct": round(100 * good / len(revs)) if revs else None,
            "new_mistakes": sum(this_c.values()), "notes_written": sum(1 for n in d["notes"] if n.get("created", 0) >= wk),
            "improved": improved[:4], "still_weak": weak[:4], "top_category": top_cat[0][0] if top_cat else None}


def fallback_summary(f: dict) -> str:
    s = f"This week you did {f['reviews_done']} revision items"
    s += f" ({f['remembered_pct']}% remembered)" if f["remembered_pct"] is not None else ""
    s += f", logged {f['new_mistakes']} new mistake(s) and wrote {f['notes_written']} note(s)."
    if f["improved"]:
        s += f" Better: {f['improved'][0]}."
    if f["still_weak"]:
        s += f" Still weak: {f['still_weak'][0]}."
    return s


def build_plan(d: dict, f: dict, now: float) -> list:
    due = sum(1 for i in d["reviews"] if i["due"] <= now)
    plan = [f"Finish today's revision queue (about 10 minutes, {due} item(s) waiting)." if due
            else "Re-read one old note and answer its revise question before opening the answer."]
    cat = f["top_category"]
    rec = next((r for r in reversed(d["genome"]) if r["category"] == cat), None)
    if cat and rec:
        plan.append(f"Re-solve {rec.get('problem_id') or 'your last failed problem'} and run the precheck for '{cat}' before submitting.")
    else:
        plan.append("Solve one new problem and run the Red Team before you submit.")
    sk = CAT_SKILL.get(cat)
    plan.append(f"Take a 5-question Spot-the-Bug quiz focused on {_skill_name(sk)}." if sk
                else "Take a 5-question Spot-the-Bug quiz and note every question you miss.")
    return plan


@router.get("/report/{handle}/weekly")
def weekly(handle: str):
    d, now = _load(handle), _now()
    f = build_facts(d, now)
    try:
        s = re.sub(r"```.*?```", "", str(call_json("report", {"facts": json.dumps(f)}).get("summary", "")), flags=re.S).strip()[:500]
        if len(s) < 20:
            raise ValueError
    except Exception:
        s = fallback_summary(f)
    return {"handle": handle, "summary": s, "improved": f["improved"], "still_weak": f["still_weak"],
            "plan": build_plan(d, f, now),
            "stats": {k: f[k] for k in ("reviews_done", "remembered_pct", "new_mistakes", "notes_written")}}
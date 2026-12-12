"""Feature 1: Spot-the-Bug Quiz.  GET /quiz/{handle}?n=5&seed=0

Rule: the CORRECT answer always comes from data (the `// BUG:` comment / bugs.json / genome record /
user's note). The LLM only writes the explanation. Explanations never contain corrected code.
"""
import hashlib, json, os, random, re
from pathlib import Path
from fastapi import APIRouter, HTTPException

from . import store
from .llm_compat import call_json

router = APIRouter()

CATEGORY_LABELS = {
    "boundary": "Boundary / edge-case handling (e.g. n = 1)",
    "overflow": "Integer overflow",
    "reset_multitest": "State not reset between testcases",
    "off_by_one": "Off-by-one in a loop or index",
    "wrong_greedy": "Greedy choice that is not always optimal",
    "complexity": "Too slow for maximum input",
    "uninitialized": "Variable used before it is initialised",
    "io_format": "Input parsing / output format mistake",
    "other": "Misread requirement / wrong recurrence",
}


def demo_dir() -> Path:
    env = os.environ.get("SPAR_DEMO_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[3] / "demo" / "problems"


# ---------- helpers ----------
def _rng(key: str) -> random.Random:
    return random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:12], 16))


def split_bug_header(src: str):
    """Return (bug_description or None, code without the // BUG: comment)."""
    desc, out = None, []
    for line in src.splitlines():
        m = re.match(r"\s*//\s*BUG:\s*(.*)", line)
        if m and desc is None:
            desc = m.group(1).strip()
            continue
        out.append(line)
    return desc, "\n".join(out).strip("\n") + "\n"


def numbered(code: str) -> str:
    return "\n".join(f"{i:>3}| {l}" for i, l in enumerate(code.rstrip("\n").splitlines(), 1))


def sanitize_explanation(text: str, fallback: str) -> str:
    """Never show code in explanations."""
    text = re.sub(r"```.*?```", "", text or "", flags=re.S).strip()
    text = re.sub(r"`[^`]*`", lambda m: m.group(0).strip("`"), text)
    return text if len(text) >= 15 else fallback


def explain(qid: str, qtype: str, code: str, desc: str, line) -> str:
    cache = store.load_cache("quiz")
    if qid in cache:
        return cache[qid]
    fallback = f"The mistake: {desc}. It makes the program print a wrong answer on inputs that hit this case."
    try:
        res = call_json("quiz", {"code_with_line_numbers": numbered(code), "bug_description": desc,
                                 "bug_line": line if line else "unknown", "question_type": qtype})
        text = sanitize_explanation(str(res.get("explanation", "")), fallback)
    except Exception:
        text = fallback
    cache[qid] = text
    store.save_cache("quiz", cache)
    return text


def category_options(correct: str, qid: str):
    others = [c for c in CATEGORY_LABELS if c != correct]
    r = _rng(qid)
    picks = r.sample(others, 3) + [correct]
    r.shuffle(picks)
    return [CATEGORY_LABELS[c] for c in picks], picks.index(correct)


def one_line(inp: str) -> str:
    return " | ".join(inp.strip().splitlines())


# ---------- question builders ----------
def demo_questions():
    qs = []
    root = demo_dir()
    if not root.exists():
        return qs
    for pdir in sorted(p for p in root.iterdir() if p.is_dir()):
        bugs = store._read(pdir / "bugs.json", {})
        meta = store._read(pdir / "meta.json", {})
        title = meta.get("title", pdir.name)
        for f in sorted(list(pdir.glob("buggy_*.cpp")) + list(pdir.glob("wrong_*.cpp"))):
            desc, code = split_bug_header(f.read_text(encoding="utf-8"))
            info = bugs.get(f.name)
            if not desc or not info:
                continue
            base = f"demo:{pdir.name}:{f.name}"
            opts, ans = category_options(info["category"], base + ":spot")
            qs.append({"id": base + ":spot_the_bug", "type": "spot_the_bug", "source": "demo",
                       "problem": title, "code": numbered(code),
                       "question": f"This solution to '{title}' passes the samples but fails some tests. What kind of bug is it?",
                       "options": opts, "answer_index": ans,
                       "explanation": explain(base + ":spot", "spot_the_bug", code, desc, None)})
            fail = one_line(info["failing_input"])
            opts = [fail] + [one_line(p) for p in info["passing_inputs"]]
            order = list(range(4)); _rng(base + ":edge").shuffle(order)
            qs.append({"id": base + ":edge_case", "type": "edge_case", "source": "demo",
                       "problem": title, "code": numbered(code),
                       "question": "Which of these inputs makes this code print a wrong answer?",
                       "options": [opts[i] for i in order], "answer_index": order.index(0),
                       "explanation": explain(base + ":edge", "edge_case", code, desc, None)})
    return qs


def genome_questions(user: dict):
    qs = []
    for i, rec in enumerate(reversed(user.get("genome", []))):
        cat, code = rec.get("category"), rec.get("wrong_code")
        if cat not in CATEGORY_LABELS or not code:
            continue
        rid = rec.get("id", f"g{i}")
        base = f"genome:{rid}"
        opts, ans = category_options(cat, base)
        qs.append({"id": base + ":spot_the_bug", "type": "spot_the_bug", "source": "genome",
                   "problem": rec.get("problem_id", ""), "code": numbered(code),
                   "question": "This is YOUR old wrong-answer code. What kind of bug did it have?",
                   "options": opts, "answer_index": ans,
                   "explanation": explain(base, "spot_the_bug", code, rec.get("description", CATEGORY_LABELS[cat]),
                                          rec.get("line"))})
    return qs


FALLBACK_DISTRACTORS = [
    "Sort everything first and the answer is always the first element.",
    "Brute-force all subsets; the constraints are small enough.",
    "Use a hash map for every query regardless of structure.",
    "Binary search on the answer, the predicate is always monotone.",
]


def recall_questions(user: dict):
    notes = [n for n in user.get("notes", []) if n.get("key_observation")]
    qs = []
    for n in reversed(notes):
        nid = n.get("id", n.get("title", "n"))
        correct = n["key_observation"]
        wrong = [m["key_observation"] for m in notes if m is not n and m["key_observation"] != correct]
        wrong = (wrong + FALLBACK_DISTRACTORS)[:3]
        opts = [correct] + wrong
        order = list(range(4)); _rng(f"note:{nid}").shuffle(order)
        qs.append({"id": f"note:{nid}:trick_recall", "type": "trick_recall", "source": "notes",
                   "problem": n.get("title", ""),
                   "question": f"What was the key observation in '{n.get('title', 'this problem')}'?",
                   "options": [opts[i] for i in order], "answer_index": order.index(0),
                   "explanation": f"Your own note said: {correct}"})
    return qs


# ---------- endpoint ----------
@router.get("/quiz/{handle}")
def get_quiz(handle: str, n: int = 5, seed: int = 0, ids: str = ""):
    try:
        user = store.load(handle)
    except ValueError:
        raise HTTPException(400, "invalid handle")
    n = max(1, min(n, 20))
    mine = genome_questions(user)
    recall = recall_questions(user)
    demo = demo_questions()
    random.Random(seed).shuffle(demo)
    pool = []
    # order: user's own bugs first, then their notes, then demo bugs (alternate so types mix)
    pool.extend(mine); pool.extend(recall); pool.extend(demo)
    if ids:  # specific questions (used by the revision queue)
        want = [i for i in ids.split(",") if i]
        by_id = {q["id"]: q for q in pool}
        picked = [by_id[i] for i in want if i in by_id][:20]
    else:
        picked = pool[:n]
    return {"handle": handle, "count": len(picked),
            "sources": {"genome": len(mine), "notes": len(recall), "demo": len(demo)},
            "questions": picked}
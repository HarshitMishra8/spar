"""Feature 2: Bug Genome + personal precheck.

POST /genome/record     {handle, problem_id, statement, wrong_code, ac_code}  -> classify the WA->AC fix
GET  /genome/{handle}   -> counts, 5 most recent, top_warning
POST /genome/precheck   {handle, code, constraints?}  -> deterministic lint using the user's own history (NO LLM)
"""
import difflib, re, time, uuid
from collections import Counter
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import store
from .llm_compat import call_json

router = APIRouter()

CATEGORIES = ["boundary", "overflow", "reset_multitest", "off_by_one", "wrong_greedy",
              "complexity", "uninitialized", "io_format", "other"]
PHRASES = {
    "reset_multitest": "forgot to reset state between testcases",
    "overflow": "overflowed an int",
    "off_by_one": "made an off-by-one error",
    "boundary": "missed an edge case (like n = 1)",
    "wrong_greedy": "used a greedy that was not always optimal",
    "complexity": "wrote a solution that was too slow",
    "uninitialized": "used a variable before initialising it",
    "io_format": "got the input/output format wrong",
    "other": "made a different kind of mistake",
}


# ---------------- classification ----------------
def make_diff(wrong: str, ac: str) -> str:
    d = difflib.unified_diff(wrong.splitlines(), ac.splitlines(), "wrong", "accepted", lineterm="", n=1)
    return "\n".join(d)[:4000]


def first_changed_line(wrong: str, ac: str) -> int:
    a, b = wrong.splitlines(), ac.splitlines()
    for tag, i1, _, _, _ in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag != "equal":
            return i1 + 1
    return 1


def heuristic_category(diff: str) -> str:
    added = "\n".join(l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++"))
    removed = "\n".join(l[1:] for l in diff.splitlines() if l.startswith("-") and not l.startswith("---"))
    if "long long" in added and "long long" not in removed:
        return "overflow"
    if re.search(r"\.clear\(\)|\.assign\(|memset|\bfill\(", added):
        return "reset_multitest"
    if ("<=" in removed and "<=" not in added) or ("<=" in added and "<=" not in removed) \
            or re.search(r"\bn\s*-\s*1\b", added + removed):
        return "off_by_one"
    if re.search(r"\bn\s*==\s*1\b|\bn\s*<\s*2\b|\bempty\(\)", added):
        return "boundary"
    if re.search(r"=\s*0\s*;|\{\s*\}|\(\s*\w+\s*,\s*0\s*\)", added):
        return "uninitialized"
    return "other"


def classify(statement: str, diff: str, wrong: str, ac: str) -> dict:
    line = first_changed_line(wrong, ac)
    try:
        res = call_json("genome", {"statement": statement, "diff": diff})
        cat = res.get("category")
        if cat not in CATEGORIES:
            raise ValueError("bad category")
        return {"category": cat, "description": str(res.get("description", ""))[:300],
                "line": int(res.get("line") or line)}
    except Exception:
        cat = heuristic_category(diff)
        return {"category": cat, "description": f"Auto-classified from the diff: {PHRASES[cat]}.", "line": line}


class RecordIn(BaseModel):
    handle: str
    problem_id: str = ""
    statement: str = ""
    wrong_code: str
    ac_code: str


@router.post("/genome/record")
def record(body: RecordIn):
    diff = make_diff(body.wrong_code, body.ac_code)
    if not diff:
        raise HTTPException(400, "wrong_code and ac_code are identical")
    c = classify(body.statement, diff, body.wrong_code, body.ac_code)
    rec = {"id": uuid.uuid4().hex[:8], "problem_id": body.problem_id, "category": c["category"],
           "description": c["description"], "line": c["line"], "wrong_code": body.wrong_code,
           "ts": time.time()}
    try:
        store.update(body.handle, lambda d: d["genome"].append(rec))
    except ValueError:
        raise HTTPException(400, "invalid handle")
    return rec


# ---------------- summary ----------------
def summarize(records: list) -> dict:
    counts = Counter(r["category"] for r in records)
    last = records[-10:]
    top_warning = None
    if last:
        cat, k = Counter(r["category"] for r in last).most_common(1)[0]
        if k >= 2:
            top_warning = f"You {PHRASES.get(cat, PHRASES['other'])} in {k} of your last {len(last)} fixes."
    recent = [{k: v for k, v in r.items() if k != "wrong_code"} for r in reversed(records[-5:])]
    return {"counts": {c: counts.get(c, 0) for c in CATEGORIES}, "total": len(records),
            "recent": recent, "top_warning": top_warning}


@router.get("/genome/{handle}")
def get_genome(handle: str):
    try:
        data = store.load(handle)
    except ValueError:
        raise HTTPException(400, "invalid handle")
    return {"handle": handle, **summarize(data["genome"])}


# ---------------- personal precheck (no LLM) ----------------
GROUPS = {"reset_multitest": "reset_multitest", "overflow": "overflow", "off_by_one": "off_by_one",
          "boundary": "off_by_one", "uninitialized": "uninitialized"}
CONTAINER_T = r"(?:vector<[^;()]*>|set<[^;()]*>|multiset<[^;()]*>|map<[^;()]*>|unordered_map<[^;()]*>|deque<[^;()]*>|string)"
SCALAR_T = r"(?:unsigned\s+)?(?:long\s+long|int|bool|char|double)"


def _find_main(lines):
    for i, l in enumerate(lines):
        if re.search(r"\bint\s+main\s*\(", l):
            return i
    return len(lines)


def _globals(lines, main_idx):
    names = []
    for l in lines[:main_idx]:
        m = re.match(rf"^({CONTAINER_T}|{SCALAR_T})\s+([^;]+);\s*(//.*)?$", l)
        if not m or "(" in m.group(2):
            continue
        is_container = bool(re.match(CONTAINER_T, m.group(1)))
        for item in m.group(2).split(","):
            nm = re.match(r"\s*(\w+)\s*(\[|=|$)", item)
            if nm and (is_container or "[" in item):
                names.append(nm.group(1))
    return names


def check_reset(lines):
    out = []
    main_idx = _find_main(lines)
    loop = None
    for i in range(main_idx, len(lines)):
        if re.search(r"while\s*\(\s*\w+\s*--\s*\)|for\s*\([^;]*;[^;]*\b(t|T|tc|tt|testcases|tests)\b[^;]*;", lines[i]):
            loop = i
            break
    if loop is None:
        return out
    body = lines[loop:]
    for nm in _globals(lines, main_idx):
        shadow = any(re.search(rf"\b(?:{CONTAINER_T}|{SCALAR_T})\s+{nm}\b", l) for l in body)
        reset = re.compile(rf"\b{nm}\s*\.\s*(clear|assign)\s*\(|\bfill\s*\(\s*{nm}\b|memset\s*\(\s*{nm}\b"
                           rf"|\b{nm}\s*=\s*(\{{\}}|vector|set|map|string)|\b{nm}\s*\.\s*swap\b"
                           rf"|\bfill\s*\(\s*begin\(\s*{nm}\b|for\s*\([^)]*:\s*{nm}\s*\)"
                           rf"|\b{nm}\s*\[[^\]]*\]\s*\.\s*(clear|assign)\s*\(")
        text = "\n".join(body)
        if shadow or reset.search(text) or not re.search(rf"\b{nm}\b", text):
            continue
        first = next(j for j in range(loop, len(lines)) if re.search(rf"\b{nm}\b", lines[j]))
        out.append((first + 1, "reset_multitest",
                    f"'{nm}' is declared outside the testcase loop and never cleared inside it. Its old values can leak into the next test."))
    return out


def _constraints_allow_big(constraints: str) -> bool:
    if not constraints:
        return True
    for a, b in re.findall(r"(\d+)\s*(?:\^|\*\*)\s*(\d+)", constraints):
        if int(a) ** min(int(b), 30) >= 10**9:
            return True
    for m, e in re.findall(r"(\d+(?:\.\d+)?)\s*[eE]\s*(\d+)", constraints):
        if float(m) * 10 ** int(e) >= 1e9:
            return True
    return any(int(x) >= 10**9 for x in re.findall(r"\d{9,}", constraints))


def check_overflow(lines, constraints):
    if not _constraints_allow_big(constraints):
        return []
    if any(re.search(r"#\s*define\s+int\s+(long\s+long|ll)\b", l) for l in lines):
        return []
    names = {}
    for i, l in enumerate(lines):
        if re.match(r"\s*for\s*\(", l):
            continue
        m = re.search(r"\bint\s+([^;(){}]+);", l)
        if m and "main" not in l:
            for item in m.group(1).split(","):
                nm = re.match(r"\s*(\w+)\s*(=|$)", item)
                if nm and "[" not in item:
                    names.setdefault(nm.group(1), i)
    out = []
    for nm in names:
        pat = re.compile(rf"\b{nm}\s*(\+=|\*=)|\b{nm}\s*=\s*[^;=]*\b{nm}\b\s*[+*]|\b{nm}\s*=\s*[^;=<>!]*\)?\s*\*\s*\w")
        for j in range(names[nm] + 1, len(lines)):
            if pat.search(lines[j]):
                out.append((j + 1, "overflow",
                            f"'{nm}' is an int that accumulates a sum/product. The constraints allow values above 10^9, so it can exceed 2^31-1."))
                break
    return out


def check_off_by_one(lines):
    out = []
    for i, l in enumerate(lines):
        m = re.search(r"for\s*\(\s*(?:int|long long|size_t)\s+(\w+)\s*=\s*0\s*;\s*\1\s*<=\s*(\w+)", l)
        if m:
            out.append((i + 1, "off_by_one",
                        f"Loop runs '{m.group(1)} <= {m.group(2)}' starting at 0. On a 0-indexed array of size {m.group(2)} the last index is {m.group(2)}-1."))
    for i, l in enumerate(lines):
        hdr = None
        for k in range(i, max(-1, i - 6), -1):
            hm = re.search(r"for\s*\(\s*(?:int|long long|size_t)\s+(\w+)\s*=\s*(\d+)\s*;\s*([^;]*);", lines[k])
            if hm:
                hdr = hm
                break
        if not hdr:
            continue
        v, start, cond = hdr.group(1), int(hdr.group(2)), hdr.group(3)
        if re.search(rf"\w+\s*\[\s*{v}\s*\+\s*1\s*\]", l):
            safe = re.search(rf"{v}\s*\+\s*1\s*<|{v}\s*<\s*\w+\s*-\s*1|{v}\s*\+\s*1\s*<=", cond + l) or "if" in l
            if not safe:
                out.append((i + 1, "off_by_one",
                            f"'[{v}+1]' is read with no bound check. On the last iteration it goes past the end."))
        if re.search(rf"\w+\s*\[\s*{v}\s*-\s*1\s*\]", l):
            safe = start >= 1 or re.search(rf"{v}\s*>\s*0|{v}\s*>=\s*1", l) or "if" in l
            if not safe:
                out.append((i + 1, "off_by_one",
                            f"'[{v}-1]' is read while '{v}' starts at 0. On the first iteration it reads index -1."))
    return out


def check_uninitialized(lines):
    out = []
    main_idx = _find_main(lines)
    for i in range(main_idx, len(lines)):
        m = re.match(rf"^\s+({SCALAR_T})\s+(\w+)\s*;", lines[i])
        arr = re.match(rf"^\s+({SCALAR_T})\s+(\w+)\s*\[[^\]]+\]\s*;", lines[i])
        if arr:
            nm = arr.group(2)
            for j in range(i + 1, len(lines)):
                if re.search(rf"memset\s*\(\s*{nm}\b|\bfill\s*\(\s*{nm}\b|cin\s*>>\s*{nm}\s*\[|scanf\([^)]*{nm}\s*\[|\b{nm}\s*\[[^\]]*\]\s*=[^=]", lines[j]):
                    break
                if re.search(rf"\b{nm}\s*\[[^\]]*\]\s*(\+\+|--|\+=|-=)|(\+\+|--)\s*{nm}\s*\[", lines[j]):
                    out.append((j + 1, "uninitialized", f"Local array '{nm}' (declared on line {i+1}) is updated before any value is set. Its contents are garbage."))
                    break
        elif m:
            nm = m.group(2)
            rest = lines[i][m.end():]
            if re.search(rf"cin\s*>>[^;]*\b{nm}\b|scanf\([^)]*&\s*{nm}\b|\b{nm}\s*=[^=]", rest):
                continue  # read/assigned on the same line as the declaration
            for j in range(i + 1, len(lines)):
                if re.search(rf"\b{nm}\b", lines[j]):
                    if not re.search(rf"\b{nm}\s*=[^=]|cin\s*>>[^;]*\b{nm}\b|scanf\([^)]*&\s*{nm}\b", lines[j]):
                        out.append((j + 1, "uninitialized", f"'{nm}' (declared on line {i+1} without a value) is used here before being assigned."))
                    break
    return out


class PrecheckIn(BaseModel):
    handle: str
    code: str
    constraints: str = ""


@router.post("/genome/precheck")
def precheck(body: PrecheckIn):
    try:
        counts = Counter(r["category"] for r in store.load(body.handle)["genome"])
    except ValueError:
        raise HTTPException(400, "invalid handle")
    group_counts = Counter()
    for cat, k in counts.items():
        if cat in GROUPS:
            group_counts[GROUPS[cat]] += k
    lines = body.code.splitlines()
    runners = {"reset_multitest": lambda: check_reset(lines),
               "overflow": lambda: check_overflow(lines, body.constraints),
               "off_by_one": lambda: check_off_by_one(lines),
               "uninitialized": lambda: check_uninitialized(lines)}
    warnings, seen = [], set()
    for grp, k in group_counts.most_common():
        for line, cat, msg in runners[grp]():
            if (grp, line) in seen:
                continue
            seen.add((grp, line))
            warnings.append({"line": line, "category": cat, "times_before": k,
                             "message": f"{msg} You made this kind of mistake {k} time{'s' if k != 1 else ''} before."})
    warnings.sort(key=lambda w: w["line"])
    return {"handle": body.handle, "warnings": warnings, "checked": [g for g, _ in group_counts.most_common()]}
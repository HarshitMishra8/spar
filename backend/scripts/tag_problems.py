"""Tag recent Codeforces problems with SPAR micro-skills.

Takes recent CF problems (rating 1000-2200 by default), asks the LLM to map each
one to micro-skills from /data/taxonomy.json using /prompts/tagging.md, and
writes /data/problem_skills.json. Every LLM call is cached on disk, so re-runs
are free and work offline.

    cd backend
    python scripts/tag_problems.py                 # 100 problems
    python scripts/tag_problems.py --limit 20      # fewer
    python scripts/tag_problems.py --dry-run       # no LLM: map CF tags only

Reads OPENAI_API_KEY and OPENAI_MODEL from backend/.env (or the environment).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.twin import cf_client, skills  # noqa: E402
from app.twin.paths import DATA_DIR, REPO_ROOT  # noqa: E402

LLM_CACHE = BACKEND / ".cache" / "llm"
PROMPT_PATH = REPO_ROOT / "prompts" / "tagging.md"
OUT_PATH = DATA_DIR / "problem_skills.json"

FALLBACK_PROMPT = """You tag competitive programming problems with fine-grained micro-skills.
Pick 1 to 3 micro-skills from the taxonomy that a solver most needs for this problem.
Only use ids that appear in the taxonomy. Reply with JSON only, exactly:
{"problem_id": "<id>", "micro_skills": ["<skill id>", ...], "confidence": <0..1>}
"""


def load_env() -> None:
    env = BACKEND / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def taxonomy_text() -> str:
    return "\n".join(f"- {s.id}: {s.name} (topic: {s.parent})" for s in skills.taxonomy().values())


def build_prompt(template: str, prob: dict, pid: str) -> str:
    fields = {
        "problem_id": pid,
        "name": str(prob.get("name", "")),
        "rating": str(prob.get("rating", "")),
        "tags": ", ".join(prob.get("tags") or []) or "(none)",
        "taxonomy": taxonomy_text(),
    }
    if "{{" in template:
        out = template
        for k, v in fields.items():
            out = out.replace("{{" + k + "}}", v)
        if "{{taxonomy}}" not in template:
            out += "\n\nTaxonomy:\n" + fields["taxonomy"]
        return out
    return (
        f"{template.strip()}\n\nTaxonomy:\n{fields['taxonomy']}\n\nProblem:\n"
        f"- problem_id: {pid}\n- name: {fields['name']}\n- rating: {fields['rating']}\n- Codeforces tags: {fields['tags']}\n"
    )


def call_llm(prompt: str, model: str, api_key: str, base_url: str, use_cache: bool = True) -> str:
    key = hashlib.sha256(f"{model}\n{prompt}".encode()).hexdigest()
    path = LLM_CACHE / f"tag_{key}.json"
    if use_cache and path.exists():
        return json.loads(path.read_text())["content"]

    payload: dict = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You reply with a single JSON object and nothing else."},
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
    }
    for attempt in range(4):
        req = urllib.request.Request(
            f"{base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=90, context=cf_client._ssl_context()) as resp:
                content = json.loads(resp.read())["choices"][0]["message"]["content"]
            LLM_CACHE.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"model": model, "content": content}))
            return content
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            if e.code == 400 and "temperature" in body and "temperature" in payload:
                payload.pop("temperature")  # some models only allow the default
                continue
            if e.code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(2 ** attempt * 2)
                continue
            raise RuntimeError(f"OpenAI HTTP {e.code}: {body[:300]}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < 3:
                time.sleep(2 ** attempt * 2)
                continue
            raise RuntimeError(f"OpenAI unreachable: {e}") from e
    raise RuntimeError("OpenAI call failed")


def validate(raw: str, pid: str) -> dict | None:
    try:
        obj = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(obj, dict):
        return None
    known = skills.taxonomy()
    sks = [str(s) for s in obj.get("micro_skills") or [] if str(s) in known][:3]
    if not sks:
        return None
    try:
        conf = float(obj.get("confidence", 0.5))
    except (TypeError, ValueError):
        conf = 0.5
    return {"problem_id": pid, "micro_skills": sks, "confidence": round(min(1.0, max(0.0, conf)), 2)}


def select_problems(limit: int, lo: int, hi: int) -> list[dict]:
    ps, source = cf_client.problemset()
    print(f"Loaded {len(ps.get('problems', []))} problems from Codeforces ({source}).")
    out = []
    for p in ps.get("problems", []):  # newest contests first
        r = p.get("rating")
        if r and lo <= r <= hi and p.get("contestId") is not None:
            out.append(p)
            if len(out) >= limit:
                break
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--min-rating", type=int, default=1000)
    ap.add_argument("--max-rating", type=int, default=2200)
    ap.add_argument("--dry-run", action="store_true", help="no LLM calls; map Codeforces tags only")
    ap.add_argument("--no-cache", action="store_true", help="ignore cached LLM answers")
    args = ap.parse_args()

    load_env()
    api_key = os.environ.get("OPENAI_API_KEY", "")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    if not args.dry_run and not api_key:
        print("OPENAI_API_KEY is not set in backend/.env. Use --dry-run to tag from Codeforces tags only.")
        return 2

    template = PROMPT_PATH.read_text() if PROMPT_PATH.exists() else FALLBACK_PROMPT
    if not PROMPT_PATH.exists():
        print(f"{PROMPT_PATH} not found, using the built-in tagging prompt.")

    try:
        problems = select_problems(args.limit, args.min_rating, args.max_rating)
    except cf_client.CFError as e:
        print(f"Could not load the Codeforces problemset: {e}")
        return 1

    existing: dict[str, dict] = {}
    if OUT_PATH.exists():
        try:
            for r in json.loads(OUT_PATH.read_text()):
                existing[str(r["problem_id"]).upper()] = r
        except (ValueError, TypeError, KeyError):
            print(f"Existing {OUT_PATH.name} is not a list of records; it will be replaced.")

    tagged = fallback = failed = 0
    for i, prob in enumerate(problems, 1):
        pid = f"{prob['contestId']}{prob['index']}"
        record = None
        if not args.dry_run:
            try:
                raw = call_llm(build_prompt(template, prob, pid), model, api_key, base_url, not args.no_cache)
                record = validate(raw, pid)
            except RuntimeError as e:
                print(f"  {pid}: {e}")
        if record is None:
            sks = skills.skills_for(pid, prob.get("tags") or ())
            if not sks:
                failed += 1
                continue
            record = {"problem_id": pid, "micro_skills": sks[:3], "confidence": 0.3}
            fallback += 1
        else:
            tagged += 1
        existing[pid] = record
        print(f"[{i:3}/{len(problems)}] {pid:7} {record['micro_skills']}  ({record['confidence']})")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    out = sorted(existing.values(), key=lambda r: r["problem_id"])
    OUT_PATH.write_text(json.dumps(out, indent=2) + "\n")
    skills.reload()
    print(f"\nWrote {len(out)} records to {OUT_PATH}")
    print(f"  LLM-tagged: {tagged}   from CF tags: {fallback}   skipped: {failed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

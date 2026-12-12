import json
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[3]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.twin import cf_client, service, skills  # noqa: E402

TAG_CYCLE = [
    ["dp"],
    ["greedy", "sortings"],
    ["binary search"],
    ["math"],
    ["implementation"],
    ["graphs"],
    ["two pointers"],
    ["number theory"],
    ["dsu"],
    ["constructive algorithms"],
]


def make_problemset(n_contests: int = 40) -> dict:
    problems = []
    for c in range(2000, 2000 - n_contests, -1):  # newest first, like Codeforces
        for j, idx in enumerate("ABCDEF"):
            tags = TAG_CYCLE[(c + j) % len(TAG_CYCLE)]
            problems.append(
                {"contestId": c, "index": idx, "name": f"Problem {c}{idx}", "rating": 800 + 200 * j + (c % 3) * 100, "tags": tags}
            )
    return {"problems": problems, "problemStatistics": []}


def make_submissions(problemset: dict, handle: str = "alice") -> list[dict]:
    """Strong at everything except DP: solves up to ~1500, never solves dp >= 1100."""
    subs, t = [], 1_600_000_000
    fails = [("WRONG_ANSWER", 0), ("WRONG_ANSWER", 3), ("WRONG_ANSWER", 12), ("TIME_LIMIT_EXCEEDED", 7), ("RUNTIME_ERROR", 2)]
    for i, prob in enumerate(problemset["problems"][120:]):  # older contests only, so newer ones stay unsolved
        t += 3600 * 24
        dp = "dp" in prob["tags"]
        ok = prob["rating"] <= (1000 if dp else 1500)
        verdict, passed = ("WRONG_ANSWER", 12) if dp else fails[i % len(fails)]
        subs.append({"creationTimeSeconds": t, "problem": prob, "verdict": verdict, "passedTestCount": passed,
                     "author": {"members": [{"handle": handle}]}})
        if ok:
            subs.append({"creationTimeSeconds": t + 60, "problem": prob, "verdict": "OK",
                         "author": {"members": [{"handle": handle}]}})
    subs.reverse()  # Codeforces returns newest first
    return subs


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Point every data/cache path at a temp dir and reset caches."""
    data, demo, cache = tmp_path / "data", tmp_path / "demo", tmp_path / "cache"
    data.mkdir()
    (demo / "problems").mkdir(parents=True)
    monkeypatch.setattr(skills, "DATA_DIR", data)
    monkeypatch.setattr(skills, "DEMO_DIR", demo)
    monkeypatch.setattr(cf_client, "CF_CACHE_DIR", cache)
    monkeypatch.setattr(cf_client, "MIN_INTERVAL_S", 0.0)
    skills.reload()
    service.clear_cache()
    yield {"data": data, "demo": demo, "cache": cache}
    skills.reload()
    service.clear_cache()


@pytest.fixture
def fake_cf(monkeypatch):
    """Serve a synthetic Codeforces API instead of the network."""
    ps = make_problemset()
    users = {"alice": make_submissions(ps), "newbie": []}
    calls = []

    def fake_fetch(method, params):
        calls.append(method)
        if method == "problemset.problems":
            return ps
        h = params["handle"].lower()
        if h not in users:
            raise cf_client.HandleNotFound(f"handle: User with handle {params['handle']} not found")
        return users[h]

    monkeypatch.setattr(cf_client, "_fetch", fake_fetch)
    return {"problemset": ps, "users": users, "calls": calls}


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))

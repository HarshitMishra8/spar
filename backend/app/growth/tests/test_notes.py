import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.growth import router, notes

app = FastAPI(); app.include_router(router)
c = TestClient(app)
CODE = "int main(){ vector<long long> a; sort(a.begin(), a.end()); }"


def test_fallback_draft_when_llm_missing():
    r = c.post("/notes/draft", json={"handle": "u1", "problem_id": "p1", "statement": "# Mountain Hike\nstory",
                                     "final_code": CODE, "redteam_findings": {"assumptions": [{"description": "n=1 not handled"}]}}).json()
    assert r["source"] == "fallback" and r["title"] == "Mountain Hike"
    assert r["mistake_fixed"] == "n=1 not handled" and "log n" in r["complexity"]
    assert all(s.startswith("sk_") for s in r["skills"]) and r["skills"]


def test_llm_output_is_cleaned(monkeypatch):
    monkeypatch.setattr(notes, "call_json", lambda name, v: {
        "title": "Total minus max leg", "key_observation": "Skip the biggest leg: ```cpp\nint x;\n``` answer = sum - max.",
        "mistake_fixed": "n=1", "complexity": "O(n)", "skills": ["sk_math_overflow", "sk_fake", "sk_math_overflow"],
        "revise_question": "Why is skipping the largest leg optimal?"})
    r = c.post("/notes/draft", json={"handle": "u2", "problem_id": "p1", "statement": "s", "final_code": CODE}).json()
    assert r["source"] == "llm" and "```" not in r["key_observation"] and "int x" not in r["key_observation"]
    assert r["skills"] == ["sk_math_overflow"]


def test_redraft_replaces_and_edit_and_filters(monkeypatch):
    monkeypatch.setattr(notes, "call_json", lambda n, v: {"title": "T", "key_observation": "obs", "mistake_fixed": "m",
                        "complexity": "O(n)", "skills": ["sk_dp_state_prev"], "revise_question": "q?"})
    a = c.post("/notes/draft", json={"handle": "u3", "problem_id": "P9", "statement": "s", "final_code": CODE}).json()
    b = c.post("/notes/draft", json={"handle": "u3", "problem_id": "P9", "statement": "s", "final_code": CODE}).json()
    assert a["id"] == b["id"] and c.get("/notes/u3").json()["count"] == 1
    e = c.put(f"/notes/{a['id']}", json={"handle": "u3", "key_observation": "DP over last 3 fields", "skills": ["sk_greedy_vs_dp"]}).json()
    assert e["key_observation"] == "DP over last 3 fields" and e["source"] == "edited" and e["skills"] == ["sk_greedy_vs_dp"]
    assert c.get("/notes/u3?skill=sk_greedy_vs_dp").json()["count"] == 1
    assert c.get("/notes/u3?skill=greedy").json()["count"] == 1      # parent tag works
    assert c.get("/notes/u3?skill=dp").json()["count"] == 0
    assert c.get("/notes/u3?q=LAST 3").json()["count"] == 1
    assert c.get("/notes/u3?q=zzz").json()["count"] == 0


def test_errors_and_quiz_integration():
    assert c.put("/notes/nope", json={"handle": "u3", "title": "x"}).status_code == 404
    assert c.post("/notes/draft", json={"handle": "../x", "final_code": "c"}).status_code == 400
    qs = c.get("/quiz/u3?n=3").json()["questions"]
    assert any(q["type"] == "trick_recall" and q["options"][q["answer_index"]] == "DP over last 3 fields" for q in qs)
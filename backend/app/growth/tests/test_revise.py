import sys, time
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.growth import router, revise, store
from app.growth.seed import seed_demo_user

app = FastAPI(); app.include_router(router)
c = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def _seed(data_dir):
    seed_demo_user("demo_user")


def test_sm2_intervals():
    it = revise.new_item("x", "note", "t", [], 0)
    revise.apply_grade(it, 2, 0);  assert it["interval_days"] == 1
    revise.apply_grade(it, 2, 0);  assert it["interval_days"] == 3
    revise.apply_grade(it, 2, 0);  assert it["interval_days"] == 8          # round(3 * 2.5)
    revise.apply_grade(it, 0, 0);  assert it["interval_days"] == 1 and it["reps"] == 0 and it["ease"] == 2.3
    for _ in range(20):
        revise.apply_grade(it, 0, 0)
    assert it["ease"] == 1.3                                                  # floor
    assert revise.parse_grade("Good") == 2 and revise.parse_grade(3) == 3
    with pytest.raises(ValueError):
        revise.parse_grade("meh")


def test_today_shape_and_limits():
    r = c.get("/revise/demo_user/today").json()
    kinds = [i["kind"] for i in r["items"]]
    assert kinds.count("quiz") <= 2 and kinds.count("note") <= 1 and kinds.count("problem") <= 1
    assert len(r["items"]) >= 3 and r["minutes"] == 10
    now = time.time()
    assert all(i["due"] <= now for i in r["items"])
    note = next(i for i in r["items"] if i["kind"] == "note")
    assert note["prompt"] and note["answer"]
    # quiz items can be fetched as real questions
    ids = ",".join(i["question_id"] for i in r["items"] if i["kind"] == "quiz")
    qs = c.get(f"/quiz/demo_user?ids={ids}").json()["questions"]
    assert [q["id"] for q in qs] == ids.split(",")


def test_weakest_skills_first(monkeypatch):
    monkeypatch.setattr(revise, "weakest_skills", lambda h, d: ["sk_math_overflow", "sk_impl_multitest_reset"])
    store.update("w1", lambda d: (d["notes"].extend([
        {"id": "a", "title": "A", "key_observation": "k", "skills": ["sk_impl_multitest_reset"], "created": 0},
        {"id": "b", "title": "B", "key_observation": "k", "skills": ["sk_math_overflow"], "created": 0}])))
    items = c.get("/revise/w1/today").json()["items"]
    assert next(i for i in items if i["kind"] == "note")["id"] == "note:b"


def test_review_flow():
    first = c.get("/revise/demo_user/today").json()["items"][0]
    r = c.post("/revise/demo_user/review", json={"item_id": first["id"], "grade": "good"}).json()
    assert r["interval_days"] >= 1 and r["due"] > time.time()
    ids = [i["id"] for i in c.get("/revise/demo_user/today").json()["items"]]
    assert first["id"] not in ids
    # answering a quiz question creates an item on the fly
    q = c.post("/revise/newbie/review", json={"item_id": "demo:p1_boundary:buggy_n1.cpp:edge_case", "grade": 0}).json()
    assert q["kind"] == "quiz" and q["interval_days"] == 1
    assert c.post("/revise/demo_user/review", json={"item_id": "nonsense", "grade": "good"}).status_code == 404
    assert c.post("/revise/demo_user/review", json={"item_id": first["id"], "grade": "meh"}).status_code == 400


def test_weekly_report():
    r = c.get("/report/demo_user/weekly").json()
    assert set(r) >= {"summary", "improved", "still_weak", "plan", "stats"}
    assert len(r["plan"]) == 3 and r["summary"] and r["still_weak"] and r["improved"]
    assert r["stats"]["reviews_done"] >= 8 and r["stats"]["new_mistakes"] >= 5
    assert any("overflow" in x for x in r["improved"])
    e = c.get("/report/emptyuser/weekly").json()
    assert len(e["plan"]) == 3 and e["improved"] == [] and e["still_weak"] == []


def test_report_llm_phrasing_and_no_code(monkeypatch):
    monkeypatch.setattr(revise, "call_json", lambda n, v: {"summary": "You nailed overflow this week ```int x;``` but resets still bite you."})
    s = c.get("/report/demo_user/weekly").json()["summary"]
    assert s.startswith("You nailed overflow") and "```" not in s and "int x" not in s
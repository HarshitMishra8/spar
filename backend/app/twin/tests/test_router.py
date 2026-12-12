import json
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.twin import cf_client, service
from app.twin.router import router

from .conftest import write_json

app = FastAPI()
app.include_router(router)
client = TestClient(app)


def test_twin_shape_and_weak_dp(fake_cf):
    r = client.get("/twin/alice")
    assert r.status_code == 200
    body = r.json()
    assert set(["handle", "skills", "weakest", "recommended"]) <= set(body)
    assert body["handle"] == "alice"
    assert len(body["weakest"]) == 5
    # alice never solves DP above 1000, so a DP skill must be her weakest
    assert body["weakest"][0].startswith("sk_dp")
    assert 0 < len(body["recommended"]) <= 10
    for rec in body["recommended"]:
        assert set(["problem_id", "name", "rating", "p_solve"]) <= set(rec)


def test_recommendations_are_unsolved_learning_zone_near_level(fake_cf):
    body = client.get("/twin/alice").json()
    twin = service.get_twin("alice")
    avg = service.average_skill(twin)
    in_zone = [r for r in body["recommended"] if 0.55 <= r["p_solve"] <= 0.70]
    assert len(in_zone) == len(body["recommended"])  # synthetic data has plenty in the zone
    for rec in body["recommended"]:
        assert rec["problem_id"] not in twin.solved
        assert abs(rec["rating"] - avg) <= 300


def test_recommendations_prefer_weakest_skills(fake_cf):
    body = client.get("/twin/alice").json()
    weak = set(body["weakest"])
    first = body["recommended"][0]
    assert weak & set(first["micro_skills"])


def test_unknown_handle_is_404(fake_cf):
    r = client.get("/twin/nobody_here")
    assert r.status_code == 404
    assert "nobody_here" in r.json()["detail"]


def test_invalid_handle_is_400(fake_cf):
    assert client.get("/twin/a$b").status_code == 400


def test_new_user_gets_note_and_defaults(fake_cf):
    body = client.get("/twin/newbie").json()
    assert body["stats"]["low_data"] is True
    assert body["note"]
    assert all(v == 1200 for v in body["skills"].values())
    assert len(body["recommended"]) == 10


def test_cf_down_without_cache_is_503(monkeypatch):
    def down(method, params):
        raise cf_client.CFUnavailable("network down")

    monkeypatch.setattr(cf_client, "_fetch", down)
    r = client.get("/twin/alice")
    assert r.status_code == 503


def test_cf_down_serves_stale_cache(fake_cf, monkeypatch):
    assert client.get("/twin/alice").status_code == 200
    service.clear_cache()
    # make the cache stale, then take Codeforces down
    for p in cf_client.CF_CACHE_DIR.glob("*.json"):
        blob = json.loads(p.read_text())
        blob["fetched_at"] = time.time() - 10 * 24 * 3600
        p.write_text(json.dumps(blob))

    def down(method, params):
        raise cf_client.CFUnavailable("network down")

    monkeypatch.setattr(cf_client, "_fetch", down)
    r = client.get("/twin/alice")
    assert r.status_code == 200
    assert r.json()["stats"]["source"] == "cache"


def test_fresh_cache_avoids_network(fake_cf):
    client.get("/twin/alice")
    service.clear_cache()
    n = len(fake_cf["calls"])
    client.get("/twin/alice")
    assert len(fake_cf["calls"]) == n


def test_predict_cf_problem(fake_cf):
    pid = "2000A"
    r = client.get(f"/twin/alice/predict/{pid}")
    assert r.status_code == 200
    assert 0 < r.json()["p_solve"] < 1


def test_predict_demo_problem_uses_meta(fake_cf, isolated):
    write_json(isolated["demo"] / "problems" / "best_streak" / "meta.json",
               {"id": "best_streak", "title": "Best Streak", "rating": 1300,
                "micro_skills": ["sk_dp_state_prev"], "time_limit_ms": 2000})
    r = client.get("/twin/alice/predict/best_streak")
    assert r.status_code == 200
    twin = service.get_twin("alice")
    from app.twin import model
    assert r.json()["p_solve"] == round(model.p_solve(twin.ratings, ["sk_dp_state_prev"], 1300), 3)


def test_predict_unknown_problem_404(fake_cf):
    assert client.get("/twin/alice/predict/99999Z").status_code == 404


def test_problem_skills_file_overrides_cf_tags(fake_cf, isolated):
    write_json(isolated["data"] / "problem_skills.json",
               [{"problem_id": "2000A", "micro_skills": ["sk_graph_dsu"], "confidence": 0.9}])
    from app.twin import skills
    skills.reload()
    assert skills.skills_for("2000A", ["dp"]) == ["sk_graph_dsu"]
    assert "sk_dp_state_prev" in skills.skills_for("2000B", ["dp"])


def test_taxonomy_file_is_used(isolated):
    write_json(isolated["data"] / "taxonomy.json",
               {"skills": [{"id": "sk_x", "name": "X skill", "parent": "misc", "cf_tags": ["dp"]}]})
    from app.twin import skills
    skills.reload()
    assert list(skills.taxonomy()) == ["sk_x"]
    assert skills.skills_for("1A", ["dp"]) == ["sk_x"]

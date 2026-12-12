from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.twin import genome
from app.twin.router import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)


def _sub(t, verdict, passed=0, cid=1, idx="A", tags=("dp",)):
    return {"creationTimeSeconds": t, "verdict": verdict, "passedTestCount": passed,
            "problem": {"contestId": cid, "index": idx, "rating": 1200, "tags": list(tags)}}


def test_classify():
    assert genome.classify(_sub(1, "WRONG_ANSWER", 0)) == "misread"
    assert genome.classify(_sub(1, "WRONG_ANSWER", 2)) == "wrong_idea"
    assert genome.classify(_sub(1, "WRONG_ANSWER", 9)) == "edge_case"
    assert genome.classify(_sub(1, "CHALLENGED", 30)) == "edge_case"
    assert genome.classify(_sub(1, "TIME_LIMIT_EXCEEDED", 4)) == "too_slow"
    assert genome.classify(_sub(1, "MEMORY_LIMIT_EXCEEDED")) == "crash"
    assert genome.classify(_sub(1, "OK", 50)) is None
    assert genome.classify(_sub(1, "COMPILATION_ERROR")) is None


def test_build_genome_counts_shares_and_persistence():
    subs = [
        _sub(100, "WRONG_ANSWER", 0, 1, "A"),
        _sub(200, "WRONG_ANSWER", 9, 1, "A"),
        _sub(300, "OK", 40, 1, "A"),
        _sub(400, "TIME_LIMIT_EXCEEDED", 5, 2, "B"),
    ]
    g = genome.build_genome(subs, lambda pid, tags: ["sk_dp_state_prev"])
    by = {x["id"]: x for x in g["genes"]}
    assert g["total_mistakes"] == 3
    assert by["misread"]["count"] == 1 and by["edge_case"]["count"] == 1 and by["too_slow"]["count"] == 1
    assert abs(sum(x["share"] for x in g["genes"]) - 1) < 0.01
    assert by["misread"]["top_skills"] == ["sk_dp_state_prev"]
    assert g["persistence"] == {"problems": 2, "avg_attempts_to_ac": 3.0, "gave_up_rate": 0.5}
    assert len(g["timeline"]) == 12 and g["timeline"][-1]["month"] == "1970-01"


def test_empty_history():
    g = genome.build_genome([], lambda pid, tags: [])
    assert g["total_mistakes"] == 0 and g["dominant"] is None and g["timeline"] == []


def test_genome_endpoint(fake_cf):
    r = client.get("/twin/alice/genome")
    assert r.status_code == 200
    body = r.json()
    assert body["handle"] == "alice"
    assert [x["id"] for x in body["genes"]] == genome.GENE_IDS
    # alice's DP failures are all late WAs, so edge cases dominate
    assert body["dominant"] == "edge_case"
    assert body["total_mistakes"] > 0
    assert client.get("/twin/nobody_here/genome").status_code == 404

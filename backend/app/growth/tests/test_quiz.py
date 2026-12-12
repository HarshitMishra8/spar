import json, os, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]          # .../backend
sys.path.insert(0, str(ROOT))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.growth import router, store
from app.growth.quiz import split_bug_header, demo_dir

app = FastAPI(); app.include_router(router)
client = TestClient(app)


def test_bug_comment_stripped():
    desc, code = split_bug_header("// BUG: int overflow\nint main(){}\n")
    assert desc == "int overflow" and "BUG" not in code


def test_demo_quiz_answers_come_from_data():
    r = client.get("/quiz/newuser?n=10").json()
    qs = r["questions"]
    assert r["sources"]["demo"] >= 10 and len(qs) == 10
    for q in qs:
        assert len(q["options"]) == 4 and 0 <= q["answer_index"] < 4
        assert "BUG" not in q["code"] and "```" not in q["explanation"]
        assert len(set(q["options"])) == 4
    edge = [q for q in qs if q["type"] == "edge_case"][0]
    pid, fname = edge["id"].split(":")[1:3]
    bugs = json.loads((demo_dir() / pid / "bugs.json").read_text())
    fail = " | ".join(bugs[fname]["failing_input"].strip().splitlines())
    assert edge["options"][edge["answer_index"]] == fail


def test_genome_and_notes_come_first():
    def add(d):
        d["genome"].append({"id": "r1", "problem_id": "p1", "category": "reset_multitest",
                            "description": "did not clear vector", "line": 3,
                            "wrong_code": "int main(){\n  vector<int> v;\n}\n"})
        d["notes"].append({"id": "n1", "title": "Mountain Hike", "key_observation": "Answer is total minus the largest leg."})
    store.update("alice", add)
    qs = client.get("/quiz/alice?n=3").json()["questions"]
    assert qs[0]["source"] == "genome" and qs[1]["source"] == "notes"
    g = qs[0]
    assert g["options"][g["answer_index"]].startswith("State not reset")
    n = qs[1]
    assert n["options"][n["answer_index"]] == "Answer is total minus the largest leg."


def test_bad_handle():
    assert client.get("/quiz/..%2Fx").status_code in (400, 404)
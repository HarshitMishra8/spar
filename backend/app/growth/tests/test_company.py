import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.growth import router

app = FastAPI(); app.include_router(router)
c = TestClient(app)


def test_company_insights():
    r = c.get("/company/insights").json()
    assert r["synthetic"] is True and "synthetic" in r["label"].lower() and r["students"] == 120
    rates = [s["fail_rate"] for s in r["skills"]]
    assert len(rates) == 15 and rates == sorted(rates, reverse=True)
    assert all(s["skill_name"] != s["skill_id"] and s["parent"] != "other" for s in r["skills"])
    assert len(r["patterns"]) == 5 and len(r["suggested_twists"]) == 5
    assert all(t["skill_name"] != t["skill_id"] for t in r["suggested_twists"])
    h = [g["avg_fail_rate"] for g in r["heatmap"]]
    assert h == sorted(h, reverse=True) and all(0 <= x <= 1 for x in h)
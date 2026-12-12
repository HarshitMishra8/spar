import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.growth import router
from app.growth.seed import seed_demo_user

app = FastAPI(); app.include_router(router)
c = TestClient(app)


import pytest


@pytest.fixture(scope="module", autouse=True)
def _seed(data_dir):
    seed_demo_user("demo_user")

RESET_BAD = """#include <bits/stdc++.h>
using namespace std;
int cnt[100005];
vector<int> g[100005];
int main(){
    int t; cin >> t;
    while(t--){
        int n; cin >> n;
        for(int i = 0; i < n; i++){ int x; cin >> x; cnt[x]++; g[x].push_back(i); }
        cout << cnt[1] << "\\n";
    }
}"""
RESET_OK = RESET_BAD.replace("int n; cin >> n;", "int n; cin >> n; memset(cnt, 0, sizeof cnt); for(auto &v : g) v.clear();")


def warns(code, constraints=""):
    return c.post("/genome/precheck", json={"handle": "demo_user", "code": code, "constraints": constraints}).json()["warnings"]


def test_top_warning_and_counts():
    r = c.get("/genome/demo_user").json()
    assert r["top_warning"] == "You forgot to reset state between testcases in 4 of your last 10 fixes."
    assert r["counts"]["reset_multitest"] == 4 and r["counts"]["overflow"] == 3 and r["total"] == 12
    assert len(r["recent"]) == 5 and "wrong_code" not in r["recent"][0]


def test_record_classifies_overflow():
    wrong = "int main(){\n int s = 0;\n for(...) s += x;\n}"
    ac = "int main(){\n long long s = 0;\n for(...) s += x;\n}"
    r = c.post("/genome/record", json={"handle": "bob", "problem_id": "P", "wrong_code": wrong, "ac_code": ac}).json()
    assert r["category"] == "overflow"
    assert c.get("/genome/bob").json()["counts"]["overflow"] == 1


def test_record_rejects_identical():
    assert c.post("/genome/record", json={"handle": "bob", "wrong_code": "x", "ac_code": "x"}).status_code == 400


def test_precheck_reset():
    w = warns(RESET_BAD)
    cats = {x["category"] for x in w}
    assert "reset_multitest" in cats
    msg = [x for x in w if x["category"] == "reset_multitest"][0]["message"]
    assert "4 times before" in msg
    assert not [x for x in warns(RESET_OK) if x["category"] == "reset_multitest"]


def test_precheck_overflow_respects_constraints():
    code = "int main(){\n int n; cin >> n;\n int sum = 0;\n for(int i=0;i<n;i++){ int x; cin >> x; sum += x; }\n}"
    assert [x for x in warns(code, "1 <= a_i <= 10^9") if x["category"] == "overflow"]
    assert not [x for x in warns(code, "1 <= a_i <= 100") if x["category"] == "overflow"]
    fixed = "#define int long long\n" + code
    assert not [x for x in warns(fixed, "a_i <= 1e9") if x["category"] == "overflow"]


def test_precheck_off_by_one_and_uninit():
    off = "int main(){\n int n; vector<int> a(n);\n for(int i = 0; i <= n; i++) s += a[i];\n}"
    assert [x for x in warns(off) if x["category"] == "off_by_one" and x["line"] == 3]
    nb = "int main(){\n int n; vector<int> a(n);\n for(int i = 0; i < n; i++) d = a[i+1] - a[i];\n}"
    assert [x for x in warns(nb) if x["category"] == "off_by_one"]
    ok = "int main(){\n int n; vector<int> a(n);\n for(int i = 0; i + 1 < n; i++) d = a[i+1] - a[i];\n}"
    assert not [x for x in warns(ok) if x["category"] == "off_by_one"]
    un = "int main(){\n int cnt[26];\n string s; cin >> s;\n for(char ch : s) cnt[ch-'a']++;\n}"
    assert [x for x in warns(un) if x["category"] == "uninitialized"]
    un2 = "int main(){\n int cnt[26];\n memset(cnt, 0, sizeof cnt);\n string s; cin >> s;\n for(char ch : s) cnt[ch-'a']++;\n}"
    assert not [x for x in warns(un2) if x["category"] == "uninitialized"]


def test_clean_code_no_warnings_and_new_user_empty():
    clean = "int main(){\n long long s = 0;\n int n; cin >> n;\n for(int i = 0; i < n; i++){ long long x; cin >> x; s += x; }\n}"
    assert warns(clean) == []
    r = c.post("/genome/precheck", json={"handle": "nohistory", "code": RESET_BAD}).json()
    assert r["warnings"] == []


def test_seed_script_codes_trigger_precheck():
    # the seeded wrong codes should be caught by precheck (good demo)
    recs = c.get("/genome/demo_user").json()
    from app.growth import store
    data = store.load("demo_user")["genome"]
    hit = 0
    for r in data:
        if r["category"] in ("reset_multitest", "overflow", "off_by_one", "uninitialized"):
            if warns(r["wrong_code"]):
                hit += 1
    assert hit >= 8, hit
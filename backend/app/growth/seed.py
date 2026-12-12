"""Demo data for the Bug Genome dashboard. Run via scripts/seed_genome.py"""
import time

DAY = 86400
from . import store, revise

_RESET = """vector<int> g[N];
int cnt[N];
int main(){
    int t; cin >> t;
    while(t--){
        int n; cin >> n;
        for(int i = 0; i < n - 1; i++){ int u, v; cin >> u >> v; g[u].push_back(v); cnt[u]++; }
        cout << cnt[1] << "\\n";
    }
}"""
_OVER = """int main(){
    int n; cin >> n;
    int sum = 0;
    for(int i = 0; i < n; i++){ int x; cin >> x; sum += x; }
    cout << sum << "\\n";
}"""
_OFF = """int main(){
    int n; cin >> n; vector<int> a(n);
    for(int i = 0; i < n; i++) cin >> a[i];
    int best = 0;
    for(int i = 0; i <= n; i++) best = max(best, a[i]);
    cout << best;
}"""
_BOUND = """int main(){
    int n; cin >> n; vector<long long> a(n);
    for(auto &x : a) cin >> x;
    long long mx = abs(a[1] - a[0]);
    cout << mx;
}"""
_GREEDY = """int main(){
    int n; cin >> n; vector<int> a(n);
    sort(a.rbegin(), a.rend());   // always take the biggest first
    cout << a[0] + a[2];
}"""
_UNINIT = """int main(){
    int n; cin >> n;
    int cnt[26];
    string s; cin >> s;
    for(char c : s) cnt[c - 'a']++;
    cout << cnt[0];
}"""
_CODES = {"reset_multitest": _RESET, "overflow": _OVER, "off_by_one": _OFF, "boundary": _BOUND,
          "wrong_greedy": _GREEDY, "uninitialized": _UNINIT}
_DESC = {
    "reset_multitest": "Global arrays were not cleared between testcases.",
    "overflow": "Sum stored in int; values up to 1e9 overflow it.",
    "off_by_one": "Loop ran one step too far and read past the array.",
    "boundary": "Read a[1] without handling n = 1.",
    "wrong_greedy": "Greedy by largest value fails on a small counterexample.",
    "uninitialized": "Counter array used without being zeroed.",
}
# chronological order, oldest first. The last 10 contain 4 x reset_multitest.
ORDER = ["overflow", "boundary", "reset_multitest", "overflow", "off_by_one", "reset_multitest",
         "wrong_greedy", "reset_multitest", "overflow", "uninitialized", "off_by_one", "reset_multitest"]
PROBLEMS = ["CF-1352A", "CF-1409B", "CF-1294C", "CF-1360D", "CF-1385A", "CF-1399B",
            "CF-1367C", "CF-1325B", "CF-1374A", "CF-1343B", "CF-1352C", "CF-1348B"]


def seed_demo_user(handle: str = "demo_user") -> int:
    now = time.time()
    recs = [{"id": f"seed{i+1}", "problem_id": PROBLEMS[i], "category": c, "description": _DESC[c],
             "line": 4, "wrong_code": _CODES[c], "ts": now - (len(ORDER) - i) * 86400 + 43200}
            for i, c in enumerate(ORDER)]

    notes = [
        {"id": "seednote1", "problem_id": "CF-1352A", "title": "Mountain Hike: total minus largest leg",
         "key_observation": "Skipping one leg is best when it is the most expensive one, so answer = sum - max leg.",
         "mistake_fixed": "Used int for the sum; it overflows.", "complexity": "O(n) time",
         "skills": ["sk_math_overflow", "sk_impl_indexing"],
         "revise_question": "Why is skipping the largest leg always optimal, and what type must the sum use?",
         "source": "seed", "created": now - 5 * 86400, "updated": now - 5 * 86400},
        {"id": "seednote2", "problem_id": "CF-1294C", "title": "Coin Harvest: DP with a 2-field cooldown",
         "key_observation": "dp[i] = max(dp[i-1], a[i] + dp[i-3]); the cooldown decides the offset.",
         "mistake_fixed": "A greedy by largest value fails on a small counterexample.", "complexity": "O(n) time",
         "skills": ["sk_greedy_vs_dp", "sk_dp_state_prev"],
         "revise_question": "Give a 4-element input where taking the largest value first is not optimal.",
         "source": "seed", "created": now - 3 * 86400, "updated": now - 3 * 86400},
        {"id": "seednote3", "problem_id": "CF-1360D", "title": "Multitest: clear state every test",
         "key_observation": "Anything declared outside the testcase loop must be reset at the start of each test.",
         "mistake_fixed": "Global array cnt kept values from the previous testcase.", "complexity": "O(n) per test",
         "skills": ["sk_impl_multitest_reset"],
         "revise_question": "Name two ways to guarantee fresh state for every testcase.",
         "source": "seed", "created": now - 1 * 86400, "updated": now - 1 * 86400},
    ]

    def put(d):
        d["genome"], d["notes"], d["reviews"] = recs, notes, []
        revise.sync_items(d, now - 8 * DAY)
        # review history over the last week (id, days ago, grade)
        for iid, ago, g in [("note:seednote1", 6, 2), ("note:seednote1", 3, 2), ("note:seednote2", 5, 1),
                            ("genome:seed3:spot_the_bug", 5, 0), ("genome:seed3:spot_the_bug", 4, 2),
                            ("genome:seed6:spot_the_bug", 2, 0), ("genome:seed9:spot_the_bug", 4, 3),
                            ("genome:seed9:spot_the_bug", 1, 2), ("problem:CF-1294C", 2, 2)]:
            it = next(i for i in d["reviews"] if i["id"] == iid)
            revise.apply_grade(it, g, now - ago * DAY)
    store.update(handle, put)
    return len(recs)
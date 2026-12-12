# Person B handoff: Solver Twin + frontend

## What's in this branch (`b-product`)

```
backend/app/twin/          Solver Twin (owner: B)
  cf_client.py             user.status + problemset.problems, disk cache in backend/.cache/cf/, 1 req / 2 s
  skills.py                taxonomy + problem → micro-skill tags, CF-tag fallback, built-in 14-skill placeholder
  model.py                 Elo per micro-skill + prediction (pure functions)
  service.py               builds the twin, picks learning-zone recommendations
  genome.py                Bug Genome: classifies failed submissions into 5 mistake genes
  router.py                GET /twin/{handle}, /twin/{handle}/predict/{problem_id}, /twin/{handle}/genome
  dev_app.py               standalone app for testing the Twin before main.py is ready
  tests/                   29 unit + API tests (no network needed)
backend/scripts/tag_problems.py   writes data/problem_skills.json via OpenAI
frontend/                  the whole Next.js app
docs/                      this file + sample data files
```

## For Person A: one line in `app/main.py`

I did **not** edit `main.py`. Please add:

```python
from app.twin.router import router as twin_router
app.include_router(twin_router)
```

CORS must allow `http://localhost:3000` (already in the plan for main.py).

## Contract notes (please read, A and C)

1. `GET /twin/{handle}` returns everything in the contract **plus** optional extras:
   `skill_info` (names for skill ids), `attempts`, `stats`, `note`, and `micro_skills` on each
   recommendation. Nothing was removed or renamed.
2. `GET /twin/{handle}/predict/{problem_id}` works for Codeforces ids (`1520D`) **and** demo/Mutator
   problems: it reads `rating` and `micro_skills` from `demo/problems/<id>/meta.json` or
   `demo/generated/<id>/meta.json`.
3. Errors: invalid handle → 400, unknown handle → 404, Codeforces down with no cache → 503.
   Every error body is `{"detail": "<friendly sentence>"}`, which the UI shows as-is.
   **A: please use the same `{"detail": ...}` shape** (FastAPI's `HTTPException` does this).
4. Buggy demo code: the frontend reads `demo/problems/<id>/buggy_*.cpp` and `wrong_*.cpp`
   directly (Next.js route `/api/demo-code/[id]`), so **no backend endpoint is needed**.
5. `/company/insights`: the UI expects the shape in `docs/seed_company.sample.json`
   (`cohort`, `heatmap`, `top_failures`, `question_twists`). Copy it to `data/seed_company.json`
   if nobody has made that file yet. Missing fields are filled in, so small differences are fine.
6. `/mutate` may return an optional `reason` string when `status` is `rejected`; the UI shows it.

## For Person C: data formats the Twin reads

- `data/taxonomy.json`: `{"skills": [{"id", "name", "parent", "cf_tags": [...]}]}`
  (a plain list also works). Example: `docs/taxonomy.sample.json`.
  `cf_tags` maps Codeforces tags to micro-skills for untagged problems.
- `data/problem_skills.json`: a list of tagging records
  `[{"problem_id": "1520D", "micro_skills": ["sk_..."], "confidence": 0.8}]`. Unknown skill ids are ignored.
- `prompts/tagging.md`: used as-is. Optional placeholders: `{{problem_id}} {{name}} {{rating}} {{tags}} {{taxonomy}}`.
  Without placeholders, the taxonomy and problem are appended at the end.
  Note: the Codeforces API gives name, rating and tags but not the statement.
- The demo uses problem ids `best_streak` (Red Team, `buggy_overflow.cpp`) and `fewest_coins`
  (Divergence, `wrong_greedy.cpp`). If your folders use other names, change them in
  `frontend/.env.local` (`NEXT_PUBLIC_DEMO_*`) instead of renaming anything.

## Running

```bash
# Backend (until main.py exists, the Twin can run alone)
cd backend
uvicorn app.twin.dev_app:app --reload --port 8000     # later: uvicorn app.main:app ...
python -m pytest app/twin/tests -q                    # 29 tests

# Tagging (needs OPENAI_API_KEY + OPENAI_MODEL in backend/.env)
python scripts/tag_problems.py --limit 100
python scripts/tag_problems.py --dry-run              # no LLM, CF tags only

# Frontend
cd frontend
npm install
cp .env.example .env.local
npm run dev        # real backend
npm run mock       # mock data, no backend
```

## New since v1

- **Bug Genome** (`GET /twin/{handle}/genome`, shown on the Twin page). Every failed submission is
  sorted by verdict and tests passed: WA on test 1 → *misread*, WA after 1-4 tests → *wrong idea*,
  WA after 5+ tests or hacked → *edge case*, TLE → *too slow*, RE/MLE → *crash*. Shows the dominant
  gene, a 12-month stacked timeline, 90-day trend per gene, and a "Train" link into the Mutator.
- **Red Team attack replay**: results play out line by line in a terminal, and the editor shakes
  when an attack lands. "skip" jumps straight to the full results.
- **Skill radar** on the Twin page (toggle with bars), **animated live spar** on the home page,
  page fade-ins (all respect "reduce motion").
- **`/why`**: the pitch page (problem, agents, loop, comparison, six tracks, audiences, principles).
- **`/status`**: pre-flight checks before presenting (backend endpoints, demo Twin served from cache,
  demo problems and buggy files, g++ run, company data, offline editor).
- **Sample-data fallback**: with `NEXT_PUBLIC_FALLBACK=1`, if the backend is down, times out or
  returns 5xx, the page shows sample data plus a small "showing sample data" notice instead of an
  error. 400/404 errors (like an unknown handle) are still shown as errors.

## Before the demo (DEMO_MODE=1 needs warm caches)

1. While online, open `/twin/<demo handle>` once and run `tag_problems.py`. This fills
   `backend/.cache/cf/` (user + problemset) and `backend/.cache/llm/`.
2. Set `NEXT_PUBLIC_DEMO_HANDLE` in `frontend/.env.local` to the handle you warmed.
3. Restart with `DEMO_MODE=1`. The Twin then serves from cache with no network.
4. Open `/status` and get it green (or at least no red on the demo steps).
5. Monaco is bundled into `public/monaco` at install time, and fonts are system fonts,
   so the frontend needs no internet either.

## Step 5 checklist (integration)

- [ ] Set `NEXT_PUBLIC_USE_MOCKS=0` and open every page against the real backend.
- [ ] `/problems` and `/problems/{id}` return the contract shape (workspace + mutate).
- [ ] `/redteam` test objects have `assumption_id, input, expected, got, verdict, broke`.
- [ ] `/divergence` `divergence_line` is a 1-based line number of the student's code.
- [ ] `/mutate` returns `verified: {tests_run, passed}`.
- [ ] Run the guided demo from the home page: Twin → Red Team → Divergence → Mutator → Company.
- [ ] Any shape mismatch: tell A, don't change the shape on one side only.

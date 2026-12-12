# SPAR frontend

Next.js (App Router) + TypeScript + Tailwind + Monaco + Recharts.

```bash
npm install            # also copies Monaco into public/ so the editor works offline
cp .env.example .env.local
npm run dev            # http://localhost:3000, talks to the backend on :8000
npm run mock           # same UI with built-in mock data, no backend needed
```

| Page | What it shows |
|---|---|
| `/` | Hero, Codeforces handle input, the three agents, "Run the demo" |
| `/twin/[handle]` | Solver Twin: mastery by topic, weakest 5 skills, learning-zone recommendations, micro-skill map |
| `/problem/[id]` | Workspace: statement, C++ editor, Run / Red Team / Divergence, buggy demo code loader |
| `/mutate` | Mutator: base problem + weak skill → verified variant |
| `/company` | Sample-cohort mistake heatmap, top failure patterns, question twists |

`lib/api.ts` is the typed client for every endpoint. `NEXT_PUBLIC_USE_MOCKS=1` swaps in `lib/mocks.ts`.
Buggy demo files are read from `../demo/problems/<id>/` by `app/api/demo-code/[id]`.

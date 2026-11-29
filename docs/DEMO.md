# Live demo runbook (10 minutes)

Suggested structure from the professor: ~3 min problem/data/architecture, ~3 min live app, ~2 min physical design/evaluation, ~1–2 min lessons/questions.

## Prepare

1. `docker compose up --build -d`
2. Visit `http://localhost:8000` and confirm eight categories and populated cards.
3. Demo credentials: `maya / demo12345` (or `leo`, `nova`). Synthetic data only.
4. For the performance evaluation, use a disposable local DB seeded with `--size performance`. Preserve the JSON produced by the index benchmark.

## Walkthrough

1. **Discover:** category Gaming → recent sort → click a card → show multi-table item quantities and derived total.
2. **Recommendation:** scroll to smart suggestions; explain the SQL self-join on `loadout_items` and count-distinct co-occurrences in public kits.
3. **Authenticate:** login as Maya; create a private loadout; select products, quantities, budget. Reopen and edit; switch visibility to public. Private loadout access is owner-only.
4. **Community:** favorite a public kit, post a review, open Saved kits. Show rating and favorites counts.
5. **Insights:** database insights displays live counts, a category breakdown, and top products; explain SQL GROUP BY and SUM.
6. **Physical design:** show `sql/queries.sql` Q1 and composite partial index DDL from `sql/schema.sql`; show actual before/after plans from `evaluation/benchmark_results.json` once benchmark has been run on PostgreSQL.

## Live demo backup

If Docker isn't installed on the presentation machine, use `DATABASE_URL=sqlite:///./loadout_lab.db python scripts/seed.py` and `uvicorn app.main:app --reload`. This supports the UI only; use PostgreSQL for the required optimizer experiment and JSONB demonstration. Do not present SQLite results as PostgreSQL results.

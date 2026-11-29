# Loadout Lab — CSDS 341 Final Project (Fall 2026)

A **standalone** database-first application for creating, discovering, comparing, saving and reviewing curated product “loadouts.” This is a new codebase inspired by the *concept* of the separate [CSDS 393 Loadouts repository](https://github.com/qjackles/Loadouts-393-Project), **not** a fork and not an edit to that repository. No existing source files are copied.

## Quick start — PostgreSQL (recommended for the course)

Requirements: Docker Desktop with Docker Compose (on macOS, Windows or Linux).

```bash
# In this new Loadout-Lab-CSDS341 folder:
docker compose up --build -d
# Open http://localhost:8000
```

The first startup automatically creates all **seven** PostgreSQL tables and loads deterministic synthetic demo data. The database is persisted in its **own named Docker volume** and uses host port **5433**, separate from the source project's typical PostgreSQL port 5432.

Demo user/password: **`maya` / `demo12345`** (also `leo`, `nova`). Do not reuse these credentials outside a local demo. The app is local-only by default (`127.0.0.1:8000`). **No purchased products or live retailer data**: names, prices, authors, reviews and loadouts are reproducible synthetic examples.

Useful commands:

```bash
docker compose ps
docker compose logs -f web
# Run the ten PostgreSQL query examples against the populated database:
docker compose exec -T db psql -U loadout -d loadout_lab < sql/queries.sql
# Stop without destroying data:
docker compose down
# DANGER: deletes the whole separate project database volume and every saved loadout:
docker compose down -v
```

## Alternative — Python-only UI preview (SQLite)

If Docker isn't available, the identical frontend, API and CRUD workflows run with SQLite. **PostgreSQL is the required database for the final optimizer evidence and JSONB-specific query.** SQLite is only a fallback for smoke tests and local previews.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
# If DATABASE_URL is unset, a local SQLite file is used by default.
python scripts/seed.py --size demo
uvicorn app.main:app --reload
# Visit http://127.0.0.1:8000
```

## What the application can do

- Sign up, sign in, and sign out with PBKDF2 password hashing, signed HTTP-only session cookies, and CSRF checks for mutations.
- Browse public loadouts by category, keyword, popularity, recency, rating or total price.
- Build, edit, publish/unpublish and delete owned loadouts with product quantities, optional budget, and notes.
- Keep private loadouts owner-only; save/unsave and review public collections.
- Inspect item prices and dynamically computed subtotals, costs, user favorites, review averages.
- View live SQL analytics and **collaborative recommendation candidates** (product co-occurrence with SQL self-joins).
- Store flexible product details in PostgreSQL **JSONB** (`products.specs`).
- Use a single-origin responsive frontend served by FastAPI: no Node/npm/frontend build is necessary.

## DB architecture & course-specific artifacts

| Requirement | Where |
|---|---|
| Entity/schema diagram; keys; FKs; BCNF/3NF justification | `docs/ERD.md` |
| PostgreSQL CREATE TABLE and index DDL | `sql/schema.sql` (generated with `python scripts/export_schema.py`) |
| 10 representative SQL queries | `sql/queries.sql` |
| Natural-language query → RA/reasoning → SQL | `docs/QUERY_WORKLOAD.md` |
| Reproducible dataset (source: synthetic) | `app/seed.py`, `python scripts/seed.py --size demo` |
| Workload-focused indexes | `app/models.py`, `sql/schema.sql` |
| Evidence-based optimizer study | `scripts/benchmark.py`, `evaluation/` |
| Modern data feature | SQL co-occurrence recommendation endpoint + JSONB specs |
| Working UI / demonstration | `frontend/` and `docs/DEMO.md` |
| Automated tests | `tests/test_api.py` |
| Report outline / limitations | `docs/FINAL_REPORT_DRAFT.md` |

## Evaluation — PostgreSQL required

**Use a disposable local project database.** The following resets *only* Loadout Lab's data, never the original Loadouts repository or DB. Do not use on real data.

```bash
# Build a larger reproducible workload (20,000 loadouts, ~100,000 items):
docker compose exec web python scripts/seed.py --size performance --reset
# Note: --reset DELETES any previously saved demo loadouts in this separate DB.
# Benchmark the category/recent query without and with its partial composite index.
# Respond YES to the safety confirmation:
docker compose exec web python scripts/benchmark.py
# Actual EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) evidence is written locally to:
# evaluation/benchmark_results.json
```

`benchmark.py` temporarily drops the index **inside a transaction**, gathers the baseline, then rolls back to restore it and measures again. It records plan trees, execution times and buffers. Results depend on hardware, cache state, data scale and PostgreSQL's planner: **the benchmark has not been run in this generated package**. Repeat trials for a reliable comparison and insert real numbers in the final report. Run `docker compose exec web python scripts/seed.py --size demo --reset` to return to demo-size data (again wipes the local project's data).

## Unit / integration tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
```

Tests use an isolated in-memory SQLite DB for API behavior and permissions; they are **not** a substitute for a PostgreSQL optimizer test. To check a running PostgreSQL server: `curl http://localhost:8000/api/health` should report `"database":"postgresql"`.

## Implementation notes & limitations

- **Primary database**: PostgreSQL 16 + SQLAlchemy 2.0, Python 3.12/FastAPI, vanilla HTML/CSS/JS frontend. Docker Compose isolates the stack.
- **Synthetic data**: seed 341; demo: 60 users, 240 products, 420 loadouts, plus generated associations. Performance: 300 users, 800 products, 20,000 loadouts; no external licenses or scrape dependencies.
- **Normalization**: Seven tables, composite PKs for two many-to-many relations, FK/unique/check constraints; amounts are integer cents, aggregates are computed, not redundantly stored.
- **Modern data**: `products.specs` is category-flexible PostgreSQL JSONB; recommender produces candidate gear based on distinct co-occurring peer kits (not an ML-trained recommender and not external product retrieval).
- **Physical design**: partial public-loadout category/time index, composite category/price product index, reverse product lookup for association table. Not every column has an index; FKs in PostgreSQL don't automatically create indexes.
- **Privacy/security**: private drafts are excluded from public listing, saved and analytics queries; owner checks before editing/deleting. CSRF protects writes. Local demo credentials and compose secrets are not appropriate for a public deployment. Secure cookies require HTTPS outside localhost; change `SESSION_SECRET` and DB credentials before real use. The app has no rate limiting, email verification, product inventory sync or production-grade admin layer.
- **Data-model caveat**: cross-table category consistency is validated in API transactions, but not by a DB trigger for arbitrary direct SQL inserts; see ERD notes. Index benchmark momentarily locks an index, so run it on a disposable local DB.
- **No invented performance claims**: report draft contains placeholders for required real PostgreSQL results.

## Report & presentation drafts

- Editable report text: `docs/FINAL_REPORT_DRAFT.md`; printable **11-page draft**: `docs/FINAL_REPORT_DRAFT.pdf`.
- Editable **10-slide** deck: `docs/DEMO_PRESENTATION.pptx`; regenerate with `python scripts/make_slides.py` (requires `python-pptx`).
- The report and slides intentionally identify missing PostgreSQL plan measurements and unknown team contributions. **Fill those in before final submission**. Browser end-to-end testing should also be repeated locally because a policy restricted headless browser access in the generation environment.
- Report PDF is generated with Pandoc and WeasyPrint from Markdown and `docs/report.css` (optional developer tools).

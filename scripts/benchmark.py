"""Measure a real PostgreSQL optimization; never manufactures EXPLAIN results.

Run against a disposable LOCAL database with --size performance seed.
The baseline transaction temporarily drops the partial index then ROLLBACK restores it.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import engine

INDEX = "idx_loadouts_public_category_recent"
SQL = """SELECT id, title, created_at FROM loadouts
         WHERE category_id = :category AND visibility = 'public'
         ORDER BY created_at DESC LIMIT 24"""
PLAN_SQL = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + SQL
ROOT = Path(__file__).resolve().parents[1]


def measure(con):
    raw = con.execute(text(PLAN_SQL), {"category": 1}).scalar_one()
    doc = json.loads(raw) if isinstance(raw, str) else raw
    result = doc[0]
    return {"planning_time_ms": result["Planning Time"],
            "execution_time_ms": result["Execution Time"],
            "plan": result["Plan"]}


def main():
    if engine.dialect.name != "postgresql":
        raise SystemExit("Benchmark requires PostgreSQL. Run docker compose up --build -d first.")
    # A disposable development DB is required because DROP INDEX briefly takes a lock.
    answer = input("This temporarily drops an index inside a transaction. LOCAL DEMO DB only. Type YES: ")
    if answer != "YES":
        raise SystemExit("Cancelled; database unchanged.")
    with engine.connect() as con:
        count = con.execute(text("SELECT COUNT(*) FROM loadouts")).scalar_one()
    if count < 3000:
        raise SystemExit(f"Found {count} loadouts. Use --size performance (>=3000) for meaningful measurements.")
    with engine.begin() as con:
        con.execute(text("ANALYZE loadouts"))
    # PostgreSQL DDL is transactional. The rollback restores the index even on error.
    with engine.connect() as con:
        trans = con.begin()
        try:
            con.execute(text(f"DROP INDEX {INDEX}"))
            baseline = measure(con)
        finally:
            trans.rollback()
    with engine.connect() as con:
        indexed = measure(con)
    result = {"run_at": datetime.now(timezone.utc).isoformat(),
              "row_count": count, "query": SQL.strip(), "index": INDEX,
              "baseline_without_index": baseline, "optimized_with_index": indexed,
              "speedup": round(baseline["execution_time_ms"] /
                               max(.000001, indexed["execution_time_ms"]), 3),
              "note": "One uncached EXPLAIN ANALYZE per design; repeat and report variance. "
                      "The optimizer may choose a sequential scan on small/skewed data."}
    (ROOT / "evaluation").mkdir(exist_ok=True)
    outfile = ROOT / "evaluation" / "benchmark_results.json"
    outfile.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(f"Baseline {baseline['execution_time_ms']:.3f} ms; "
          f"indexed {indexed['execution_time_ms']:.3f} ms; "
          f"ratio {result['speedup']}x")
    print(f"Wrote {outfile}")


if __name__ == '__main__':
    main()

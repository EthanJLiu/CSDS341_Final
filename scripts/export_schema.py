import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

"""Generate canonical PostgreSQL DDL from SQLAlchemy models (no DB connection required)."""
from pathlib import Path
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable
from app.db import Base
from app import models  # noqa: F401 - register models

out = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"
dialect = postgresql.dialect()
statements = ["-- Generated from app/models.py; do not edit manually.",
              "-- To apply to an EMPTY PostgreSQL database: psql -f sql/schema.sql", ""]
for table in Base.metadata.sorted_tables:
    statements.append(str(CreateTable(table).compile(dialect=dialect)).strip() + ";\n")
for table in Base.metadata.sorted_tables:
    for idx in table.indexes:
        statements.append(str(CreateIndex(idx).compile(dialect=dialect)).strip() + ";")
out.write_text("\n".join(statements) + "\n", encoding="utf-8")
print(f"Wrote {out}")

# PostgreSQL optimizer evaluation outputs

Run `docker compose exec web python scripts/benchmark.py` after seeding a performance-sized local DB. The command writes actual `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` output to `benchmark_results.json` in this directory.

For the report, document: PostgreSQL version, number of loadouts and loadout_items, hardware, before/after planning and execution time (ms), buffer hits/reads, actual scan and sort nodes, whether the intended partial index was chosen, and limitations. Repeat several times (e.g. five) under similar conditions. Never report fictional benchmark values.

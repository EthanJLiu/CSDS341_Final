# CSDS 341 workload: natural language → relational reasoning → SQL

SQL source of truth: [`../sql/queries.sql`](../sql/queries.sql). The workload is chosen from actual UI actions and analytical questions, not an arbitrary list of CRUD queries.

| ID | Question / use case | Relational operations | Physical-design relevance |
|---|---|---|---|
| Q1 | Newest public gaming loadouts | selection, sort, limit | Partial `(category_id, created_at DESC)` index |
| Q2 | Gaming products under $200 | selection, sort | Composite `(category_id, price_cents)` index |
| Q3 | Line items and prices in a loadout | 3-table join | Composite PK on loadout_items drives lookup |
| Q4 | Most-saved public loadouts | left join, grouping, count | Favorites associative PK, group cost |
| Q5 | Average loadout cost per hobby | CTE, join, SUM/AVG, HAVING | Scan/group-heavy analytical workload |
| Q6 | Co-occurrence recommendations | self-join, CTE, GROUP BY | Inverted item lookup index on product_id |
| Q7 | Highest-rated public kits | join, AVG, HAVING | reviews access patterns |
| Q8 | Unused gaming products | correlated NOT EXISTS | anti-join / indexed association |
| Q9 | Premium photographic products | JSONB containment `@>` | Modern semi-structured feature |
| Q10 | Top creators in each category | CTE, window rank | Analytical reporting |

## Detailed NL → relational algebra/reasoning → SQL examples

**Q1: Newest gaming kits.**
Natural language: “Show 20 newest publicly shared gaming loadouts.”

Relational algebra (extended relational notation with sorting/limiting):

`τ_created_at DESC;20 (π_id,title,created_at (σ_category_id=1 ∧ visibility='public' (LOADOUTS)))`

SQL:

```sql
SELECT id, title, created_at FROM loadouts
WHERE category_id = 1 AND visibility = 'public'
ORDER BY created_at DESC LIMIT 20;
```

Reasoning: `σ` reduces to one category and public visibility. Projection retains just display columns; top-k ordering follows. A partial index can satisfy filtering and ordering at once.

**Q3: What's inside a loadout?**
Natural language: “List quantities and prices for each product in loadout 2.”

Relational algebra (base joined relations, not a stored total):

`π_title, name, brand, quantity, price_cents (σ_loadouts.id=2 (LOADOUTS ⋈_{id=loadout_id} LOADOUT_ITEMS ⋈_{product_id=products.id} PRODUCTS))`

SQL:

```sql
SELECT l.title, p.name, p.brand, li.quantity, p.price_cents,
       li.quantity * p.price_cents AS line_total_cents
FROM loadouts l
JOIN loadout_items li ON li.loadout_id = l.id
JOIN products p ON p.id = li.product_id
WHERE l.id = 2;
```

Reasoning: restrict to one loadout, join association rows to product attributes, compute line totals on demand; avoids redundant stored totals.

**Q4: Which kits are popular?**
Natural language: “Show the public kits with the most favorites, including kits with zero favorites.”

Relational reasoning: select public loadouts; **left outer join** favorites on `loadout_id` (preserves zero-favorite kits); group by kit; count `favorites.user_id`; sort descending. Q4 SQL implements this directly.

**Q6: Recommendations.**
Natural language: “Which products frequently appear alongside the products in this kit in other public kits?”

Relational reasoning: select target kit's product IDs → join the association relation to itself on `loadout_id` → exclude already-owned product IDs → join to public loadouts and category-matched products → group by candidate → count distinct co-occurring loadouts → top-k. See `app/main.py` recommendations endpoint and Q6 SQL.

## Notes on physical design

The professor's assignment asks to measure **at least one workload-driven choice** with `EXPLAIN ANALYZE`. Run `scripts/benchmark.py` on a PostgreSQL **performance-sized** seed. This script compares Q1 with and without the targeted partial index, restores it via rollback, and writes actual plans, timing, and buffer details to `evaluation/benchmark_results.json`. If PostgreSQL uses a sequential scan, report that explicitly rather than claiming an improvement.

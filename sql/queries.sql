-- CSDS 341 representative SQL query workload (10 runnable PostgreSQL queries).
-- All example IDs refer to the deterministic demo/performance seed.
-- Source: self-generated synthetic dataset (scripts/seed.py).

-- Q1. Natural language: Show the 20 newest public gaming loadouts.
-- Workload: category discovery with filter + ORDER BY + LIMIT.
-- Index candidate: idx_loadouts_public_category_recent.
SELECT l.id, l.title, l.created_at
FROM loadouts l
WHERE l.category_id = 1 AND l.visibility = 'public'
ORDER BY l.created_at DESC LIMIT 20;

-- Q2. Find gaming products below $200, cheapest first (filter/order).
SELECT p.id, p.brand, p.name, p.price_cents
FROM products p
WHERE p.category_id = 1 AND p.price_cents <= 20000
ORDER BY p.price_cents, p.name LIMIT 25;

-- Q3. What products and line subtotals comprise loadout 2? (multi-table joins)
SELECT l.title, p.name, p.brand, li.quantity, p.price_cents,
       li.quantity * p.price_cents AS line_total_cents
FROM loadouts l
JOIN loadout_items li ON li.loadout_id = l.id
JOIN products p ON p.id = li.product_id
WHERE l.id = 2
ORDER BY line_total_cents DESC;

-- Q4. Most favorited publicly visible loadouts. (aggregation/outer joins)
SELECT l.id, l.title, c.name AS category, COUNT(f.user_id) AS saves
FROM loadouts l
JOIN categories c ON c.id = l.category_id
LEFT JOIN favorites f ON f.loadout_id = l.id
WHERE l.visibility = 'public'
GROUP BY l.id, c.name
ORDER BY saves DESC, l.id LIMIT 20;

-- Q5. Average loadout cost per category. (CTE + GROUP BY / HAVING)
WITH kit_totals AS (
  SELECT l.id, l.category_id, SUM(li.quantity * p.price_cents) AS total_cents
  FROM loadouts l
  JOIN loadout_items li ON li.loadout_id = l.id
  JOIN products p ON p.id = li.product_id
  WHERE l.visibility = 'public'
  GROUP BY l.id, l.category_id
)
SELECT c.name, COUNT(*) AS public_kits, ROUND(AVG(k.total_cents), 0) AS avg_cost_cents
FROM kit_totals k
JOIN categories c ON c.id = k.category_id
GROUP BY c.id
HAVING COUNT(*) >= 5
ORDER BY avg_cost_cents DESC;

-- Q6. Recommend products commonly appearing with items from loadout 2.
-- Modern data / recommendation candidate generation (self-join + group).
WITH current_items AS (
  SELECT product_id FROM loadout_items WHERE loadout_id = 2
)
SELECT p.id, p.name, COUNT(DISTINCT peer.loadout_id) AS cooccurrence_score
FROM loadout_items src
JOIN loadout_items peer ON peer.loadout_id = src.loadout_id
JOIN loadouts l ON l.id = peer.loadout_id
JOIN products p ON p.id = peer.product_id
WHERE src.product_id IN (SELECT product_id FROM current_items)
  AND peer.product_id NOT IN (SELECT product_id FROM current_items)
  AND l.visibility = 'public'
  AND p.category_id = 2
GROUP BY p.id
ORDER BY cooccurrence_score DESC, p.price_cents
LIMIT 10;

-- Q7. Highest-rated public collections with >= 3 ratings. (HAVING)
SELECT l.id, l.title, ROUND(AVG(r.rating)::numeric, 2) AS avg_rating,
       COUNT(*) AS rating_count
FROM loadouts l
JOIN reviews r ON r.loadout_id = l.id
WHERE l.visibility = 'public'
GROUP BY l.id
HAVING COUNT(*) >= 3
ORDER BY avg_rating DESC, rating_count DESC LIMIT 20;

-- Q8. Which gaming products have never been used in public loadouts?
-- Demonstrates NOT EXISTS / correlated subquery.
SELECT p.id, p.name
FROM products p
WHERE p.category_id = 1
  AND NOT EXISTS (
    SELECT 1 FROM loadout_items li
    JOIN loadouts l ON l.id = li.loadout_id
    WHERE li.product_id = p.id AND l.visibility = 'public'
  )
ORDER BY p.name;

-- Q9. Modern PostgreSQL JSONB: find premium-tier photographic products.
-- JSONB flexibility avoids creating sparse columns per equipment category.
SELECT p.name, p.brand, p.specs ->> 'finish' AS finish, p.price_cents
FROM products p
WHERE p.category_id = 2 AND p.specs @> '{"tier":"Pro"}'::jsonb
ORDER BY p.price_cents LIMIT 15;

-- Q10. Top community creators per category, with a window ranking.
WITH creator_counts AS (
 SELECT c.name AS category, u.display_name AS creator, COUNT(*) AS kits
 FROM loadouts l JOIN users u ON u.id = l.owner_id
 JOIN categories c ON c.id = l.category_id
 WHERE l.visibility = 'public'
 GROUP BY c.name, u.id
), ranked AS (
 SELECT category, creator, kits,
        DENSE_RANK() OVER (PARTITION BY category ORDER BY kits DESC) AS category_rank
 FROM creator_counts
)
SELECT category, creator, kits, category_rank FROM ranked
WHERE category_rank <= 3 ORDER BY category, category_rank, creator;

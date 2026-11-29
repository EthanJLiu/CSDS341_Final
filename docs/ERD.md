# Conceptual ER diagram and relational schema

```mermaid
erDiagram
    USERS ||--o{ LOADOUTS : owns
    USERS ||--o{ FAVORITES : saves
    USERS ||--o{ REVIEWS : writes
    CATEGORIES ||--o{ LOADOUTS : classifies
    CATEGORIES ||--o{ PRODUCTS : classifies
    LOADOUTS ||--|{ LOADOUT_ITEMS : contains
    PRODUCTS ||--o{ LOADOUT_ITEMS : appears_in
    LOADOUTS ||--o{ FAVORITES : receives
    LOADOUTS ||--o{ REVIEWS : receives
    USERS { int id PK string username UK string display_name string password_hash timestamp joined_at }
    CATEGORIES { int id PK string slug UK string name UK string icon string accent string description }
    PRODUCTS { int id PK int category_id FK string name string brand int price_cents string availability jsonb specs }
    LOADOUTS { int id PK int owner_id FK int category_id FK string title text description string visibility int budget_cents timestamp created_at timestamp updated_at }
    LOADOUT_ITEMS { int loadout_id PK,FK int product_id PK,FK int quantity string note }
    FAVORITES { int user_id PK,FK int loadout_id PK,FK timestamp created_at }
    REVIEWS { int id PK int user_id FK int loadout_id FK int rating string comment timestamp created_at }
```

## Relations / candidate keys

- `users(id PK, username UNIQUE, display_name, password_hash, joined_at)`. Candidate keys: `id`, `username`.
- `categories(id PK, slug UNIQUE, name UNIQUE, icon, accent, description)`. Candidate keys: `id`, `slug`, `name`.
- `products(id PK, category_id FK → categories.id, name, brand, price_cents, availability, specs JSONB)`. Candidate key: `id`.
- `loadouts(id PK, owner_id FK → users.id, category_id FK → categories.id, title, description, visibility, budget_cents, created_at, updated_at)`. Candidate key: `id`.
- `loadout_items(loadout_id FK → loadouts.id, product_id FK → products.id, quantity, note)`. Candidate key and PK: `(loadout_id, product_id)`.
- `favorites(user_id FK → users.id, loadout_id FK → loadouts.id, created_at)`. Candidate key and PK: `(user_id, loadout_id)`.
- `reviews(id PK, user_id FK → users.id, loadout_id FK → loadouts.id, rating, comment, created_at)`. Candidate keys: `id`, `(user_id,loadout_id)`.

## Important FDs and normalization

Each entity has `PK → all non-key attributes`; alternate unique keys (usernames, category slugs/names, review author/loadout) also determine the remaining attributes. In associative entities, `(loadout_id, product_id) → quantity, note` and `(user_id, loadout_id) → created_at` (favorites). Every determinant is a superkey, so these relations meet **BCNF**, subject to the chosen interpretation of `products.specs` as an application-level JSON object rather than decomposed attributes. This deliberate semi-structured JSONB attribute is a tradeoff for category-specific specifications; it is not used to encode relational joins or hide independent entities.

`loadouts` does **not** persist `item_count`, `total_cents`, average rating or favorite count. They are derived with GROUP BY queries; this avoids update anomalies when quantities, product prices, favorites or reviews change.

## Constraints and referential actions

- No duplicate product in a given loadout; quantity 1–99.
- No duplicate favorite per user/loadout; no duplicate review per user/loadout; rating 1–5.
- Product price and loadout budget are nonnegative integer cents.
- Visibility constrained to `public/private`; product availability to `in_stock/limited/unknown`.
- Deleting a loadout cascades to items, favorites, reviews. Deleting a referenced product/user/category is restricted appropriately; user deletion endpoints are not exposed.
- Cross-table rule “product must match loadout category” is checked by the API in a single transaction. For enforcement against **direct SQL writers**, add a PostgreSQL trigger or alter the model to carry category keys into the association table; documented limitation.

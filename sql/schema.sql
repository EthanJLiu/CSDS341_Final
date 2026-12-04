-- Generated from app/models.py; do not edit manually.
-- To apply to an EMPTY PostgreSQL database: psql -f sql/schema.sql

CREATE TABLE categories (
	id SERIAL NOT NULL, 
	slug VARCHAR(40) NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	icon VARCHAR(12) NOT NULL, 
	accent VARCHAR(7) NOT NULL, 
	description VARCHAR(200) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug), 
	UNIQUE (name)
);

CREATE TABLE users (
	id SERIAL NOT NULL, 
	username VARCHAR(32) NOT NULL, 
	display_name VARCHAR(80) NOT NULL, 
	password_hash VARCHAR(256) NOT NULL, 
	joined_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username)
);

CREATE TABLE loadouts (
	id SERIAL NOT NULL, 
	owner_id INTEGER NOT NULL, 
	category_id INTEGER NOT NULL, 
	title VARCHAR(100) NOT NULL, 
	description TEXT NOT NULL, 
	visibility VARCHAR(8) NOT NULL, 
	budget_cents INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_loadouts_visibility CHECK (visibility IN ('public', 'private')), 
	CONSTRAINT ck_loadouts_budget CHECK (budget_cents IS NULL OR budget_cents >= 0), 
	FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE RESTRICT, 
	FOREIGN KEY(category_id) REFERENCES categories (id) ON DELETE RESTRICT
);

CREATE TABLE products (
	id SERIAL NOT NULL, 
	category_id INTEGER NOT NULL, 
	name VARCHAR(140) NOT NULL, 
	brand VARCHAR(80) NOT NULL, 
	price_cents INTEGER NOT NULL, 
	availability VARCHAR(16) NOT NULL, 
	specs JSONB NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_products_nonnegative_price CHECK (price_cents >= 0), 
	CONSTRAINT ck_products_availability CHECK (availability IN ('in_stock', 'limited', 'unknown')), 
	FOREIGN KEY(category_id) REFERENCES categories (id) ON DELETE RESTRICT
);

CREATE TABLE favorites (
	user_id INTEGER NOT NULL, 
	loadout_id INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (user_id, loadout_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(loadout_id) REFERENCES loadouts (id) ON DELETE CASCADE
);

CREATE TABLE loadout_items (
	loadout_id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	note VARCHAR(280) NOT NULL, 
	PRIMARY KEY (loadout_id, product_id), 
	CONSTRAINT ck_items_quantity CHECK (quantity BETWEEN 1 AND 99), 
	FOREIGN KEY(loadout_id) REFERENCES loadouts (id) ON DELETE CASCADE, 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE RESTRICT
);

CREATE TABLE reviews (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	loadout_id INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	comment VARCHAR(600) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_review_author_loadout UNIQUE (user_id, loadout_id), 
	CONSTRAINT ck_review_rating CHECK (rating BETWEEN 1 AND 5), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(loadout_id) REFERENCES loadouts (id) ON DELETE CASCADE
);

CREATE INDEX idx_loadouts_public_category_recent 
	ON loadouts (category_id, created_at DESC) 
	WHERE visibility = 'public';
	
CREATE INDEX idx_products_category_price ON products (category_id, price_cents);
CREATE INDEX idx_loadout_items_product ON loadout_items (product_id);

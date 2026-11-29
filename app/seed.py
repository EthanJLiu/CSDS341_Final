"""Deterministic, fully synthetic product/user/loadout dataset. No external data licenses."""
import argparse
import random
from datetime import datetime, timedelta, timezone
from sqlalchemy import insert, select, text
from .db import Base, SessionLocal, engine
from .models import Category, Favorite, Loadout, LoadoutItem, Product, Review, User
from .security import hash_password

CATEGORIES = [
    ("gaming", "Gaming", "🎮", "#8D83FE", "PC, console and streaming setups"),
    ("photography", "Photography", "📷", "#F39B78", "Cameras, lenses and creator gear"),
    ("hiking", "Hiking", "🥾", "#70BD9C", "Outdoor essentials and trail kits"),
    ("desk", "Desk Setup", "🖥️", "#6DAEE8", "Workspaces, peripherals and productivity"),
    ("music", "Music", "🎧", "#DDA6DC", "Listening, production and performance"),
    ("fitness", "Fitness", "🏋️", "#E6C270", "Training and recovery equipment"),
    ("travel", "Travel", "🧳", "#A8C6E7", "Carry-on and destination essentials"),
    ("cycling", "Cycling", "🚴", "#DD9375", "Road and commuter riding gear"),
]
CATALOG = [
    ["Mechanical Keyboard", "Wireless Mouse", "Gaming Headset", "Monitor", "Controller", "Capture Card", "Microphone", "Graphics Dock", "Mousepad", "Desk Mat", "Webcam", "LED Light Bar"],
    ["Mirrorless Camera", "Prime Lens", "Telephoto Lens", "Tripod", "Camera Backpack", "SD Card", "Polarizing Filter", "Light Panel", "Camera Strap", "Portable Flash", "Gimbal", "Battery Grip"],
    ["Trail Backpack", "Trekking Poles", "Rain Shell", "Hiking Boots", "Water Filter", "Headlamp", "Insulated Bottle", "First Aid Kit", "Compass", "Merino Base Layer", "Sleeping Pad", "Trail Stove"],
    ["Ergonomic Chair", "Monitor Arm", "Laptop Stand", "Mechanical Keyboard", "USB-C Hub", "Task Lamp", "Desk Mat", "Webcam", "Portable SSD", "Noise-Canceling Headphones", "Foot Rest", "Monitor"],
    ["Studio Headphones", "Audio Interface", "Dynamic Microphone", "MIDI Keyboard", "Studio Monitors", "Pop Filter", "Guitar Pedal", "XLR Cable", "Portable Recorder", "Headphone Amp", "Controller", "Microphone Stand"],
    ["Training Shoes", "Yoga Mat", "Resistance Bands", "Dumbbell Set", "Smart Watch", "Foam Roller", "Protein Shaker", "Kettlebell", "Jump Rope", "Gym Bag", "Pull-Up Bar", "Heart Rate Strap"],
    ["Carry-On Suitcase", "Travel Backpack", "Packing Cubes", "Power Bank", "Universal Adapter", "Passport Wallet", "Travel Pillow", "Toiletry Kit", "Water Bottle", "Compression Socks", "Luggage Tracker", "Organizer Pouch"],
    ["Road Helmet", "Bike Light", "Floor Pump", "Cycling Jersey", "Repair Multi-Tool", "Water Bottle Cage", "GPS Computer", "Bike Lock", "Saddle Bag", "Cycling Gloves", "Mini Pump", "Bike Bell"],
]
BRANDS = ["Northline", "Arcwell", "Kite Labs", "Osprey & Oak", "Summit", "Forma", "Vanta", "Nexus", "Orion", "Evergreen"]
QUALIFIERS = ["Core", "Pro", "Lite", "Studio", "Air", "Ultra", "Essential", "Max", "Neo", "Plus"]
TITLES = [
    ["Midnight Battlestation", "Competitive Edge Kit", "Cozy Console Corner", "Streamer Essentials", "Portable Gaming Setup"],
    ["Creator's Field Kit", "Golden Hour Essentials", "Travel Photo Studio", "Minimal Portrait Setup", "Street Photography Bag"],
    ["Trail Ready Essentials", "Weekend Summit Pack", "First Hike Favorites", "Four-Season Trail Kit", "Ultralight Explorer"],
    ["The Focus Station", "Minimalist Workspace", "Deep Work Desk", "Remote Work Essentials", "Creative Corner"],
    ["Home Studio Starter", "Late Night Listening", "Bedroom Producer Kit", "Clean Audio Chain", "Portable Jam Session"],
    ["Everyday Strength Kit", "At-Home Training", "Morning Mobility", "Weekend Athlete", "Gym Bag Essentials"],
    ["One-Bag Traveler", "Weekend Getaway", "Carry-On Only", "Digital Nomad Pack", "Long Haul Comfort"],
    ["Weekend Road Ride", "City Commute Kit", "All Weather Ride", "Road Cycling Essentials", "Dawn Patrol"],
]
DESCRIPTIONS = [
    "A thoughtful kit that balances performance, longevity, and value.",
    "Everything I reach for when I want a reliable setup without the clutter.",
    "A practical set of favorites built for everyday adventures.",
    "My current essentials, with a focus on comfort and a clean aesthetic.",
    "A versatile setup that leaves room for future upgrades.",
]
COMMENTS = ["Really thoughtful selection!", "Great mix of price and utility.",
            "This gave me ideas for my own build.", "Practical and easy to customize.",
            "Love the overall setup.", "Worth saving for later."]


def batches(rows, n=2500):
    for i in range(0, len(rows), n):
        yield rows[i:i + n]


def seed(size="demo", reset=False):
    rng = random.Random(341)
    config = {"demo": (60, 240, 420, 1000, 720),
              "performance": (300, 800, 20000, 36000, 24000)}
    users_n, products_n, loadouts_n, favorites_n, reviews_n = config[size]
    if reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)):
            print("Database already populated; skipping seed. Use --reset to replace local demo data.")
            return
        now = datetime.now(timezone.utc)
        categories = [{"id": i + 1, "slug": row[0], "name": row[1], "icon": row[2],
                       "accent": row[3], "description": row[4]} for i, row in enumerate(CATEGORIES)]
        db.execute(insert(Category), categories)

        # Only fictitious names and brands. Password shared deliberately for local demo accounts.
        sample_pass_hash = hash_password("demo12345")
        people = []
        for i in range(users_n):
            handle = ["maya", "leo", "nova"][i] if i < 3 else f"member{i + 1:03}"
            display = ["Maya Chen", "Leo Rivera", "Nova Ellis"][i] if i < 3 else f"Community Member {i + 1:03}"
            people.append({"id": i + 1, "username": handle, "display_name": display,
                           "password_hash": sample_pass_hash,
                           "joined_at": now - timedelta(days=rng.randint(3, 620))})
        db.execute(insert(User), people)

        products = []
        by_category = {i: [] for i in range(1, 9)}
        for n in range(products_n):
            cat = n % 8 + 1
            local = n // 8
            name = CATALOG[cat - 1][local % len(CATALOG[cat - 1])]
            label = f"{QUALIFIERS[(local // 2) % len(QUALIFIERS)]} {name} {local // len(CATALOG[cat - 1]) + 1}"
            price = rng.randint(1800, 68000) * (2 if cat in (1, 2, 4) and rng.random() < 0.3 else 1)
            product_id = n + 1
            by_category[cat].append(product_id)
            products.append({"id": product_id, "category_id": cat, "name": label,
                             "brand": BRANDS[(local + cat) % len(BRANDS)],
                             "price_cents": int(price // 100 * 100 + 99),
                             "availability": rng.choices(["in_stock", "limited", "unknown"], [8, 1, 1])[0],
                             "specs": {"tier": QUALIFIERS[(local // 2) % len(QUALIFIERS)],
                                       "finish": ["Graphite", "Natural", "Silver", "Black"][local % 4],
                                       "warranty_years": [1, 2, 3][local % 3]}})
        for batch in batches(products):
            db.execute(insert(Product), batch)

        loadouts = []
        items = []
        for i in range(loadouts_n):
            category_id = i % 8 + 1
            owner_id = i % users_n + 1
            title = TITLES[category_id - 1][(i // 8) % len(TITLES[category_id - 1])]
            if i >= 40:
                title += f" • Edition {i // 40 + 1}"
            date = now - timedelta(days=rng.randint(0, 360), hours=rng.randint(0, 23))
            public = (i % 13 != 0)
            loadouts.append({"id": i + 1, "owner_id": owner_id, "category_id": category_id,
                             "title": title, "description": DESCRIPTIONS[i % len(DESCRIPTIONS)],
                             "visibility": "public" if public else "private",
                             "budget_cents": rng.choice([None, 65000, 90000, 150000, 230000]),
                             "created_at": date, "updated_at": date})
            candidates = by_category[category_id]
            # Templates have recurring core products, producing meaningful co-occurrence.
            nitems = min(len(candidates), rng.randint(3, 7))
            anchors = candidates[(i // 8) % min(5, len(candidates))]
            chosen = [anchors] + rng.sample([p for p in candidates if p != anchors], nitems - 1)
            for product_id in chosen:
                items.append({"loadout_id": i + 1, "product_id": product_id,
                              "quantity": 2 if rng.random() < .08 else 1,
                              "note": rng.choice(["", "Favorite piece", "Easy upgrade later", "Daily driver"])})
        for batch in batches(loadouts):
            db.execute(insert(Loadout), batch)
        for batch in batches(items):
            db.execute(insert(LoadoutItem), batch)
        print(f"Generated {len(loadouts)} loadouts and {len(items)} loadout_items")

        # Uniqueness is enforced in both generation and database constraints.
        public_ids = [l["id"] for l in loadouts if l["visibility"] == "public"]
        fav_pairs = set()
        while len(fav_pairs) < min(favorites_n, users_n * len(public_ids)):
            fav_pairs.add((rng.randint(1, users_n), rng.choice(public_ids)))
        for batch in batches([{"user_id": u, "loadout_id": l, "created_at": now}
                              for u, l in sorted(fav_pairs)]):
            db.execute(insert(Favorite), batch)
        review_pairs = set()
        while len(review_pairs) < min(reviews_n, users_n * len(public_ids)):
            review_pairs.add((rng.randint(1, users_n), rng.choice(public_ids)))
        reviews = [{"id": i + 1, "user_id": u, "loadout_id": l,
                    "rating": rng.choices([1, 2, 3, 4, 5], [1, 2, 6, 15, 20])[0],
                    "comment": COMMENTS[i % len(COMMENTS)], "created_at": now}
                   for i, (u, l) in enumerate(sorted(review_pairs))]
        for batch in batches(reviews):
            db.execute(insert(Review), batch)
        db.commit()
        if engine.dialect.name == "postgresql":
            # Explicit synthetic IDs bypass SERIAL sequences; synchronize for live CRUD.
            for table in ["users", "categories", "products", "loadouts", "reviews"]:
                db.execute(text(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                                f"(SELECT MAX(id) FROM {table}), true)"))
            db.commit()
    print(f"Seeded {size}: {users_n} users, {products_n} products, {loadouts_n} loadouts, "
          f"{len(fav_pairs)} favorites, {len(review_pairs)} reviews.")
    print("Demo sign-in: maya / demo12345 (also leo and nova). Data is synthetic.")


def main():
    parser = argparse.ArgumentParser(description="Seed Loadout Lab with reproducible synthetic data")
    parser.add_argument("--size", choices=["demo", "performance"], default="demo")
    parser.add_argument("--reset", action="store_true", help="DELETES all existing database data")
    args = parser.parse_args()
    seed(args.size, args.reset)


if __name__ == "__main__":
    main()

"""Same-origin API + static UI. Database operations use SQLAlchemy 2.0 + PostgreSQL."""
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, desc, func, or_, select
from sqlalchemy.orm import Session, aliased
from starlette.middleware.sessions import SessionMiddleware

from .db import Base, engine, get_db
from .models import Category, Favorite, Loadout, LoadoutItem, Product, Review, User, now_utc
from .schemas import LoadoutIn, LoginIn, RegisterIn, ReviewIn
from .security import (get_optional_user, hash_password, public_user,
                       require_csrf, require_user, verify_password)

ROOT = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(application: FastAPI):
    # SQL schema generated from these models is also supplied in sql/schema.sql.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Loadout Lab — CSDS 341", version="1.0", lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET", "local-demo-only-change-for-deployment"),
    same_site="lax",
    https_only=os.getenv("COOKIE_SECURE", "false").lower() == "true",
    max_age=60 * 60 * 24 * 7,
)
app.mount("/assets", StaticFiles(directory=ROOT / "frontend"), name="assets")


def category_info(c: Category):
    return {"id": c.id, "name": c.name, "slug": c.slug, "icon": c.icon,
            "accent": c.accent, "description": c.description}


def product_info(p: Product):
    return {"id": p.id, "category_id": p.category_id, "name": p.name,
            "brand": p.brand, "price_cents": p.price_cents,
            "availability": p.availability, "specs": p.specs}


def require_visible(db: Session, request: Request, loadout_id: int):
    loadout = db.get(Loadout, loadout_id)
    current = get_optional_user(request, db)
    if not loadout or (loadout.visibility == "private" and
                       (not current or current.id != loadout.owner_id)):
        raise HTTPException(status_code=404, detail="Loadout not found.")
    return loadout, current


def details(db: Session, loadout: Loadout, current: User | None = None):
    pairs = (db.execute(select(LoadoutItem, Product)
             .join(Product, Product.id == LoadoutItem.product_id)
             .where(LoadoutItem.loadout_id == loadout.id)
             .order_by(LoadoutItem.product_id)).all())
    items = [{**product_info(p), "quantity": li.quantity, "note": li.note,
              "subtotal_cents": p.price_cents * li.quantity} for li, p in pairs]
    favorites_count = db.scalar(select(func.count()).select_from(Favorite).where(Favorite.loadout_id == loadout.id)) or 0
    reviews = db.execute(select(Review, User).join(User, Review.user_id == User.id)
                         .where(Review.loadout_id == loadout.id)
                         .order_by(Review.created_at.desc()).limit(30)).all()
    average = db.scalar(select(func.avg(Review.rating)).where(Review.loadout_id == loadout.id))
    saved = bool(current and db.get(Favorite, (current.id, loadout.id)))
    return {
        "id": loadout.id, "title": loadout.title, "description": loadout.description,
        "visibility": loadout.visibility, "category": category_info(loadout.category),
        "owner": public_user(loadout.owner), "owner_id": loadout.owner_id,
        "budget_cents": loadout.budget_cents, "created_at": loadout.created_at.isoformat(),
        "updated_at": loadout.updated_at.isoformat(),
        "items": items, "item_count": sum(i["quantity"] for i in items),
        "total_cents": sum(i["subtotal_cents"] for i in items),
        "favorite_count": favorites_count, "is_favorited": saved,
        "average_rating": round(float(average), 1) if average is not None else None,
        "reviews": [{"id": r.id, "user_id": r.user_id, "author": u.display_name,
                     "rating": r.rating, "comment": r.comment, "created_at": r.created_at.isoformat()}
                    for r, u in reviews],
        "can_edit": bool(current and current.id == loadout.owner_id),
    }


def validate_payload(db: Session, payload: LoadoutIn):
    category = db.get(Category, payload.category_id)
    if not category:
        raise HTTPException(status_code=422, detail="Select a valid category.")
    ids = [i.product_id for i in payload.items]
    products = db.scalars(select(Product).where(Product.id.in_(ids))).all()
    if len(products) != len(ids):
        raise HTTPException(status_code=422, detail="One or more products do not exist.")
    if any(p.category_id != payload.category_id for p in products):
        raise HTTPException(status_code=422, detail="Products must belong to the loadout's category.")


@app.get("/")
def index():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "database": engine.dialect.name}


@app.get("/api/session")
def session_info(request: Request, db: Session = Depends(get_db)):
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(32)
    return {"user": public_user(get_optional_user(request, db)), "csrf": request.session["csrf"]}


@app.post("/api/register", status_code=201)
def register(payload: RegisterIn, request: Request, db: Session = Depends(get_db)):
    require_csrf(request)
    username = payload.username.lower()
    if db.scalar(select(User.id).where(User.username == username)):
        raise HTTPException(status_code=409, detail="Username already taken.")
    user = User(username=username, display_name=payload.display_name.strip(),
                password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    request.session.clear()
    request.session["uid"] = user.id
    request.session["csrf"] = secrets.token_urlsafe(32)
    return {"user": public_user(user)}


@app.post("/api/login")
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    require_csrf(request)
    user = db.scalar(select(User).where(User.username == payload.username.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    request.session.clear()
    request.session["uid"] = user.id
    request.session["csrf"] = secrets.token_urlsafe(32)
    return {"user": public_user(user)}


@app.post("/api/logout")
def logout(request: Request):
    require_csrf(request)
    request.session.clear()
    request.session["csrf"] = secrets.token_urlsafe(32)
    return {"ok": True}


@app.get("/api/categories")
def categories(db: Session = Depends(get_db)):
    product_counts = (select(Product.category_id, func.count().label("n"))
                      .group_by(Product.category_id).subquery())
    public_counts = (select(Loadout.category_id, func.count().label("n"))
                     .where(Loadout.visibility == "public")
                     .group_by(Loadout.category_id).subquery())
    rows = db.execute(select(Category, func.coalesce(product_counts.c.n, 0),
                             func.coalesce(public_counts.c.n, 0))
                      .outerjoin(product_counts, product_counts.c.category_id == Category.id)
                      .outerjoin(public_counts, public_counts.c.category_id == Category.id)
                      .order_by(Category.id)).all()
    return [{**category_info(c), "product_count": pc, "loadout_count": lc} for c, pc, lc in rows]


@app.get("/api/products")
def products(category_id: int | None = None, search: str = "",
             max_price_cents: int | None = Query(None, ge=0),
             limit: int = Query(80, ge=1, le=150), db: Session = Depends(get_db)):
    q = select(Product)
    if category_id is not None:
        q = q.where(Product.category_id == category_id)
    if search.strip():
        pattern = f"%{search.strip()[:80]}%"
        q = q.where(or_(Product.name.ilike(pattern), Product.brand.ilike(pattern)))
    if max_price_cents is not None:
        q = q.where(Product.price_cents <= max_price_cents)
    return [product_info(p) for p in db.scalars(q.order_by(Product.name).limit(limit))]


@app.get("/api/loadouts")
def loadouts(request: Request, category: str | None = None,
             search: str = "", sort: str = "trending",
             max_total_cents: int | None = Query(None, ge=0),
             mine: bool = False, favorites_only: bool = False,
             page: int = Query(1, ge=1), limit: int = Query(12, ge=1, le=60),
             db: Session = Depends(get_db)):
    current = get_optional_user(request, db)
    if (mine or favorites_only) and not current:
        raise HTTPException(status_code=401, detail="Sign in to see your collection.")
    totals = (select(LoadoutItem.loadout_id.label("lid"),
                     func.sum(LoadoutItem.quantity * Product.price_cents).label("total"),
                     func.sum(LoadoutItem.quantity).label("item_count"))
              .join(Product, Product.id == LoadoutItem.product_id)
              .group_by(LoadoutItem.loadout_id).subquery())
    saved = (select(Favorite.loadout_id.label("lid"), func.count().label("n"))
             .group_by(Favorite.loadout_id).subquery())
    ratings = (select(Review.loadout_id.label("lid"), func.avg(Review.rating).label("rating"),
                      func.count().label("n"))
               .group_by(Review.loadout_id).subquery())
    item_sum = func.coalesce(totals.c.total, 0)
    fav_sum = func.coalesce(saved.c.n, 0)
    q = (select(Loadout, User.display_name, Category.name, Category.icon, Category.accent,
                item_sum.label("total"), func.coalesce(totals.c.item_count, 0).label("items"),
                fav_sum.label("favorites"), ratings.c.rating)
         .join(User, User.id == Loadout.owner_id)
         .join(Category, Category.id == Loadout.category_id)
         .outerjoin(totals, totals.c.lid == Loadout.id)
         .outerjoin(saved, saved.c.lid == Loadout.id)
         .outerjoin(ratings, ratings.c.lid == Loadout.id))
    if mine:
        q = q.where(Loadout.owner_id == current.id)
    else:
        q = q.where(Loadout.visibility == "public")
    if favorites_only:
        q = q.join(Favorite, (Favorite.loadout_id == Loadout.id) & (Favorite.user_id == current.id))
    if category:
        q = q.where(Category.slug == category)
    if search.strip():
        pattern = f"%{search.strip()[:80]}%"
        q = q.where(or_(Loadout.title.ilike(pattern), Loadout.description.ilike(pattern),
                        User.display_name.ilike(pattern)))
    if max_total_cents is not None:
        q = q.where(item_sum <= max_total_cents)
    sorters = {
        "trending": (desc(fav_sum), desc(Loadout.created_at)),
        "recent": (desc(Loadout.created_at),),
        "budget": (item_sum.asc(),),
        "rating": (ratings.c.rating.desc().nullslast(), desc(fav_sum)),
    }
    if sort not in sorters:
        raise HTTPException(status_code=422, detail="Unsupported sort order.")
    rows = db.execute(q.order_by(*sorters[sort], Loadout.id.desc())
                      .offset((page - 1) * limit).limit(limit + 1)).all()
    results = []
    for l, author, category_name, icon, accent, total, count, fav_count, rating in rows[:limit]:
        results.append({"id": l.id, "title": l.title, "description": l.description,
                        "visibility": l.visibility, "category": category_name,
                        "category_slug": l.category.slug, "icon": icon, "accent": accent,
                        "owner": author, "owner_id": l.owner_id,
                        "total_cents": int(total), "item_count": int(count),
                        "favorites": int(fav_count),
                        "average_rating": round(float(rating), 1) if rating is not None else None,
                        "created_at": l.created_at.isoformat()})
    return {"results": results, "page": page, "has_more": len(rows) > limit}


@app.get("/api/loadouts/{loadout_id}")
def loadout_detail(loadout_id: int, request: Request, db: Session = Depends(get_db)):
    loadout, current = require_visible(db, request, loadout_id)
    return details(db, loadout, current)


@app.post("/api/loadouts", status_code=201)
def create_loadout(payload: LoadoutIn, request: Request, db: Session = Depends(get_db)):
    require_csrf(request)
    user = require_user(request, db)
    validate_payload(db, payload)
    loadout = Loadout(owner_id=user.id, title=payload.title.strip(),
                      description=payload.description.strip(), category_id=payload.category_id,
                      visibility=payload.visibility, budget_cents=payload.budget_cents)
    loadout.items = [LoadoutItem(product_id=i.product_id, quantity=i.quantity, note=i.note)
                     for i in payload.items]
    db.add(loadout)
    db.commit()
    db.refresh(loadout)
    return details(db, loadout, user)


@app.put("/api/loadouts/{loadout_id}")
def edit_loadout(loadout_id: int, payload: LoadoutIn, request: Request,
                 db: Session = Depends(get_db)):
    require_csrf(request)
    user = require_user(request, db)
    loadout = db.get(Loadout, loadout_id)
    if not loadout or loadout.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Loadout not found or not owned by you.")
    validate_payload(db, payload)
    loadout.title = payload.title.strip()
    loadout.description = payload.description.strip()
    loadout.category_id = payload.category_id
    loadout.visibility = payload.visibility
    loadout.budget_cents = payload.budget_cents
    loadout.updated_at = now_utc()
    # Composite primary key prevents duplicates; replacement is transactional.
    db.execute(delete(LoadoutItem).where(LoadoutItem.loadout_id == loadout_id))
    db.flush()
    for item in payload.items:
        db.add(LoadoutItem(loadout_id=loadout_id, product_id=item.product_id,
                           quantity=item.quantity, note=item.note))
    db.commit()
    db.expire_all()
    return details(db, db.get(Loadout, loadout_id), user)


@app.delete("/api/loadouts/{loadout_id}")
def delete_loadout(loadout_id: int, request: Request, db: Session = Depends(get_db)):
    require_csrf(request)
    user = require_user(request, db)
    loadout = db.get(Loadout, loadout_id)
    if not loadout or loadout.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Loadout not found or not owned by you.")
    db.delete(loadout)
    db.commit()
    return {"ok": True}


@app.post("/api/loadouts/{loadout_id}/favorite")
def toggle_favorite(loadout_id: int, request: Request, db: Session = Depends(get_db)):
    require_csrf(request)
    user = require_user(request, db)
    loadout, _ = require_visible(db, request, loadout_id)
    if loadout.visibility != "public":
        raise HTTPException(status_code=403, detail="Private loadouts cannot be saved to public favorites.")
    favorite = db.get(Favorite, (user.id, loadout.id))
    if favorite:
        db.delete(favorite)
    else:
        db.add(Favorite(user_id=user.id, loadout_id=loadout.id))
    db.commit()
    return {"is_favorited": favorite is None}


@app.post("/api/loadouts/{loadout_id}/review")
def review_loadout(loadout_id: int, payload: ReviewIn, request: Request,
                   db: Session = Depends(get_db)):
    require_csrf(request)
    user = require_user(request, db)
    loadout, _ = require_visible(db, request, loadout_id)
    if loadout.visibility != "public":
        raise HTTPException(status_code=403, detail="Reviews are only available for public loadouts.")
    review = db.scalar(select(Review).where(Review.user_id == user.id, Review.loadout_id == loadout_id))
    if not review:
        review = Review(user_id=user.id, loadout_id=loadout_id)
    review.rating = payload.rating
    review.comment = payload.comment.strip()
    db.add(review)
    db.commit()
    return {"ok": True}


@app.get("/api/loadouts/{loadout_id}/recommendations")
def recommendations(loadout_id: int, request: Request, db: Session = Depends(get_db)):
    """SQL-based collaborative candidate generation via product co-occurrence."""
    loadout, _ = require_visible(db, request, loadout_id)
    own_ids = db.scalars(select(LoadoutItem.product_id).where(LoadoutItem.loadout_id == loadout_id)).all()
    if not own_ids:
        return []
    a, b = aliased(LoadoutItem), aliased(LoadoutItem)
    q = (select(Product, func.count(func.distinct(b.loadout_id)).label("score"))
         .select_from(a)
         .join(b, (a.loadout_id == b.loadout_id) & (a.product_id != b.product_id))
         .join(Loadout, Loadout.id == b.loadout_id)
         .join(Product, Product.id == b.product_id)
         .where(a.product_id.in_(own_ids), b.product_id.not_in(own_ids),
                Loadout.visibility == "public", Product.category_id == loadout.category_id)
         .group_by(Product.id)
         .order_by(desc("score"), Product.price_cents).limit(6))
    rows = db.execute(q).all()
    if not rows:  # cold-start fallback when no other public loadout overlaps
        rows = [(p, 0) for p in db.scalars(select(Product)
                .where(Product.category_id == loadout.category_id, Product.id.not_in(own_ids))
                .order_by(Product.price_cents).limit(6))]
    return [{**product_info(p), "cooccurrence_score": score} for p, score in rows]


@app.get("/api/insights")
def insights(db: Session = Depends(get_db)):
    published = select(Loadout.id).where(Loadout.visibility == "public").subquery()
    category_rows = db.execute(select(Category.name, Category.icon, Category.accent,
                                      func.count(Loadout.id).label("n"))
                               .outerjoin(Loadout, (Category.id == Loadout.category_id) &
                                          (Loadout.visibility == "public"))
                               .group_by(Category.id).order_by(desc("n"))).all()
    product_rows = db.execute(select(Product.name, Product.brand, Category.name,
                                    func.sum(LoadoutItem.quantity).label("uses"))
                              .join(LoadoutItem, Product.id == LoadoutItem.product_id)
                              .join(Loadout, Loadout.id == LoadoutItem.loadout_id)
                              .join(Category, Category.id == Product.category_id)
                              .where(Loadout.visibility == "public")
                              .group_by(Product.id, Category.id)
                              .order_by(desc("uses")).limit(6)).all()
    total_value = db.scalar(select(func.sum(LoadoutItem.quantity * Product.price_cents))
                            .join(Product, Product.id == LoadoutItem.product_id)
                            .join(Loadout, Loadout.id == LoadoutItem.loadout_id)
                            .where(Loadout.visibility == "public")) or 0
    return {
        "stats": {"loadouts": db.scalar(select(func.count()).select_from(published)) or 0,
                  "products": db.scalar(select(func.count(Product.id))) or 0,
                  "members": db.scalar(select(func.count(User.id))) or 0,
                  "favorites": db.scalar(select(func.count(Favorite.user_id)).join(
                      Loadout, Favorite.loadout_id == Loadout.id).where(Loadout.visibility == "public")) or 0,
                  "catalog_value_cents": int(total_value)},
        "categories": [{"name": n, "icon": i, "accent": c, "count": v}
                       for n, i, c, v in category_rows],
        "popular_products": [{"name": n, "brand": b, "category": c, "uses": int(v)}
                             for n, b, c, v in product_rows],
    }

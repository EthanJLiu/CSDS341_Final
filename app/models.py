from datetime import datetime, timezone
from sqlalchemy import (
    JSON, CheckConstraint, DateTime, ForeignKey, Index, Integer, String,
    Text, UniqueConstraint, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def now_utc():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
    loadouts = relationship("Loadout", back_populates="owner")


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    icon: Mapped[str] = mapped_column(String(12), nullable=False)
    accent: Mapped[str] = mapped_column(String(7), nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price_cents >= 0", name="ck_products_nonnegative_price"),
        CheckConstraint("availability IN ('in_stock', 'limited', 'unknown')", name="ck_products_availability"),
        Index("idx_products_category_price", "category_id", "price_cents"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    brand: Mapped[str] = mapped_column(String(80), nullable=False)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    availability: Mapped[str] = mapped_column(String(16), default="in_stock", nullable=False)
    # PostgreSQL stores JSONB; SQLite's JSON variant makes the local offline demo possible.
    specs: Mapped[dict] = mapped_column(JSON().with_variant(JSONB(), "postgresql"), default=dict, nullable=False)
    category = relationship("Category")


class Loadout(Base):
    __tablename__ = "loadouts"
    __table_args__ = (
        CheckConstraint("visibility IN ('public', 'private')", name="ck_loadouts_visibility"),
        CheckConstraint("budget_cents IS NULL OR budget_cents >= 0", name="ck_loadouts_budget"),
        # Partial composite index: primary browse workload, not an index on every column.
        Index("idx_loadouts_public_category_recent", "category_id", text("created_at DESC"),
              postgresql_where=text("visibility = 'public'"),
              sqlite_where=text("visibility = 'public'")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    visibility: Mapped[str] = mapped_column(String(8), default="public", nullable=False)
    budget_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    owner = relationship("User", back_populates="loadouts")
    category = relationship("Category")
    items = relationship("LoadoutItem", cascade="all, delete-orphan", back_populates="loadout", lazy="selectin")


class LoadoutItem(Base):
    __tablename__ = "loadout_items"
    __table_args__ = (
        CheckConstraint("quantity BETWEEN 1 AND 99", name="ck_items_quantity"),
        Index("idx_loadout_items_product", "product_id"),
    )
    loadout_id: Mapped[int] = mapped_column(ForeignKey("loadouts.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), primary_key=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    note: Mapped[str] = mapped_column(String(280), default="", nullable=False)
    loadout = relationship("Loadout", back_populates="items")
    product = relationship("Product")


class Favorite(Base):
    __tablename__ = "favorites"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    loadout_id: Mapped[int] = mapped_column(ForeignKey("loadouts.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("user_id", "loadout_id", name="uq_review_author_loadout"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_rating"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    loadout_id: Mapped[int] = mapped_column(ForeignKey("loadouts.id", ondelete="CASCADE"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str] = mapped_column(String(600), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)

from typing import Literal
from pydantic import BaseModel, Field, field_validator


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_]+$")
    display_name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    username: str
    password: str


class ItemIn(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=99)
    note: str = Field(default="", max_length=280)


class LoadoutIn(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(default="", max_length=1500)
    category_id: int = Field(gt=0)
    visibility: Literal["public", "private"] = "public"
    budget_cents: int | None = Field(default=None, ge=0)
    items: list[ItemIn] = Field(min_length=1, max_length=30)

    @field_validator("items")
    @classmethod
    def unique_products(cls, value):
        ids = [v.product_id for v in value]
        if len(ids) != len(set(ids)):
            raise ValueError("A product can only appear once; change its quantity instead.")
        return value


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=600)

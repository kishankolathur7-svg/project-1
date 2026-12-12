"""Food/menu item model (Supabase table: public.menu_items)."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, Numeric, String, Text, Uuid, func, select
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.database import get_db_session
from . import Base, parse_uuid


class Food(Base):
    __tablename__ = "menu_items"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    category: Mapped[str | None] = mapped_column(String(80), index=True)
    image_url: Mapped[str | None] = mapped_column(Text)
    available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="food")

    def to_dict(self) -> dict:
        is_avail = bool(self.available)
        return {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "price": str(Decimal(self.price).quantize(Decimal("0.01"))),
            "category": self.category,
            "image_url": self.image_url,
            "available": is_avail,
            "is_available": is_avail,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Food id={self.id} name={self.name!r}>"


def get_all_foods() -> list[dict]:
    """Return all menu items ordered by newest first."""
    with get_db_session() as session:
        foods = session.scalars(select(Food).order_by(Food.created_at.desc())).all()
        return [food.to_dict() for food in foods]


def get_food_by_id(food_id) -> dict | None:
    """Return a single menu item dictionary by UUID, or None if not found."""
    parsed_id = parse_uuid(str(food_id) if food_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        food = session.get(Food, parsed_id)
        return food.to_dict() if food else None


def create_food(data: dict) -> dict:
    """Insert a new menu item into menu_items and return its dictionary."""
    available = data.get("is_available", data.get("available", True))
    with get_db_session() as session:
        food = Food(
            name=data["name"],
            description=data.get("description"),
            price=Decimal(str(data["price"])),
            category=data.get("category"),
            image_url=data.get("image_url"),
            available=bool(available),
        )
        session.add(food)
        session.flush()
        session.refresh(food)
        return food.to_dict()


def update_food(food_id, data: dict) -> dict | None:
    """Update an existing menu item by UUID and return its updated dictionary."""
    parsed_id = parse_uuid(str(food_id) if food_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        food = session.get(Food, parsed_id)
        if not food:
            return None

        if "name" in data:
            food.name = data["name"]
        if "description" in data:
            food.description = data["description"]
        if "price" in data:
            food.price = Decimal(str(data["price"]))
        if "category" in data:
            food.category = data["category"]
        if "image_url" in data:
            food.image_url = data["image_url"]
        if "is_available" in data:
            food.available = bool(data["is_available"])
        elif "available" in data:
            food.available = bool(data["available"])

        session.flush()
        session.refresh(food)
        return food.to_dict()

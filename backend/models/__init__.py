"""
Foodie's Restaurant Website
SQLAlchemy Models Initialization
"""

from uuid import UUID
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def parse_uuid(value) -> UUID | None:
    """Safely convert a string or UUID to UUID, returning None if invalid."""
    if isinstance(value, UUID):
        return value
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return UUID(value.strip())
    except ValueError:
        return None


# Import all models so they are registered on Base.metadata
from .food import Food
from .order import Order, OrderItem
from .reservation import Reservation
from .user import Profile, Customer
from .payment import Payment


__all__ = [
    "Base",
    "parse_uuid",
    "Food",
    "Order",
    "OrderItem",
    "Reservation",
    "Profile",
    "Customer",
    "Payment",
]

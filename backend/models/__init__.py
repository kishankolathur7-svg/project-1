
"""
Foodie's Restaurant Website
SQLAlchemy Models Initialization
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Import all models
from .food import Food
from .order import Order, OrderItem
from .reservation import Reservation
from .user import Profile, Customer


__all__ = [
    "Base",
    "Food",
    "Order",
    "OrderItem",
    "Reservation",
    "Profile",
    "Customer",
]

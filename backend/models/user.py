"""User-related models for Supabase tables public.profiles and public.customers."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, Text, Uuid, func, select
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.database import get_db_session
from . import Base, parse_uuid


class Profile(Base):
    """Application profile linked by ID to a Supabase Auth user.

    Supabase Auth owns the auth.users record; this model represents only the
    public.profiles row and deliberately does not create/manage auth.users.
    """

    __tablename__ = "profiles"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    full_name: Mapped[str | None] = mapped_column(String(150))
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="customer", server_default="customer")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "full_name": self.full_name,
            "name": self.full_name,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Customer(Base):
    """Delivery/customer contact details (Supabase table: public.customers)."""

    __tablename__ = "customers"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(100))
    pincode: Mapped[str | None] = mapped_column(String(12))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    orders: Mapped[list["Order"]] = relationship(back_populates="customer")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="customer")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "user_id": str(self.user_id) if self.user_id else None,
            "full_name": self.full_name,
            "name": self.full_name,
            "phone": self.phone,
            "email": self.email,
            "address": self.address,
            "city": self.city,
            "pincode": self.pincode,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Customer id={self.id} full_name={self.full_name!r}>"


def get_profile_by_id(user_id) -> dict | None:
    """Fetch a profile record by Supabase Auth user UUID."""
    parsed_id = parse_uuid(str(user_id) if user_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        profile = session.get(Profile, parsed_id)
        return profile.to_dict() if profile else None


def get_customer_by_user_id(user_id) -> dict | None:
    """Fetch a customer record linked to a Supabase Auth user UUID."""
    parsed_id = parse_uuid(str(user_id) if user_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        customer = session.scalar(select(Customer).where(Customer.user_id == parsed_id))
        return customer.to_dict() if customer else None


def get_or_create_customer_for_user(
    user_id,
    full_name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    address: str | None = None,
    city: str | None = None,
    pincode: str | None = None,
    role: str = "customer",
) -> dict:
    """Ensure Profile and Customer rows exist for an authenticated Supabase user."""
    parsed_id = parse_uuid(str(user_id) if user_id is not None else None)
    if parsed_id is None:
        raise ValueError("Invalid user ID.")

    with get_db_session() as session:
        safe_name = (full_name or "Customer").strip() or "Customer"
        safe_phone = (phone or "").strip()

        profile = session.get(Profile, parsed_id)
        if not profile:
            profile = Profile(
                id=parsed_id,
                full_name=safe_name,
                role=role or "customer",
            )
            session.add(profile)
        elif full_name and not profile.full_name:
            profile.full_name = safe_name

        customer = session.scalar(select(Customer).where(Customer.user_id == parsed_id))
        if not customer:
            customer = Customer(
                user_id=parsed_id,
                full_name=(full_name or profile.full_name or "Customer").strip(),
                phone=safe_phone,
                email=email,
                address=address,
                city=city,
                pincode=pincode,
            )
            session.add(customer)
        else:
            if full_name:
                customer.full_name = full_name
            if phone:
                customer.phone = phone
            if email:
                customer.email = email
            if address is not None and address != "":
                customer.address = address
            if city is not None and city != "":
                customer.city = city
            if pincode is not None and pincode != "":
                customer.pincode = pincode

        session.flush()
        session.refresh(customer)
        return customer.to_dict()


def update_customer_by_user_id(user_id, data: dict) -> dict | None:
    """Update profile/delivery details for the authenticated user's customer record."""
    parsed_id = parse_uuid(str(user_id) if user_id is not None else None)
    if parsed_id is None:
        return None

    with get_db_session() as session:
        customer = session.scalar(select(Customer).where(Customer.user_id == parsed_id))
        if not customer:
            return None

        if "full_name" in data and data["full_name"]:
            customer.full_name = data["full_name"]
            profile = session.get(Profile, parsed_id)
            if profile:
                profile.full_name = data["full_name"]
        if "phone" in data:
            customer.phone = data["phone"]
        if "address" in data:
            customer.address = data["address"] or None
        if "city" in data:
            customer.city = data["city"] or None
        if "pincode" in data:
            customer.pincode = data["pincode"] or None

        session.flush()
        session.refresh(customer)
        return customer.to_dict()


def create_or_update_guest_customer(
    full_name: str,
    phone: str | None = None,
    email: str | None = None,
    address: str | None = None,
    city: str | None = None,
    pincode: str | None = None,
) -> dict:
    """Create a Customer record for guest orders/reservations."""
    with get_db_session() as session:
        customer = Customer(
            full_name=full_name.strip(),
            phone=phone.strip() if phone else "",
            email=email.strip() if email else None,
            address=address.strip() if address else None,
            city=city.strip() if city else None,
            pincode=pincode.strip() if pincode else None,
        )
        session.add(customer)
        session.flush()
        session.refresh(customer)
        return customer.to_dict()


def get_all_users() -> list[dict]:
    """Return all customer/profile records for admin dashboards."""
    with get_db_session() as session:
        customers = session.scalars(select(Customer).order_by(Customer.created_at.desc())).all()
        profiles = session.scalars(select(Profile)).all()
        profile_by_id = {p.id: p for p in profiles}

        results = []
        seen_profile_ids = set()

        for customer in customers:
            profile = profile_by_id.get(customer.user_id) if customer.user_id else None
            if profile:
                seen_profile_ids.add(profile.id)
            results.append({
                "id": str(customer.id),
                "user_id": str(customer.user_id) if customer.user_id else None,
                "name": customer.full_name,
                "full_name": customer.full_name,
                "email": customer.email,
                "phone": customer.phone,
                "address": customer.address,
                "city": customer.city,
                "pincode": customer.pincode,
                "role": profile.role if profile else "customer",
                "created_at": customer.created_at.isoformat() if customer.created_at else None,
            })

        for profile in profiles:
            if profile.id not in seen_profile_ids:
                results.append({
                    "id": str(profile.id),
                    "user_id": str(profile.id),
                    "name": profile.full_name or "User",
                    "full_name": profile.full_name or "User",
                    "email": None,
                    "phone": None,
                    "address": None,
                    "city": None,
                    "pincode": None,
                    "role": profile.role,
                    "created_at": profile.created_at.isoformat() if profile.created_at else None,
                })

        return results

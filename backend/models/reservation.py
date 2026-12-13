"""Table reservation model (Supabase table: public.reservations)."""

from datetime import date, datetime, time, timedelta
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, Time, Uuid, func, select
from sqlalchemy.orm import Mapped, mapped_column, relationship, selectinload

from database.database import get_db_session
from . import Base, parse_uuid
from .user import Customer

MAX_TABLES_PER_SLOT = 10
MAX_SEATS_PER_SLOT = 40


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    customer_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255))
    reservation_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    reservation_time: Mapped[time] = mapped_column(Time, nullable=False)
    guests: Mapped[int] = mapped_column(Integer, nullable=False)
    special_request: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="Pending", server_default="Pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    customer: Mapped["Customer | None"] = relationship(back_populates="reservations")

    def to_dict(self) -> dict:
        owner_user_id = None
        if self.customer and self.customer.user_id:
            owner_user_id = str(self.customer.user_id)
        elif self.customer_id:
            owner_user_id = str(self.customer_id)

        return {
            "id": str(self.id),
            "customer_id": str(self.customer_id) if self.customer_id else None,
            "user_id": owner_user_id,
            "customer_name": self.customer_name,
            "phone": self.phone,
            "email": self.email,
            "reservation_date": self.reservation_date.isoformat() if self.reservation_date else None,
            "reservation_time": self.reservation_time.strftime("%H:%M") if self.reservation_time else None,
            "guests": self.guests,
            "special_request": self.special_request,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Reservation id={self.id} customer_name={self.customer_name!r}>"


RESERVATION_STATUS_TO_DB = {
    "pending": "Pending",
    "confirmed": "Confirmed",
    "completed": "Completed",
    "cancelled": "Cancelled",
}


def normalize_reservation_status(status: str | None) -> str:
    key = (status or "pending").strip().lower()
    if key not in RESERVATION_STATUS_TO_DB:
        raise ValueError(f"Unsupported reservation status: {status}")
    return RESERVATION_STATUS_TO_DB[key]


def _parse_date(value) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    return date.fromisoformat(str(value))


def _parse_time(value) -> time:
    if isinstance(value, time):
        return value
    text_val = str(value).strip()
    if len(text_val) == 5:
        return datetime.strptime(text_val, "%H:%M").time()
    return time.fromisoformat(text_val)


def _has_capacity(session, booking_date: date, booking_time: time, guests: int, booking_duration: int = 90) -> bool:
    existing = session.scalars(
        select(Reservation).where(Reservation.reservation_date == booking_date)
    ).all()

    req_start = datetime.combine(booking_date, booking_time)
    req_end = req_start + timedelta(minutes=booking_duration)

    overlapping_tables = 0
    overlapping_guests = 0

    for item in existing:
        if (item.status or "").lower() == "cancelled":
            continue
        item_start = datetime.combine(item.reservation_date, item.reservation_time)
        item_end = item_start + timedelta(minutes=booking_duration)
        if req_start < item_end and item_start < req_end:
            overlapping_tables += 1
            overlapping_guests += int(item.guests or 0)

    return (
        overlapping_tables < MAX_TABLES_PER_SLOT
        and (overlapping_guests + guests) <= MAX_SEATS_PER_SLOT
    )


def check_availability(reservation_date, reservation_time, guests: int, booking_duration: int = 90) -> bool:
    """Check whether restaurant capacity is available for the requested slot."""
    booking_date = _parse_date(reservation_date)
    booking_time = _parse_time(reservation_time)
    with get_db_session() as session:
        return _has_capacity(session, booking_date, booking_time, int(guests), booking_duration)


def create_if_available(reservation_data: dict) -> dict | None:
    """Atomically verify availability and save a new reservation."""
    booking_date = _parse_date(reservation_data["reservation_date"])
    booking_time = _parse_time(reservation_data["reservation_time"])
    guests = int(reservation_data["guests"])
    duration = int(reservation_data.get("duration_minutes", 90))

    with get_db_session() as session:
        if not _has_capacity(session, booking_date, booking_time, guests, duration):
            return None

        customer = None
        customer_id = parse_uuid(reservation_data.get("customer_id"))
        if customer_id:
            customer = session.get(Customer, customer_id)

        user_uuid = parse_uuid(reservation_data.get("user_id"))
        if not customer and user_uuid:
            customer = session.scalar(select(Customer).where(Customer.user_id == user_uuid))
            if not customer:
                customer = Customer(
                    user_id=user_uuid,
                    full_name=(reservation_data.get("customer_name") or "Guest").strip(),
                    phone=(reservation_data.get("phone") or "").strip() or None,
                    email=(reservation_data.get("email") or "").strip() or None,
                )
                session.add(customer)
                session.flush()

        customer_name = (
            reservation_data.get("customer_name")
            or (customer.full_name if customer else "")
            or "Guest"
        ).strip()
        phone = (
            reservation_data.get("phone")
            or (customer.phone if customer else "")
            or ""
        ).strip()
        email = (
            reservation_data.get("email")
            or (customer.email if customer else None)
        )

        if not customer_name or not phone:
            raise ValueError("Customer name and phone are required.")

        reservation = Reservation(
            customer_id=customer.id if customer else None,
            customer_name=customer_name,
            phone=phone,
            email=email.strip() if isinstance(email, str) and email.strip() else None,
            reservation_date=booking_date,
            reservation_time=booking_time,
            guests=guests,
            special_request=reservation_data.get("special_request") or None,
            status=normalize_reservation_status(reservation_data.get("status", "Pending")),
        )
        session.add(reservation)
        session.flush()
        session.refresh(reservation)

        reservation = session.scalar(
            select(Reservation)
            .options(selectinload(Reservation.customer))
            .where(Reservation.id == reservation.id)
        )
        return reservation.to_dict()


def get_reservations_by_user(user_id) -> list[dict]:
    """Return reservations linked to the given Supabase user ID or customer ID."""
    parsed_id = parse_uuid(str(user_id) if user_id is not None else None)
    if parsed_id is None:
        return []
    with get_db_session() as session:
        customer_ids = session.scalars(
            select(Customer.id).where((Customer.user_id == parsed_id) | (Customer.id == parsed_id))
        ).all()
        if not customer_ids:
            return []
        reservations = session.scalars(
            select(Reservation)
            .options(selectinload(Reservation.customer))
            .where(Reservation.customer_id.in_(customer_ids))
            .order_by(Reservation.reservation_date.desc(), Reservation.created_at.desc())
        ).all()
        return [res.to_dict() for res in reservations]


def get_reservation_by_id(reservation_id) -> dict | None:
    """Return a single reservation dictionary by UUID, or None."""
    parsed_id = parse_uuid(str(reservation_id) if reservation_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        reservation = session.scalar(
            select(Reservation)
            .options(selectinload(Reservation.customer))
            .where(Reservation.id == parsed_id)
        )
        return reservation.to_dict() if reservation else None


def update_status(reservation_id, new_status: str, expected_status: str | None = None) -> dict | None:
    """Update reservation status atomically with optional expected_status guard."""
    parsed_id = parse_uuid(str(reservation_id) if reservation_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        reservation = session.scalar(
            select(Reservation)
            .options(selectinload(Reservation.customer))
            .where(Reservation.id == parsed_id)
        )
        if not reservation:
            return None
        if expected_status is not None and (reservation.status or "").lower() != expected_status.lower():
            return None
        reservation.status = normalize_reservation_status(new_status)
        session.flush()
        session.refresh(reservation)
        return reservation.to_dict()


def get_all_reservations() -> list[dict]:
    """Return all reservations for admin dashboards."""
    with get_db_session() as session:
        reservations = session.scalars(
            select(Reservation)
            .options(selectinload(Reservation.customer))
            .order_by(Reservation.created_at.desc())
        ).all()
        return [res.to_dict() for res in reservations]

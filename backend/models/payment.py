"""Payment model (Supabase table: public.payments)."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Uuid, func, select
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.database import get_db_session
from . import Base, parse_uuid
from .order import Order


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    order_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR", server_default="INR")
    payment_method: Mapped[str] = mapped_column(String(40), nullable=False, default="cod")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending", server_default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    order: Mapped["Order"] = relationship(back_populates="payment")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "payment_id": str(self.id),
            "order_id": str(self.order_id),
            "amount": str(Decimal(self.amount).quantize(Decimal("0.01"))),
            "currency": self.currency,
            "payment_method": self.payment_method,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Payment id={self.id} order_id={self.order_id} status={self.status!r}>"


def get_payment_by_order(order_id) -> dict | None:
    parsed_id = parse_uuid(str(order_id) if order_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        payment = session.scalar(select(Payment).where(Payment.order_id == parsed_id))
        return payment.to_dict() if payment else None


def get_payment_by_id(payment_id) -> dict | None:
    parsed_id = parse_uuid(str(payment_id) if payment_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        payment = session.get(Payment, parsed_id)
        return payment.to_dict() if payment else None


def create_payment(payment_data: dict) -> dict:
    order_uuid = parse_uuid(str(payment_data.get("order_id") or ""))
    if order_uuid is None:
        raise ValueError("Valid order ID is required.")

    payment_uuid = parse_uuid(str(payment_data.get("payment_id") or "")) or uuid4()

    with get_db_session() as session:
        payment = Payment(
            id=payment_uuid,
            order_id=order_uuid,
            amount=Decimal(str(payment_data["amount"])),
            currency=payment_data.get("currency", "INR"),
            payment_method=payment_data.get("payment_method", "cod"),
            status=payment_data.get("status", "pending"),
        )
        session.add(payment)
        session.flush()
        session.refresh(payment)
        return payment.to_dict()


def update_status(payment_id, new_status: str, expected_status: str | None = None) -> dict | None:
    parsed_id = parse_uuid(str(payment_id) if payment_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        payment = session.get(Payment, parsed_id)
        if not payment:
            return None
        if expected_status is not None and (payment.status or "").lower() != expected_status.lower():
            return None
        payment.status = new_status
        order = session.get(Order, payment.order_id)
        if order:
            from .order import normalize_payment_status
            order.payment_status = normalize_payment_status(new_status)
        session.flush()
        session.refresh(payment)
        return payment.to_dict()


def get_all_payments() -> list[dict]:
    with get_db_session() as session:
        payments = session.scalars(select(Payment).order_by(Payment.created_at.desc())).all()
        return [p.to_dict() for p in payments]

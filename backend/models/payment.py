from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Uuid,
    func,
    select,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.database import get_db_session
from . import Base, parse_uuid
from .order import Order, normalize_payment_status


class Payment(Base):

    __tablename__ = "payments"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="INR",
        server_default="INR",
    )

    payment_method: Mapped[str] = mapped_column(
        String(40),
        default="cod",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        server_default="pending",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    order: Mapped["Order"] = relationship(
        back_populates="payment",
    )

    def to_dict(self):

        return {
            "id": str(self.id),
            "payment_id": str(self.id),
            "order_id": str(self.order_id),
            "amount": f"{self.amount:.2f}",
            "currency": self.currency,
            "payment_method": self.payment_method,
            "status": self.status,
            "created_at": (
                self.created_at.isoformat()
                if self.created_at
                else None
            ),
            "updated_at": (
                self.updated_at.isoformat()
                if self.updated_at
                else None
            ),
        }


def get_payment_by_order(order_id):

    parsed_id = parse_uuid(order_id)

    if not parsed_id:
        return None

    with get_db_session() as session:

        payment = session.scalar(
            select(Payment).where(
                Payment.order_id == parsed_id
            )
        )

        return payment.to_dict() if payment else None


def get_payment_by_id(payment_id):

    parsed_id = parse_uuid(payment_id)

    if not parsed_id:
        return None

    with get_db_session() as session:

        payment = session.get(Payment, parsed_id)

        return payment.to_dict() if payment else None


def create_payment(payment_data):

    order_id = parse_uuid(payment_data.get("order_id"))

    if not order_id:
        raise ValueError("Valid order ID is required.")

    method = str(
        payment_data.get("payment_method", "cod")
    ).strip().lower()

    if method not in {"cod", "cash on delivery"}:
        raise ValueError("Only Cash on Delivery is supported.")

    with get_db_session() as session:

        order = session.scalar(
            select(Order)
            .where(Order.id == order_id)
            .with_for_update()
        )

        if not order:
            raise ValueError("Order not found.")

        existing = session.scalar(
            select(Payment).where(
                Payment.order_id == order.id
            )
        )

        if existing:
            return existing.to_dict()

        if order.status.lower() == "cancelled":
            raise ValueError(
                "Payment is not allowed for a cancelled order."
            )

        if order.payment_method.lower() not in {
            "cod", "cash on delivery"
        }:
            raise ValueError("Unsupported order payment method.")

        payment = Payment(
            order=order,
            amount=order.total,
            currency="INR",
            payment_method="cod",
            status=normalize_payment_status(
                order.payment_status
            ).lower(),
        )

        session.add(payment)
        session.flush()
        session.refresh(payment)

        return payment.to_dict()


def apply_payment_status(order, payment, new_status):

    target = normalize_payment_status(new_status).lower()

    current = normalize_payment_status(
        payment.status
    ).lower()

    if payment.payment_method.lower() not in {
        "cod",
        "cash on delivery",
    }:
        raise ValueError("Unsupported payment method.")

    if order.status.lower() == "cancelled" and target == "paid":
        raise ValueError(
            "A cancelled order cannot be marked as paid."
        )

    if target != current:

        transitions = {
            "pending": {"paid", "failed"},
            "paid": set(),
            "failed": set(),
            "refunded": set(),
        }

        if target not in transitions.get(current, set()):
            raise ValueError(
                "Invalid payment status transition."
            )

    payment.status = target

    order.payment_status = normalize_payment_status(target)


def update_status(
    payment_id,
    new_status,
    expected_status=None,
):

    parsed_id = parse_uuid(payment_id)

    if not parsed_id:
        return None

    with get_db_session() as session:

        order_id = session.scalar(
            select(Payment.order_id)
            .where(Payment.id == parsed_id)
        )

        if not order_id:
            return None

        order = session.scalar(
            select(Order)
            .where(Order.id == order_id)
            .with_for_update()
        )

        if not order:
            raise ValueError("Order not found.")

        payment = session.scalar(
            select(Payment)
            .where(Payment.id == parsed_id)
            .with_for_update()
        )

        if not payment:
            return None

        if expected_status is not None:

            if payment.status.lower() != expected_status.lower():
                raise ValueError(
                    "Payment status changed. Please refresh."
                )

        apply_payment_status(
            order,
            payment,
            new_status,
        )

        session.flush()
        session.refresh(payment)

        return payment.to_dict()


def get_all_payments():

    with get_db_session() as session:

        payments = session.scalars(
            select(Payment)
            .order_by(Payment.created_at.desc())
        ).all()

        return [
            payment.to_dict()
            for payment in payments
        ]
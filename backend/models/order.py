from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
    func,
    select,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
    selectinload,
)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .payment import Payment

from database.database import get_db_session
from . import Base, parse_uuid
from .food import Food
from .user import Customer


class Order(Base):

    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    order_number: Mapped[str] = mapped_column(
        String(40),
        unique=True,
        nullable=False,
        index=True,
    )

    customer_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    customer_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    customer_phone: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    delivery_address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(100))
    pincode: Mapped[str | None] = mapped_column(String(12))
    delivery_instructions: Mapped[str | None] = mapped_column(Text)

    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    delivery_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=Decimal("40.00"),
    )
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    payment_method: Mapped[str] = mapped_column(
        String(40),
        default="Cash on Delivery",
    )

    payment_status: Mapped[str] = mapped_column(
        String(30),
        default="Pending",
    )

    status: Mapped[str] = mapped_column(
        String(40),
        default="Placed",
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    customer: Mapped["Customer | None"] = relationship(
        back_populates="orders",
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
    )

    payment: Mapped["Payment | None"] = relationship(
        back_populates="order",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_items=True):

        owner_user_id = (
            str(self.customer.user_id)
            if self.customer and self.customer.user_id
            else None
        )

        result = {
            "id": str(self.id),
            "order_number": self.order_number,
            "customer_id": (
                str(self.customer_id) if self.customer_id else None
            ),
            "user_id": owner_user_id,
            "customer_name": self.customer_name,
            "customer_phone": self.customer_phone,
            "delivery_address": self.delivery_address,
            "city": self.city,
            "pincode": self.pincode,
            "delivery_instructions": self.delivery_instructions,
            "subtotal": f"{self.subtotal:.2f}",
            "delivery_fee": f"{self.delivery_fee:.2f}",
            "total": f"{self.total:.2f}",
            "total_amount": f"{self.total:.2f}",
            "payment_method": self.payment_method,
            "payment_status": self.payment_status,
            "status": self.status,
            "created_at": (
                self.created_at.isoformat()
                if self.created_at
                else None
            ),
        }

        if include_items:
            result["items"] = [item.to_dict() for item in self.items]
            result["order_items"] = result["items"]

        return result


class OrderItem(Base):

    __tablename__ = "order_items"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    menu_item_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("menu_items.id", ondelete="SET NULL"),
        nullable=True,
    )

    item_name: Mapped[str] = mapped_column(String(150))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    line_total: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    order: Mapped["Order"] = relationship(back_populates="items")

    food: Mapped["Food | None"] = relationship(
        back_populates="order_items",
    )

    def to_dict(self):

        food_id = (
            str(self.menu_item_id)
            if self.menu_item_id
            else None
        )

        return {
            "id": str(self.id),
            "order_id": str(self.order_id),
            "menu_item_id": food_id,
            "food_id": food_id,
            "item_name": self.item_name,
            "quantity": self.quantity,
            "unit_price": f"{self.unit_price:.2f}",
            "price": f"{self.unit_price:.2f}",
            "line_total": f"{self.line_total:.2f}",
            "subtotal": f"{self.line_total:.2f}",
        }


ORDER_STATUS_TO_DB = {
    "pending": "Placed",
    "placed": "Placed",
    "confirmed": "Preparing",
    "preparing": "Preparing",
    "ready": "Ready",
    "out for delivery": "Out for Delivery",
    "delivered": "Delivered",
    "completed": "Completed",
    "cancelled": "Cancelled",
}

PAYMENT_STATUS_TO_DB = {
    "pending": "Pending",
    "paid": "Paid",
    "failed": "Failed",
    "refunded": "Refunded",
    "cancelled": "Failed",
}


def normalize_order_status(status):

    key = (status or "placed").strip().lower()

    if key not in ORDER_STATUS_TO_DB:
        raise ValueError("Invalid order status.")

    return ORDER_STATUS_TO_DB[key]


def normalize_payment_status(status):

    key = (status or "pending").strip().lower()

    if key not in PAYMENT_STATUS_TO_DB:
        raise ValueError("Invalid payment status.")

    return PAYMENT_STATUS_TO_DB[key]


def _generate_order_number():

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")

    return f"FD-{stamp}-{uuid4().hex[:12].upper()}"


def _resolve_customer_in_session(session, order_data):

    info = order_data.get("customer") or {}

    raw_user_id = order_data.get("user_id")
    user_id = parse_uuid(raw_user_id)

    if raw_user_id and not user_id:
        raise ValueError("Invalid user ID.")

    customer = None

    if user_id:
        customer = session.scalar(
            select(Customer).where(Customer.user_id == user_id)
        )

    if not customer:
        customer = Customer(
            user_id=user_id,
            full_name=info.get("name") or "Customer",
            phone=info.get("phone") or "",
        )
        session.add(customer)

    fields = {
        "name": "full_name",
        "phone": "phone",
        "email": "email",
        "address": "address",
        "city": "city",
        "pincode": "pincode",
    }

    for source, target in fields.items():

        value = info.get(source)

        if value:
            setattr(customer, target, value)

    return customer


def create_order(order_data, items):

    from .payment import Payment

    if not isinstance(items, list) or not items:
        raise ValueError("Order cannot be empty.")

    with get_db_session() as session:

        customer = _resolve_customer_in_session(
            session,
            order_data,
        )

        if not customer.full_name or not customer.phone or not customer.address:
            raise ValueError(
                "Customer name, phone and delivery address are required."
            )

        subtotal = Decimal("0.00")
        order_items = []
        seen_ids = set()

        for item in items:

            food_id = parse_uuid(
                item.get("food_id") or item.get("menu_item_id")
            )

            if not food_id:
                raise ValueError("Invalid food ID.")

            if food_id in seen_ids:
                raise ValueError("Duplicate food item.")

            seen_ids.add(food_id)

            quantity = item.get("quantity")

            if type(quantity) is not int or not 1 <= quantity <= 20:
                raise ValueError("Quantity must be between 1 and 20.")

            food = session.get(Food, food_id)

            if not food:
                raise ValueError("Food item not found.")

            if not food.available:
                raise ValueError(f"{food.name} is unavailable.")

            unit_price = Decimal(food.price).quantize(
                Decimal("0.01")
            )

            if not unit_price.is_finite() or unit_price <= 0:
                raise ValueError("Invalid food price.")

            line_total = unit_price * quantity
            subtotal += line_total

            order_items.append(
                OrderItem(
                    menu_item_id=food.id,
                    item_name=food.name,
                    quantity=quantity,
                    unit_price=unit_price,
                    line_total=line_total,
                )
            )

        delivery_fee = Decimal("40.00")
        total = subtotal + delivery_fee

        if total > Decimal("99999999.99"):
            raise ValueError("Order total exceeds the supported limit.")

        info = order_data.get("customer") or {}

        order = Order(
            order_number=_generate_order_number(),
            customer=customer,
            customer_name=customer.full_name,
            customer_phone=customer.phone,
            delivery_address=customer.address,
            city=customer.city,
            pincode=customer.pincode,
            delivery_instructions=info.get(
                "delivery_instructions", ""
            ),
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total=total,
            payment_method="Cash on Delivery",
            payment_status="Pending",
            status="Placed",
            items=order_items,
        )

        order.payment = Payment(
            amount=total,
            currency="INR",
            payment_method="cod",
            status="pending",
        )

        session.add(order)
        session.flush()
        session.refresh(order)

        return order.to_dict()


def get_orders_by_user(user_id):

    user_id = parse_uuid(user_id)

    if not user_id:
        return []

    with get_db_session() as session:

        orders = session.scalars(
            select(Order)
            .join(Customer, Order.customer_id == Customer.id)
            .where(Customer.user_id == user_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.customer),
            )
            .order_by(Order.created_at.desc())
        ).all()

        return [order.to_dict() for order in orders]


def get_order_by_id(order_id):

    with get_db_session() as session:

        parsed_id = parse_uuid(order_id)

        statement = select(Order).options(
            selectinload(Order.items),
            selectinload(Order.customer),
        )

        if parsed_id:
            statement = statement.where(Order.id == parsed_id)

        elif isinstance(order_id, str) and order_id.strip():
            statement = statement.where(
                Order.order_number == order_id.strip()
            )

        else:
            return None

        order = session.scalar(statement)

        return order.to_dict() if order else None


def _locked_order(session, order_id):

    parsed_id = parse_uuid(order_id)

    if not parsed_id:
        return None

    return session.scalar(
        select(Order)
        .where(Order.id == parsed_id)
        .with_for_update()
    )


def _validate_order_transition(order, new_status):

    from backend.services.order_service import STATUS_TRANSITIONS

    target = normalize_order_status(new_status)
    current = normalize_order_status(order.status)

    if target == current:
        return target

    allowed = STATUS_TRANSITIONS.get(
        current.lower(),
        set(),
    )

    allowed_targets = {
        normalize_order_status(value)
        for value in allowed
    }

    if target not in allowed_targets:
        raise ValueError("Invalid order status transition.")

    if target == "Cancelled" and order.payment_status == "Paid":
        raise ValueError(
            "A paid order cannot be cancelled before payment resolution."
        )

    return target


def update_status(order_id, new_status, expected_status=None):

    with get_db_session() as session:

        order = _locked_order(session, order_id)

        if not order:
            return None

        if expected_status is not None:
            if order.status.lower() != expected_status.lower():
                raise ValueError(
                    "Order status changed. Please refresh and try again."
                )

        order.status = _validate_order_transition(order, new_status)

        if order.status == "Cancelled" and order.payment_status == "Pending":
            order.payment_status = "Failed"

            if order.payment:
                order.payment.status = "failed"

        session.flush()

        return order.to_dict()


def update_order_admin(
    order_id,
    status=None,
    payment_status=None,
):

    from .payment import Payment, apply_payment_status

    with get_db_session() as session:

        order = _locked_order(session, order_id)

        if not order:
            return None

        if status is not None:
            order.status = _validate_order_transition(order, status)

        payment = session.scalar(
            select(Payment)
            .where(Payment.order_id == order.id)
            .with_for_update()
        )

        if order.status == "Cancelled":
            if payment_status and normalize_payment_status(payment_status) == "Paid":
                raise ValueError("A cancelled order cannot be marked paid.")

            if order.payment_status == "Pending":
                payment_status = "failed"

        if payment_status is not None:

            if not payment:

                if order.payment_method.lower() not in {
                    "cod", "cash on delivery"
                }:
                    raise ValueError("Unsupported payment method.")

                payment = Payment(
                    order=order,
                    amount=order.total,
                    currency="INR",
                    payment_method="cod",
                    status=order.payment_status.lower(),
                )

                session.add(payment)

            apply_payment_status(order, payment, payment_status)

        session.flush()

        return order.to_dict()


def get_all_orders():

    with get_db_session() as session:

        orders = session.scalars(
            select(Order)
            .options(
                selectinload(Order.items),
                selectinload(Order.customer),
            )
            .order_by(Order.created_at.desc())
        ).all()

        return [order.to_dict() for order in orders]
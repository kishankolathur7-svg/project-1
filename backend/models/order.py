"""Order models for Supabase tables public.orders and public.order_items."""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid, func, select
from sqlalchemy.orm import Mapped, mapped_column, relationship, selectinload

from database.database import get_db_session
from . import Base, parse_uuid
from .food import Food
from .user import Customer


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    order_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    customer_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    customer_name: Mapped[str] = mapped_column(String(150), nullable=False)
    customer_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    delivery_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(100))
    pincode: Mapped[str | None] = mapped_column(String(12))
    delivery_instructions: Mapped[str | None] = mapped_column(Text)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    delivery_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(40), nullable=False, default="Cash on Delivery")
    payment_status: Mapped[str] = mapped_column(String(30), nullable=False, default="Pending")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Placed", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    customer: Mapped["Customer | None"] = relationship(back_populates="orders")
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    payment: Mapped["Payment | None"] = relationship(back_populates="order", uselist=False, cascade="all, delete-orphan")

    def to_dict(self, include_items: bool = True) -> dict:
        owner_user_id = None
        if self.customer and self.customer.user_id:
            owner_user_id = str(self.customer.user_id)
        elif self.customer_id:
            owner_user_id = str(self.customer_id)

        total_str = str(Decimal(self.total).quantize(Decimal("0.01")))
        data = {
            "id": str(self.id),
            "order_number": self.order_number,
            "customer_id": str(self.customer_id) if self.customer_id else None,
            "user_id": owner_user_id,
            "customer_name": self.customer_name,
            "customer_phone": self.customer_phone,
            "delivery_address": self.delivery_address,
            "city": self.city,
            "pincode": self.pincode,
            "delivery_instructions": self.delivery_instructions,
            "subtotal": str(Decimal(self.subtotal).quantize(Decimal("0.01"))),
            "delivery_fee": str(Decimal(self.delivery_fee).quantize(Decimal("0.01"))),
            "total": total_str,
            "total_amount": total_str,
            "payment_method": self.payment_method,
            "payment_status": self.payment_status,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_items:
            data["items"] = [item.to_dict() for item in self.items]
            data["order_items"] = data["items"]
        return data

    def __repr__(self) -> str:
        return f"<Order id={self.id} order_number={self.order_number!r} status={self.status!r}>"


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    order_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    menu_item_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("menu_items.id", ondelete="SET NULL"),
        nullable=True,
    )
    item_name: Mapped[str] = mapped_column(String(150), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")
    food: Mapped["Food | None"] = relationship(back_populates="order_items")

    def to_dict(self) -> dict:
        unit_price_str = str(Decimal(self.unit_price).quantize(Decimal("0.01")))
        line_total_str = str(Decimal(self.line_total).quantize(Decimal("0.01")))
        menu_id_str = str(self.menu_item_id) if self.menu_item_id else None
        return {
            "id": str(self.id),
            "order_id": str(self.order_id),
            "menu_item_id": menu_id_str,
            "food_id": menu_id_str,
            "item_name": self.item_name,
            "quantity": self.quantity,
            "unit_price": unit_price_str,
            "price": unit_price_str,
            "line_total": line_total_str,
            "subtotal": line_total_str,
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


def normalize_order_status(status: str | None) -> str:
    key = (status or "placed").strip().lower()
    if key not in ORDER_STATUS_TO_DB:
        raise ValueError(f"Unsupported order status: {status}")
    return ORDER_STATUS_TO_DB[key]


def normalize_payment_status(status: str | None) -> str:
    key = (status or "pending").strip().lower()
    if key not in PAYMENT_STATUS_TO_DB:
        raise ValueError(f"Unsupported payment status: {status}")
    return PAYMENT_STATUS_TO_DB[key]


def _generate_order_number() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = uuid4().hex[:6].upper()
    return f"FD-{stamp}-{suffix}"


def _resolve_customer_in_session(session, order_data: dict) -> Customer:
    """Find or create a Customer inside an active SQLAlchemy session."""
    customer_id = parse_uuid(order_data.get("customer_id"))
    if customer_id:
        customer = session.get(Customer, customer_id)
        if not customer:
            raise ValueError("Customer not found.")
        return customer

    user_uuid = parse_uuid(order_data.get("user_id"))
    customer_info = order_data.get("customer") or {}

    if user_uuid:
        customer = session.scalar(select(Customer).where(Customer.user_id == user_uuid))
        if customer:
            if customer_info.get("name"):
                customer.full_name = customer_info["name"]
            if customer_info.get("phone"):
                customer.phone = customer_info["phone"]
            if customer_info.get("email"):
                customer.email = customer_info["email"]
            if customer_info.get("address"):
                customer.address = customer_info["address"]
            if customer_info.get("city"):
                customer.city = customer_info["city"]
            if customer_info.get("pincode"):
                customer.pincode = customer_info["pincode"]
            return customer

        customer = Customer(
            user_id=user_uuid,
            full_name=(customer_info.get("name") or order_data.get("customer_name") or "Customer").strip(),
            phone=(customer_info.get("phone") or order_data.get("customer_phone")),
            email=customer_info.get("email"),
            address=(customer_info.get("address") or order_data.get("delivery_address")),
            city=(customer_info.get("city") or order_data.get("city")),
            pincode=(customer_info.get("pincode") or order_data.get("pincode")),
        )
        session.add(customer)
        session.flush()
        return customer

    name = (customer_info.get("name") or order_data.get("customer_name") or "").strip()
    phone = (customer_info.get("phone") or order_data.get("customer_phone") or "").strip()
    if not name or not phone:
        raise ValueError("Customer name and phone are required.")

    customer = Customer(
        full_name=name,
        phone=phone,
        email=customer_info.get("email"),
        address=(customer_info.get("address") or order_data.get("delivery_address")),
        city=(customer_info.get("city") or order_data.get("city")),
        pincode=(customer_info.get("pincode") or order_data.get("pincode")),
    )
    session.add(customer)
    session.flush()
    return customer


def create_order(order_data: dict, items: list[dict]) -> dict:
    """Create an Order and its OrderItem rows atomically in PostgreSQL."""
    with get_db_session() as session:
        customer = _resolve_customer_in_session(session, order_data)
        customer_info = order_data.get("customer") or {}

        customer_name = (
            customer_info.get("name")
            or order_data.get("customer_name")
            or customer.full_name
            or "Customer"
        ).strip()
        customer_phone = (
            customer_info.get("phone")
            or order_data.get("customer_phone")
            or customer.phone
            or ""
        ).strip()
        delivery_address = (
            customer_info.get("address")
            or order_data.get("delivery_address")
            or customer.address
            or "In-store / Not provided"
        ).strip()

        city = customer_info.get("city") or order_data.get("city") or customer.city
        pincode = customer_info.get("pincode") or order_data.get("pincode") or customer.pincode
        delivery_instructions = (
            customer_info.get("delivery_instructions")
            or order_data.get("delivery_instructions")
        )

        subtotal = Decimal("0.00")
        order_item_models: list[OrderItem] = []

        for item in items:
            raw_food_id = item.get("food_id") or item.get("menu_item_id")
            food_uuid = parse_uuid(str(raw_food_id) if raw_food_id is not None else None)
            if food_uuid is None:
                raise ValueError("Invalid food ID.")

            food = session.get(Food, food_uuid)
            if not food:
                raise ValueError("Food item not found.")
            if not food.available:
                raise ValueError("Food item is currently unavailable.")

            qty = int(item["quantity"])
            if qty <= 0:
                raise ValueError("Quantity must be a positive integer.")

            unit_price = Decimal(food.price).quantize(Decimal("0.01"))
            line_total = (unit_price * qty).quantize(Decimal("0.01"))
            subtotal += line_total

            order_item_models.append(
                OrderItem(
                    menu_item_id=food.id,
                    item_name=food.name,
                    quantity=qty,
                    unit_price=unit_price,
                    line_total=line_total,
                )
            )

        delivery_fee = Decimal(str(order_data.get("delivery_fee", "0.00"))).quantize(Decimal("0.01"))
        total = (subtotal + delivery_fee).quantize(Decimal("0.01"))

        order = Order(
            order_number=_generate_order_number(),
            customer_id=customer.id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            delivery_address=delivery_address,
            city=city,
            pincode=pincode,
            delivery_instructions=delivery_instructions,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total=total,
            payment_method=order_data.get("payment_method", "Cash on Delivery"),
            payment_status=normalize_payment_status(order_data.get("payment_status", "Pending")),
            status=normalize_order_status(order_data.get("status", "Placed")),
            items=order_item_models,
        )

        session.add(order)
        session.flush()
        session.refresh(order)
        order = session.scalar(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.customer))
            .where(Order.id == order.id)
        )
        return order.to_dict()


def get_orders_by_user(user_id) -> list[dict]:
    """Retrieve all orders belonging to a Supabase user ID or customer ID."""
    parsed_id = parse_uuid(str(user_id) if user_id is not None else None)
    if parsed_id is None:
        return []
    with get_db_session() as session:
        customer_ids = session.scalars(
            select(Customer.id).where((Customer.user_id == parsed_id) | (Customer.id == parsed_id))
        ).all()
        if not customer_ids:
            return []
        orders = session.scalars(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.customer))
            .where(Order.customer_id.in_(customer_ids))
            .order_by(Order.created_at.desc())
        ).all()
        return [order.to_dict() for order in orders]


def get_order_by_id(order_id) -> dict | None:
    """Retrieve a single order by UUID (or order_number), including its items."""
    with get_db_session() as session:
        parsed_id = parse_uuid(str(order_id) if order_id is not None else None)
        stmt = select(Order).options(selectinload(Order.items), selectinload(Order.customer))
        if parsed_id is not None:
            stmt = stmt.where(Order.id == parsed_id)
        elif isinstance(order_id, str) and order_id.strip():
            stmt = stmt.where(Order.order_number == order_id.strip())
        else:
            return None

        order = session.scalar(stmt)
        return order.to_dict() if order else None


def update_status(order_id, new_status: str, expected_status: str | None = None) -> dict | None:
    """Update order status atomically with optional optimistic expected_status guard."""
    parsed_id = parse_uuid(str(order_id) if order_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        order = session.scalar(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.customer))
            .where(Order.id == parsed_id)
        )
        if not order:
            return None
        if expected_status is not None and order.status.lower() != expected_status.lower():
            return None
        order.status = normalize_order_status(new_status)
        session.flush()
        session.refresh(order)
        return order.to_dict()


def update_order_admin(order_id, status: str | None = None, payment_status: str | None = None) -> dict | None:
    """Update order status and/or payment status from admin management."""
    parsed_id = parse_uuid(str(order_id) if order_id is not None else None)
    if parsed_id is None:
        return None
    with get_db_session() as session:
        order = session.scalar(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.customer))
            .where(Order.id == parsed_id)
        )
        if not order:
            return None
        if status is not None:
            order.status = normalize_order_status(status)
        if payment_status is not None:
            order.payment_status = normalize_payment_status(payment_status)
        session.flush()
        session.refresh(order)
        return order.to_dict()


def get_all_orders() -> list[dict]:
    """Return all orders with items for admin dashboards."""
    with get_db_session() as session:
        orders = session.scalars(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.customer))
            .order_by(Order.created_at.desc())
        ).all()
        return [order.to_dict() for order in orders]

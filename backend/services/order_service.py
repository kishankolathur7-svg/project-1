
from decimal import Decimal, ROUND_HALF_UP

STATUS_TRANSITIONS = {
    "pending": {"confirmed", "preparing", "cancelled"},
    "placed": {"confirmed", "preparing", "ready", "out for delivery", "delivered", "completed", "cancelled"},
    "confirmed": {"preparing", "cancelled"},
    "preparing": {"ready", "out for delivery", "delivered", "cancelled"},
    "ready": {"out for delivery", "delivered", "completed"},
    "out for delivery": {"delivered", "completed"},
    "delivered": set(),
    "completed": set(),
    "cancelled": set()
}

def validate_order(items):
    if not isinstance(items, list) or not items:
        raise ValueError("Order cannot be empty.")
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid order item.")
        food_id = item.get("food_id")
        quantity = item.get("quantity")

        if not food_id:
            raise ValueError("Food ID is required.")

        if type(quantity) is not int or quantity <= 0:
            raise ValueError(
                "Quantity must be a positive integer."
            )
    return True

def calculate_total(items, food_model):

    validate_order(items)

    total = Decimal("0.00")
    order_items = []
    for item in items:
        food = food_model.get_food_by_id(
            item["food_id"]
        )

        if not food:
            raise ValueError("Food item not found.")

        if not food.get("is_available", False):
            raise ValueError(
                "Food item is currently unavailable."
            )

        price = Decimal(str(food["price"]))
        quantity = item["quantity"]

        if not price.is_finite() or price < 0:
            raise ValueError("Invalid food price.")

        subtotal = (price * quantity).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        total += subtotal

        order_items.append({
            "food_id": item["food_id"],
            "quantity": quantity,
            "price": str(price),
            "subtotal": str(subtotal)
        })

    return {
        "items": order_items,
        "total_amount": str(total)
    }

def place_order(
    user_id,
    items,
    food_model,
    order_model,
    customer_details=None,
    payment_method="Cash on Delivery",
    delivery_fee=Decimal("0.00"),
    initial_status="pending"
):

    if not user_id and not customer_details:
        raise ValueError("User ID or customer details are required.")

    result = calculate_total(items, food_model)
    fee = Decimal(str(delivery_fee)).quantize(Decimal("0.01"))
    grand_total = (Decimal(result["total_amount"]) + fee).quantize(Decimal("0.01"))

    order_data = {
        "user_id": user_id,
        "customer": customer_details or {},
        "delivery_fee": str(fee),
        "total_amount": str(grand_total),
        "payment_method": payment_method,
        "status": initial_status,
        "payment_status": "pending"
    }
    order = order_model.create_order(
        order_data,
        result["items"]
    )

    return order

def get_orders(user_id, order_model):
    if not user_id:
        raise ValueError("User ID is required.")
    return order_model.get_orders_by_user(user_id)

def get_order_by_id(order_id, user_id, order_model):
    order = order_model.get_order_by_id(order_id)
    if not order or str(order.get("user_id")) != str(user_id):
        raise ValueError("Order not found.")

    return order

def update_order_status(order_id, new_status, order_model):
    order = order_model.get_order_by_id(order_id)
    if not order:
        raise ValueError("Order not found.")
    current_status = (order["status"] or "").lower()
    normalized_new = (new_status or "").strip().lower()
    allowed_statuses = STATUS_TRANSITIONS.get(
        current_status, set()
    )

    if normalized_new not in allowed_statuses:
        raise ValueError(
            "Invalid order status transition."
        )

    return order_model.update_status(
        order_id,
        normalized_new,
        expected_status=order["status"]
    )
def cancel_order(order_id, user_id, order_model):

    order = get_order_by_id(
        order_id,
        user_id,
        order_model
    )

    if (order["status"] or "").lower() not in {"pending", "placed", "confirmed"}:
        raise ValueError(
            "This order cannot be cancelled."
        )

    return order_model.update_status(
        order_id,
        "cancelled",
        expected_status=order["status"]
    )

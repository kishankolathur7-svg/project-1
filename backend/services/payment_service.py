
from decimal import Decimal, InvalidOperation
from uuid import uuid4

PAYMENT_METHODS = {
    "cod",
    "upi",
    "card",
    "netbanking"
}

PAYMENT_TRANSITIONS = {
    "pending": {"paid", "failed", "cancelled"},
    "paid": {"refunded"},
    "failed": set(),
    "cancelled": set(),
    "refunded": set()
}

def validate_payment_method(method):
    if not isinstance(method, str):
        raise ValueError("Invalid payment method.")
    method = method.strip().lower()

    if method not in PAYMENT_METHODS:
        raise ValueError("Unsupported payment method.")

    return method

def validate_amount(amount):
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid payment amount.")
    if not amount.is_finite() or amount <= 0:
        raise ValueError(
            "Payment amount must be greater than zero."
        )

    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError(
            "Payment amount cannot exceed two decimal places."
        )

    return amount.quantize(Decimal("0.01"))

def process_payment(
    order_id,
    user_id,
    payment_method,
    order_model,
    payment_model
):

    method = validate_payment_method(payment_method)

    order = order_model.get_order_by_id(order_id)

    if not order or order["user_id"] != user_id:
        raise ValueError("Order not found.")

    if order["status"] in {"cancelled", "delivered"}:
        raise ValueError(
            "Payment is not allowed for this order."
        )

    if order["payment_status"] == "paid":
        raise ValueError("Order is already paid.")

    amount = validate_amount(order["total_amount"])

    existing_payment = payment_model.get_payment_by_order(
        order_id
    )

    if existing_payment:
        raise ValueError(
            "A payment already exists for this order."
        )

    
    if method == "cod":

        return process_cod(
            order_id,
            amount,
            payment_model
        )

    raise NotImplementedError(
        "Online payment gateway is not configured."
    )

def process_cod(order_id, amount, payment_model):

    amount = validate_amount(amount)

    payment_data = {
        "payment_id": str(uuid4()),
        "order_id": order_id,
        "amount": str(amount),
        "currency": "INR",
        "payment_method": "cod",
        "status": "pending"
    }
    payment = payment_model.create_payment(
        payment_data
    )
    return {
        "success": True,
        "message": "Cash on Delivery selected.",
        "payment": payment
    }

def get_payment_details(
    order_id,
    user_id,
    order_model,
    payment_model
):
    order = order_model.get_order_by_id(order_id)
    if not order or order["user_id"] != user_id:
        raise ValueError("Order not found.")
    payment = payment_model.get_payment_by_order(
        order_id
    )

    if not payment:
        raise ValueError("Payment record not found.")
    return payment

def update_payment_status(
    payment_id,
    new_status,
    payment_model
):

    payment = payment_model.get_payment_by_id(
        payment_id
    )

    if not payment:
        raise ValueError("Payment not found.")

    current_status = payment["status"]

    allowed_statuses = PAYMENT_TRANSITIONS.get(
        current_status,
        set()
    )

    if new_status not in allowed_statuses:
        raise ValueError(
            "Invalid payment status transition."
        )
    
    return payment_model.update_status(
        payment_id,
        new_status,
        expected_status=current_status
    )
from decimal import Decimal

from flask import Blueprint, request, jsonify, current_app

from backend.services.order_service import (
    place_order,
    get_orders,
    get_order_by_id,
    cancel_order,
)
from backend.services.admin_service import verify_admin
from backend.services.auth_services import get_user
from backend.services.cart_service import validate_cart

from backend.routes.auth_routes import (
    get_access_token,
    get_json_data,
    AuthApiError,
)
from backend.routes.cart_routes import get_authenticated_user_id


order_bp = Blueprint(
    "orders",
    __name__,
    url_prefix="/api/orders",
)

DELIVERY_FEE = Decimal("40.00")


def get_food_model():
    from backend.models import food
    return food


def get_order_model():
    from backend.models import order
    return order


def handle_error(error):

    if isinstance(error, AuthApiError):
        status = 401
        message = "Invalid authentication."

    elif isinstance(error, PermissionError):
        message = str(error)

        status = 401 if message in {
            "Authentication token is required.",
            "Invalid authorization format.",
            "Authentication required.",
            "Authentication is required.",
            "Invalid user.",
        } else 403

    elif isinstance(error, ValueError):
        message = str(error)
        status = 404 if message == "Order not found." else 400

    else:
        current_app.logger.exception("Order operation failed")
        status = 500
        message = "Internal server error."

    return jsonify({
        "success": False,
        "message": message,
    }), status


def optional_user_id():

    if not request.headers.get("Authorization"):
        return None

    token = get_access_token()
    response = get_user(token)

    if not response.user:
        raise PermissionError("Authentication required.")

    return response.user.id


def read_items(data):

    raw_items = data.get("items")

    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("Order cannot be empty.")

    items = []

    for item in raw_items:

        if not isinstance(item, dict):
            raise ValueError("Invalid order item.")

        items.append({
            "food_id": item.get("food_id") or item.get("menu_item_id"),
            "quantity": item.get("quantity"),
        })

    validate_cart(items)

    for item in items:
        if item["quantity"] > 20:
            raise ValueError("Maximum quantity per item is 20.")

    return items


def read_customer(data, user_id):

    customer = data.get("customer") or {}

    if not isinstance(customer, dict):
        raise ValueError("Invalid customer details.")

    limits = {
        "name": 150,
        "phone": 30,
        "email": 255,
        "address": 1000,
        "city": 100,
        "pincode": 12,
        "delivery_instructions": 1000,
    }

    result = {}

    for field, limit in limits.items():

        value = customer.get(field, "")

        if value is None:
            value = ""

        if not isinstance(value, str):
            raise ValueError(f"Invalid {field}.")

        value = value.strip()

        if len(value) > limit:
            raise ValueError(f"{field} is too long.")

        result[field] = value

    if not user_id:
        if not all(result[field] for field in ("name", "phone", "address")):
            if not customer:
                raise PermissionError("Authentication required.")

            raise ValueError(
                "Customer name, phone and address are required."
            )

    return result


@order_bp.route("/", methods=["POST"])
def create_order():

    try:
        user_id = optional_user_id()

        data = get_json_data()

        items = read_items(data)
        customer = read_customer(data, user_id)

        method = data.get("payment_method", "cod")

        if not isinstance(method, str):
            raise ValueError("Invalid payment method.")

        if method.strip().lower() not in {
            "cod",
            "cash on delivery",
        }:
            raise ValueError(
                "Only Cash on Delivery is currently supported."
            )

        order = place_order(
            user_id,
            items,
            get_food_model(),
            get_order_model(),
            customer_details=customer,
            payment_method="Cash on Delivery",
            delivery_fee=DELIVERY_FEE,
            initial_status="pending",
        )

        if not order:
            raise RuntimeError("Order creation failed.")

        return jsonify({
            "success": True,
            "message": "Order placed successfully.",
            "order": order,
        }), 201

    except Exception as error:
        return handle_error(error)


@order_bp.route("/", methods=["GET"])
def order_history():

    try:
        user_id = get_authenticated_user_id()

        orders = get_orders(user_id, get_order_model())

        return jsonify({
            "success": True,
            "count": len(orders),
            "orders": orders,
        }), 200

    except Exception as error:
        return handle_error(error)


@order_bp.route("/<order_id>", methods=["GET"])
def order_details(order_id):

    try:
        user_id = get_authenticated_user_id()

        order = get_order_by_id(
            order_id,
            user_id,
            get_order_model(),
        )

        return jsonify({
            "success": True,
            "order": order,
        }), 200

    except Exception as error:
        return handle_error(error)


@order_bp.route("/<order_id>/cancel", methods=["PATCH"])
def cancel_customer_order(order_id):

    try:
        user_id = get_authenticated_user_id()

        order = cancel_order(
            order_id,
            user_id,
            get_order_model(),
        )

        if not order:
            raise ValueError("Order could not be cancelled.")

        return jsonify({
            "success": True,
            "message": "Order cancelled successfully.",
            "order": order,
        }), 200

    except Exception as error:
        return handle_error(error)


@order_bp.route("/<order_id>/status", methods=["PATCH"])
def change_order_status(order_id):

    try:
        token = get_access_token()

        verify_admin(token)

        data = get_json_data()

        status = data.get("status")
        payment_status = data.get("payment_status")

        if status is None and payment_status is None:
            raise ValueError(
                "Order status or payment status is required."
            )

        if status is not None:
            if not isinstance(status, str) or not status.strip():
                raise ValueError("Invalid order status.")

            status = status.strip().lower()

        if payment_status is not None:
            if (
                not isinstance(payment_status, str)
                or not payment_status.strip()
            ):
                raise ValueError("Invalid payment status.")

            payment_status = payment_status.strip().lower()

        order = get_order_model().update_order_admin(
            order_id,
            status=status,
            payment_status=payment_status,
        )

        if not order:
            raise ValueError("Order not found.")

        return jsonify({
            "success": True,
            "message": "Order updated successfully.",
            "order": order,
        }), 200

    except Exception as error:
        return handle_error(error)
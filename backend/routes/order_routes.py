
"""
Foodie's Restaurant Website
Order Routes
"""

from decimal import Decimal
from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from backend.services.order_service import (
    place_order,
    get_orders,
    get_order_by_id,
    cancel_order
)

from backend.services.admin_service import (
    verify_admin,
    admin_update_order_status
)

from backend.services.auth_services import get_user

from backend.routes.auth_routes import (
    get_access_token,
    get_json_data,
    AuthApiError
)

from backend.routes.cart_routes import (
    get_authenticated_user_id
)

from backend.services.cart_service import (
    validate_cart
)


# Create order blueprint
order_bp = Blueprint(
    "orders",
    __name__,
    url_prefix="/api/orders"
)


# Load food model
def get_food_model():

    from backend.models import food

    return food


# Load order model
def get_order_model():

    from backend.models import order

    return order


# Common error handling
def handle_error(error):

    if isinstance(error, AuthApiError):

        return jsonify({
            "success": False,
            "message": "Invalid authentication."
        }), 401

    if isinstance(error, PermissionError):

        status_code = 403
        if str(error) in {
            "Authentication token is required.",
            "Invalid authorization format.",
            "Authentication required.",
            "Authentication is required.",
            "Invalid user."
        }:
            status_code = 401

        return jsonify({
            "success": False,
            "message": str(error)
        }), status_code

    if isinstance(error, ValueError):

        status_code = 400

        if str(error) == "Order not found.":
            status_code = 404

        return jsonify({
            "success": False,
            "message": str(error)
        }), status_code

    current_app.logger.exception(
        "Order operation failed"
    )

    return jsonify({
        "success": False,
        "message": "Internal server error."
    }), 500


# 1. Place a new order
@order_bp.route("/", methods=["POST"])
def create_order():

    try:

        user_id = None
        if request.headers.get("Authorization"):
            access_token = get_access_token()
            auth_response = get_user(access_token)
            if not auth_response.user:
                raise PermissionError("Authentication required.")
            user_id = auth_response.user.id

        data = get_json_data()

        raw_items = data.get("items")
        if not isinstance(raw_items, list) or not raw_items:
            raise ValueError("Order cannot be empty.")

        items = []
        for item in raw_items:
            if not isinstance(item, dict):
                raise ValueError("Invalid order item.")
            normalized = dict(item)
            if "food_id" not in normalized and "menu_item_id" in normalized:
                normalized["food_id"] = normalized["menu_item_id"]
            items.append(normalized)

        validate_cart(items)

        customer = data.get("customer") if isinstance(data.get("customer"), dict) else {}
        if not user_id:
            if not (
                isinstance(customer.get("name"), str) and customer["name"].strip()
                and isinstance(customer.get("phone"), str) and customer["phone"].strip()
                and isinstance(customer.get("address"), str) and customer["address"].strip()
            ):
                if not data.get("customer"):
                    raise PermissionError("Authentication required.")
                raise ValueError("Customer name, phone and address are required.")

        payment_method = data.get("payment_method", "Cash on Delivery")
        if not isinstance(payment_method, str) or not payment_method.strip():
            payment_method = "Cash on Delivery"

        if "delivery_fee" in data and data["delivery_fee"] is not None:
            delivery_fee = Decimal(str(data["delivery_fee"]))
        elif customer:
            delivery_fee = Decimal("40.00")
        else:
            delivery_fee = Decimal("0.00")

        order = place_order(
            user_id,
            items,
            get_food_model(),
            get_order_model(),
            customer_details=customer,
            payment_method=payment_method.strip(),
            delivery_fee=delivery_fee,
            initial_status=data.get("status", "pending"),
        )

        if not order:
            raise RuntimeError(
                "Order creation failed."
            )

        # Create matching payment record in payments table for COD orders
        try:
            from backend.models import payment as payment_model
            if not payment_model.get_payment_by_order(order["id"]):
                payment_model.create_payment({
                    "order_id": order["id"],
                    "amount": order["total"],
                    "currency": "INR",
                    "payment_method": "cod" if "cash" in payment_method.lower() or payment_method.lower() == "cod" else payment_method.lower(),
                    "status": "pending",
                })
        except Exception:
            current_app.logger.exception("Payment record creation failed for order %s", order.get("id"))

        return jsonify({
            "success": True,
            "message": "Order placed successfully.",
            "order": order
        }), 201

    except Exception as error:

        return handle_error(error)


# 2. Get customer order history
@order_bp.route("/", methods=["GET"])
def order_history():

    try:

        user_id = get_authenticated_user_id()

        orders = get_orders(
            user_id,
            get_order_model()
        )

        return jsonify({
            "success": True,
            "count": len(orders),
            "orders": orders
        }), 200

    except Exception as error:

        return handle_error(error)


# 3. Get individual order details
@order_bp.route(
    "/<order_id>",
    methods=["GET"]
)
def order_details(order_id):

    try:

        user_id = get_authenticated_user_id()

        order = get_order_by_id(
            order_id,
            user_id,
            get_order_model()
        )

        return jsonify({
            "success": True,
            "order": order
        }), 200

    except Exception as error:

        return handle_error(error)


# 4. Cancel an order
@order_bp.route(
    "/<order_id>/cancel",
    methods=["PATCH"]
)
def cancel_customer_order(order_id):

    try:

        user_id = get_authenticated_user_id()

        order = cancel_order(
            order_id,
            user_id,
            get_order_model()
        )

        if not order:
            raise ValueError(
                "Order could not be cancelled."
            )

        return jsonify({
            "success": True,
            "message": "Order cancelled successfully.",
            "order": order
        }), 200

    except Exception as error:

        return handle_error(error)


# 5. Update order status (admin only)
@order_bp.route(
    "/<order_id>/status",
    methods=["PATCH"]
)
def change_order_status(order_id):

    try:

        access_token = get_access_token()

        data = get_json_data()

        new_status = data.get("status")
        payment_status = data.get("payment_status")

        if new_status is None and payment_status is None:
            raise ValueError("Order status or payment status is required.")

        if new_status is not None:
            if (
                not isinstance(new_status, str)
                or not new_status.strip()
            ):
                raise ValueError(
                    "Order status is required."
                )
            new_status = new_status.strip().lower()

        if payment_status is not None:
            if not isinstance(payment_status, str) or not payment_status.strip():
                raise ValueError("Invalid payment status.")
            payment_status = payment_status.strip().lower()

        verify_admin(access_token)

        order_model = get_order_model()
        if new_status is not None and payment_status is None:
            try:
                order = admin_update_order_status(
                    access_token,
                    order_id,
                    new_status,
                    order_model
                )
            except ValueError as err:
                if str(err) == "Order not found.":
                    raise
                if new_status in {"placed", "preparing", "ready", "out for delivery", "delivered", "completed", "cancelled", "pending", "confirmed"}:
                    order = order_model.update_order_admin(order_id, status=new_status)
                else:
                    raise
        else:
            order = order_model.update_order_admin(
                order_id,
                status=new_status,
                payment_status=payment_status
            )

        if not order:
            raise ValueError("Order not found.")

        return jsonify({
            "success": True,
            "message": "Order status updated.",
            "order": order
        }), 200

    except Exception as error:

        return handle_error(error)



"""
Foodie's Restaurant Website
Order Routes
"""

from flask import (
    Blueprint,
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
    admin_update_order_status
)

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

        return jsonify({
            "success": False,
            "message": str(error)
        }), 403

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

        user_id = get_authenticated_user_id()

        data = get_json_data()

        items = data.get("items")

        validate_cart(items)

        if not items:
            raise ValueError("Order cannot be empty.")

        order = place_order(
            user_id,
            items,
            get_food_model(),
            get_order_model()
        )

        if not order:
            raise RuntimeError(
                "Order creation failed."
            )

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

        if (
            not isinstance(new_status, str)
            or not new_status.strip()
        ):
            raise ValueError(
                "Order status is required."
            )

        new_status = new_status.strip().lower()

        order = admin_update_order_status(
            access_token,
            order_id,
            new_status,
            get_order_model()
        )

        if not order:
            raise ValueError(
                "Order status could not be updated."
            )

        return jsonify({
            "success": True,
            "message": "Order status updated.",
            "order": order
        }), 200

    except Exception as error:

        return handle_error(error)


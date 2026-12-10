
"""
Foodie's Restaurant Website
Admin Routes
"""

from flask import (
    Blueprint,
    jsonify,
    current_app
)

from backend.services.admin_service import (
    verify_admin,
    get_dashboard_stats,
    get_all_customers,
    get_all_orders,
    get_all_reservations,
    get_all_menu_items
)

from backend.routes.auth_routes import (
    get_access_token,
    AuthApiError
)


# Create admin blueprint
admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/admin"
)


# Load user model
def get_user_model():

    from backend.models import user

    return user


# Load food model
def get_food_model():

    from backend.models import food

    return food


# Load order model
def get_order_model():

    from backend.models import order

    return order


# Load reservation model
def get_reservation_model():

    from backend.models import reservation

    return reservation


# Load payment model
def get_payment_model():

    from backend.models import payment

    return payment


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

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    current_app.logger.exception(
        "Admin operation failed"
    )

    return jsonify({
        "success": False,
        "message": "Internal server error."
    }), 500


# 1. Verify administrator access
@admin_bp.route("/verify", methods=["GET"])
def verify_admin_access():

    try:

        access_token = get_access_token()

        user = verify_admin(access_token)

        return jsonify({
            "success": True,
            "message": "Administrator verified.",

            "admin": {
                "id": user.id,
                "email": user.email,
                "role": "admin"
            }

        }), 200

    except Exception as error:

        return handle_error(error)


# 2. Get dashboard statistics
@admin_bp.route("/dashboard", methods=["GET"])
def dashboard():

    try:

        access_token = get_access_token()

        # Verify before loading database models
        verify_admin(access_token)

        stats = get_dashboard_stats(
            access_token,
            get_user_model(),
            get_food_model(),
            get_order_model(),
            get_reservation_model(),
            get_payment_model()
        )

        return jsonify({
            "success": True,
            "dashboard": stats
        }), 200

    except Exception as error:

        return handle_error(error)


# 3. Get all customers
@admin_bp.route("/customers", methods=["GET"])
def customers():

    try:

        access_token = get_access_token()

        verify_admin(access_token)

        users = get_all_customers(
            access_token,
            get_user_model()
        )

        return jsonify({
            "success": True,
            "count": len(users),
            "customers": users
        }), 200

    except Exception as error:

        return handle_error(error)


# 4. Get all food items
@admin_bp.route("/menu", methods=["GET"])
def menu_items():

    try:

        access_token = get_access_token()

        verify_admin(access_token)

        foods = get_all_menu_items(
            access_token,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "count": len(foods),
            "foods": foods
        }), 200

    except Exception as error:

        return handle_error(error)


# 5. Get all customer orders
@admin_bp.route("/orders", methods=["GET"])
def orders():

    try:

        access_token = get_access_token()

        verify_admin(access_token)

        orders = get_all_orders(
            access_token,
            get_order_model()
        )

        return jsonify({
            "success": True,
            "count": len(orders),
            "orders": orders
        }), 200

    except Exception as error:

        return handle_error(error)


# 6. Get all reservations
@admin_bp.route("/reservations", methods=["GET"])
def reservations():

    try:

        access_token = get_access_token()

        verify_admin(access_token)

        reservations = get_all_reservations(
            access_token,
            get_reservation_model()
        )

        return jsonify({
            "success": True,
            "count": len(reservations),
            "reservations": reservations
        }), 200

    except Exception as error:

        return handle_error(error)

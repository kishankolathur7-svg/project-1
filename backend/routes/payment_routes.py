
"""
Foodie's Restaurant Website
Payment Routes
"""

from flask import (
    Blueprint,
    jsonify,
    current_app
)

from backend.services.payment_service import (
    process_payment,
    get_payment_details
)

from backend.services.admin_service import (
    admin_update_payment_status
)

from backend.routes.auth_routes import (
    get_access_token,
    get_json_data,
    AuthApiError
)

from backend.routes.cart_routes import (
    get_authenticated_user_id
)


# Create payment blueprint
payment_bp = Blueprint(
    "payments",
    __name__,
    url_prefix="/api/payments"
)


# Load order model
def get_order_model():

    from backend.models import order

    return order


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

    if isinstance(error, NotImplementedError):

        return jsonify({
            "success": False,
            "message": "Online payment is not configured."
        }), 501

    if isinstance(error, ValueError):

        status_code = 400

        if str(error) in {
            "Order not found.",
            "Payment not found.",
            "Payment record not found."
        }:
            status_code = 404

        return jsonify({
            "success": False,
            "message": str(error)
        }), status_code

    current_app.logger.exception(
        "Payment operation failed"
    )

    return jsonify({
        "success": False,
        "message": "Internal server error."
    }), 500


# 1. Get supported payment methods
@payment_bp.route("/methods", methods=["GET"])
def payment_methods():

    return jsonify({
        "success": True,
        "methods": [
            {
                "id": "cod",
                "name": "Cash on Delivery",
                "available": True
            },
            {
                "id": "upi",
                "name": "UPI",
                "available": False
            },
            {
                "id": "card",
                "name": "Credit/Debit Card",
                "available": False
            },
            {
                "id": "netbanking",
                "name": "Net Banking",
                "available": False
            }
        ]
    }), 200


# 2. Process customer payment
@payment_bp.route("/", methods=["POST"])
def create_payment():

    try:

        user_id = get_authenticated_user_id()

        data = get_json_data()

        order_id = data.get("order_id")

        payment_method = data.get(
            "payment_method"
        )

        if (
            type(order_id) not in (int, str)
            or not order_id
        ):
            raise ValueError(
                "Valid order ID is required."
            )

        if not isinstance(payment_method, str):

            raise ValueError(
                "Payment method is required."
            )

        payment_method = (
            payment_method.strip().lower()
        )

        if payment_method in {
            "upi", "card", "netbanking"
        }:
            raise NotImplementedError(
                "Online payment is not configured."
            )

        if payment_method != "cod":

            raise ValueError(
                "Unsupported payment method."
            )

        result = process_payment(
            order_id,
            user_id,
            payment_method,
            get_order_model(),
            get_payment_model()
        )

        return jsonify(result), 201

    except Exception as error:

        return handle_error(error)


# 3. Get payment details
@payment_bp.route(
    "/order/<order_id>",
    methods=["GET"]
)
def payment_details(order_id):

    try:

        user_id = get_authenticated_user_id()

        payment = get_payment_details(
            order_id,
            user_id,
            get_order_model(),
            get_payment_model()
        )

        return jsonify({
            "success": True,
            "payment": payment
        }), 200

    except Exception as error:

        return handle_error(error)


# 4. Update payment status (admin only)
@payment_bp.route(
    "/<payment_id>/status",
    methods=["PATCH"]
)
def change_payment_status(payment_id):

    try:

        access_token = get_access_token()

        data = get_json_data()

        new_status = data.get("status")

        if (
            not isinstance(new_status, str)
            or not new_status.strip()
        ):
            raise ValueError(
                "Payment status is required."
            )

        new_status = new_status.strip().lower()

        payment = admin_update_payment_status(
            access_token,
            payment_id,
            new_status,
            get_payment_model()
        )

        if not payment:

            raise ValueError(
                "Payment status could not be updated."
            )

        return jsonify({
            "success": True,
            "message": "Payment status updated.",
            "payment": payment
        }), 200

    except Exception as error:

        return handle_error(error)


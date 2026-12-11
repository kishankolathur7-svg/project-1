
"""
Foodie's Restaurant Website
Reservation Routes
"""

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from backend.services.auth_services import get_user

from backend.services.reservation_service import (
    check_availability,
    create_reservation,
    get_reservations,
    get_reservation_by_id,
    cancel_reservation
)

from backend.services.admin_service import (
    admin_update_reservation_status
)

from backend.routes.auth_routes import (
    get_access_token,
    get_json_data,
    AuthApiError
)

from backend.routes.cart_routes import (
    get_authenticated_user_id
)


# Create reservation blueprint
reservation_bp = Blueprint(
    "reservations",
    __name__,
    url_prefix="/api/reservations"
)


# Load reservation model
def get_reservation_model():

    from backend.models import reservation

    return reservation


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

        if str(error) == "Reservation not found.":
            status_code = 404

        elif str(error) == (
            "No table available for the selected time."
        ):
            status_code = 409

        return jsonify({
            "success": False,
            "message": str(error)
        }), status_code

    current_app.logger.exception(
        "Reservation operation failed"
    )

    return jsonify({
        "success": False,
        "message": "Internal server error."
    }), 500


# 1. Check table availability
@reservation_bp.route(
    "/availability",
    methods=["POST"]
)
def table_availability():

    try:

        data = get_json_data()

        available = check_availability(
            data,
            get_reservation_model()
        )

        if type(available) is not bool:
            raise RuntimeError(
                "Invalid availability response."
            )

        return jsonify({
            "success": True,
            "available": available,
            "message": (
                "Table available."
                if available
                else "No table available."
            )
        }), 200

    except Exception as error:

        return handle_error(error)


# 2. Create a reservation
@reservation_bp.route("/", methods=["POST"])
def book_table():

    try:

        user_id = None
        if request.headers.get("Authorization"):
            access_token = get_access_token()
            auth_response = get_user(access_token)
            if not auth_response.user:
                raise PermissionError("Authentication required.")
            user_id = auth_response.user.id

        data = get_json_data()

        if not user_id and (
            not isinstance(data.get("customer_name"), str) or not data["customer_name"].strip()
            or not isinstance(data.get("phone"), str) or not data["phone"].strip()
        ):
            if "customer_name" not in data and "phone" not in data:
                raise PermissionError("Authentication required.")
            raise ValueError("Customer name and phone are required.")

        result = create_reservation(
            user_id,
            data,
            get_reservation_model()
        )

        return jsonify(result), 201

    except Exception as error:

        return handle_error(error)


# 3. Get customer reservation history
@reservation_bp.route("/", methods=["GET"])
def reservation_history():

    try:

        user_id = get_authenticated_user_id()

        reservations = get_reservations(
            user_id,
            get_reservation_model()
        )

        return jsonify({
            "success": True,
            "count": len(reservations),
            "reservations": reservations
        }), 200

    except Exception as error:

        return handle_error(error)


# 4. Get individual reservation details
@reservation_bp.route(
    "/<reservation_id>",
    methods=["GET"]
)
def reservation_details(reservation_id):

    try:

        user_id = get_authenticated_user_id()

        reservation = get_reservation_by_id(
            reservation_id,
            user_id,
            get_reservation_model()
        )

        return jsonify({
            "success": True,
            "reservation": reservation
        }), 200

    except Exception as error:

        return handle_error(error)


# 5. Cancel a reservation
@reservation_bp.route(
    "/<reservation_id>/cancel",
    methods=["PATCH"]
)
def cancel_booking(reservation_id):

    try:

        user_id = get_authenticated_user_id()

        reservation = cancel_reservation(
            reservation_id,
            user_id,
            get_reservation_model()
        )

        if not reservation:
            raise ValueError(
                "Reservation could not be cancelled."
            )

        return jsonify({
            "success": True,
            "message": (
                "Reservation cancelled successfully."
            ),
            "reservation": reservation
        }), 200

    except Exception as error:

        return handle_error(error)


# 6. Update reservation status (admin only)
@reservation_bp.route(
    "/<reservation_id>/status",
    methods=["PATCH"]
)
def change_reservation_status(reservation_id):

    try:

        access_token = get_access_token()

        data = get_json_data()

        new_status = data.get("status")

        if (
            not isinstance(new_status, str)
            or not new_status.strip()
        ):
            raise ValueError(
                "Reservation status is required."
            )

        new_status = new_status.strip().lower()

        reservation = admin_update_reservation_status(
            access_token,
            reservation_id,
            new_status,
            get_reservation_model()
        )

        if not reservation:
            raise ValueError(
                "Reservation status could not be updated."
            )

        return jsonify({
            "success": True,
            "message": "Reservation status updated.",
            "reservation": reservation
        }), 200

    except Exception as error:

        return handle_error(error)

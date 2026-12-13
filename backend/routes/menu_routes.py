
"""
Foodie's Restaurant Website
Menu Routes
"""

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from backend.services.menu_service import (
    get_all_foods,
    get_food_by_id,
    get_foods_by_category,
    search_food
)

from backend.services.admin_service import (
    admin_add_food,
    admin_update_food,
    admin_delete_food
)

from backend.routes.auth_routes import (
    get_access_token,
    get_json_data,
    AuthApiError
)


# Create menu blueprint
menu_bp = Blueprint(
    "menu",
    __name__,
    url_prefix="/api/menu"
)


# Load food model when required
def get_food_model():

    from backend.models import food

    return food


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
        if str(error) == "Food item not found.":
            status_code = 404

        return jsonify({
            "success": False,
            "message": str(error)
        }), status_code

    current_app.logger.exception(
        "Menu operation failed"
    )

    return jsonify({
        "success": False,
        "message": "Internal server error."
    }), 500


# 1. Get all available food items
@menu_bp.route("/", methods=["GET"])
def get_menu():

    try:

        foods = get_all_foods(
            get_food_model()
        )

        return jsonify({
            "success": True,
            "count": len(foods),
            "foods": foods
        }), 200

    except Exception as error:

        return handle_error(error)


# 2. Get a particular food item
@menu_bp.route("/<food_id>", methods=["GET"])
def get_food(food_id):

    try:

        food = get_food_by_id(
            food_id,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "food": food
        }), 200

    except Exception as error:

        return handle_error(error)


# 3. Get food by category
@menu_bp.route(
    "/category/<category>",
    methods=["GET"]
)
def get_category(category):

    try:

        foods = get_foods_by_category(
            category,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "category": category,
            "count": len(foods),
            "foods": foods
        }), 200

    except Exception as error:

        return handle_error(error)


# 4. Search food
@menu_bp.route("/search", methods=["GET"])
def search_menu():

    try:

        keyword = request.args.get("q", "")

        foods = search_food(
            keyword,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "keyword": keyword,
            "count": len(foods),
            "foods": foods
        }), 200

    except Exception as error:

        return handle_error(error)


# 5. Add food (admin only)
@menu_bp.route("/", methods=["POST"])
def create_food():

    try:

        access_token = get_access_token()

        data = get_json_data()

        food = admin_add_food(
            access_token,
            data,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "message": "Food added successfully.",
            "food": food
        }), 201

    except Exception as error:

        return handle_error(error)


# 6. Update food (admin only)
@menu_bp.route("/<food_id>", methods=["PUT"])
def edit_food(food_id):

    try:

        access_token = get_access_token()

        data = get_json_data()

        food = admin_update_food(
            access_token,
            food_id,
            data,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "message": "Food updated successfully.",
            "food": food
        }), 200

    except Exception as error:

        return handle_error(error)


# 7. Disable food (admin only)
@menu_bp.route("/<food_id>", methods=["DELETE"])
def remove_food(food_id):

    try:

        access_token = get_access_token()

        food = admin_delete_food(
            access_token,
            food_id,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "message": "Food disabled successfully.",
            "food": food
        }), 200

    except Exception as error:

        return handle_error(error)


# 8. Update food availability (admin only)
@menu_bp.route(
    "/<food_id>/availability",
    methods=["PATCH"]
)
def change_availability(food_id):

    try:

        access_token = get_access_token()

        data = get_json_data()

        is_available = data.get("is_available")
        if is_available is None and "available" in data:
            is_available = data.get("available")

        if type(is_available) is not bool:

            raise ValueError(
                "Availability must be True or False."
            )

        food = admin_update_food(
            access_token,
            food_id,
            {"is_available": is_available},
            get_food_model()
        )

        return jsonify({
            "success": True,
            "message": "Availability updated successfully.",
            "food": food
        }), 200

    except Exception as error:

        return handle_error(error)

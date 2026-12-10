
"""
Foodie's Restaurant Website
Cart Routes
"""

from flask import (
    Blueprint,
    jsonify,
    current_app
)

from backend.services.cart_service import (
    add_to_cart,
    remove_from_cart,
    update_quantity,
    get_cart,
    calculate_cart_total,
    clear_cart,
    checkout_cart
)

from backend.services.auth_services import get_user

from backend.routes.auth_routes import (
    get_access_token,
    get_json_data,
    AuthApiError
)


# Create cart blueprint
cart_bp = Blueprint(
    "cart",
    __name__,
    url_prefix="/api/cart"
)


# Load food model
def get_food_model():

    from backend.models import food

    return food


# Load order model
def get_order_model():

    from backend.models import order

    return order


# Get authenticated customer ID
def get_authenticated_user_id():

    access_token = get_access_token()

    response = get_user(access_token)

    if not response.user:
        raise PermissionError(
            "Authentication required."
        )

    return response.user.id


# Extract cart from JSON data
def get_cart_data(data):

    if "cart" not in data:
        raise ValueError("Cart is required.")

    return data["cart"]


# Common error handling
def handle_error(error):

    if isinstance(
        error,
        (PermissionError, AuthApiError)
    ):

        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    if isinstance(error, ValueError):

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    current_app.logger.exception(
        "Cart operation failed"
    )

    return jsonify({
        "success": False,
        "message": "Internal server error."
    }), 500


# 1. Retrieve cart
@cart_bp.route("/", methods=["POST"])
def view_cart():

    try:

        data = get_json_data()

        cart = get_cart_data(data)

        result = get_cart(cart)

        return jsonify({
            "success": True,
            "cart": result
        }), 200

    except Exception as error:

        return handle_error(error)


# 2. Add food to cart
@cart_bp.route("/add", methods=["POST"])
def add_item():

    try:

        data = get_json_data()

        cart = get_cart_data(data)

        food_id = data.get("food_id")

        quantity = data.get("quantity", 1)

        updated_cart = add_to_cart(
            cart,
            food_id,
            quantity,
            get_food_model()
        )

        return jsonify({
            "success": True,
            "message": "Food added to cart.",
            "cart": updated_cart
        }), 200

    except Exception as error:

        return handle_error(error)


# 3. Remove food from cart
@cart_bp.route("/remove", methods=["POST"])
def remove_item():

    try:

        data = get_json_data()

        cart = get_cart_data(data)

        food_id = data.get("food_id")

        if type(food_id) not in (int, str) or not food_id:
            raise ValueError("Invalid food ID.")

        updated_cart = remove_from_cart(
            cart,
            food_id
        )

        return jsonify({
            "success": True,
            "message": "Food removed from cart.",
            "cart": updated_cart
        }), 200

    except Exception as error:

        return handle_error(error)


# 4. Update food quantity
@cart_bp.route("/update", methods=["POST"])
def update_item():

    try:

        data = get_json_data()

        cart = get_cart_data(data)

        food_id = data.get("food_id")

        quantity = data.get("quantity")

        if type(food_id) not in (int, str) or not food_id:
            raise ValueError("Invalid food ID.")

        updated_cart = update_quantity(
            cart,
            food_id,
            quantity
        )

        return jsonify({
            "success": True,
            "message": "Cart quantity updated.",
            "cart": updated_cart
        }), 200

    except Exception as error:

        return handle_error(error)


# 5. Calculate cart total
@cart_bp.route("/total", methods=["POST"])
def cart_total():

    try:

        data = get_json_data()

        cart = get_cart_data(data)

        result = calculate_cart_total(
            cart,
            get_food_model()
        )

        return jsonify({
            "success": True,
            **result
        }), 200

    except Exception as error:

        return handle_error(error)


# 6. Clear cart
@cart_bp.route("/clear", methods=["POST"])
def empty_cart():

    try:

        data = get_json_data()

        cart = get_cart_data(data)

        result = clear_cart(cart)

        return jsonify({
            "success": True,
            "message": "Cart cleared successfully.",
            "cart": result
        }), 200

    except Exception as error:

        return handle_error(error)


# 7. Checkout cart
@cart_bp.route("/checkout", methods=["POST"])
def checkout():

    try:

        user_id = get_authenticated_user_id()

        data = get_json_data()

        cart = get_cart_data(data)

        result = checkout_cart(
            user_id,
            cart,
            get_food_model(),
            get_order_model()
        )

        return jsonify(result), 201

    except Exception as error:

        return handle_error(error)

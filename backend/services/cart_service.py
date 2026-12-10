
from backend.services.menu_service import get_food_by_id

from backend.services.order_service import (
    validate_order,
    calculate_total,
    place_order
)
MAX_QUANTITY = 50

def validate_quantity(quantity):
    if type(quantity) is not int:
        raise ValueError(
            "Quantity must be an integer."
        )

    if quantity <= 0:
        raise ValueError(
            "Quantity must be greater than zero."
        )
    if quantity > MAX_QUANTITY:
        raise ValueError(
            f"Maximum quantity is {MAX_QUANTITY}."
        )

    return quantity

def validate_cart(cart):

    if not isinstance(cart, list):
        raise ValueError("Invalid cart format.")
    if not cart:
        return True

    validate_order(cart)
    seen_ids = set()
    for item in cart:
        food_id = item["food_id"]

        if type(food_id) not in (int, str):
            raise ValueError("Invalid food ID.")

        if food_id in seen_ids:
            raise ValueError("Duplicate food item.")

        seen_ids.add(food_id)

        validate_quantity(item["quantity"])

    return True

def add_to_cart(
    cart,
    food_id,
    quantity,
    food_model
):

    validate_cart(cart)
    validate_quantity(quantity)

    if type(food_id) not in (int, str) or not food_id:
        raise ValueError("Invalid food ID.")
    get_food_by_id(food_id, food_model)


    updated_cart = [
        item.copy() for item in cart
    ]

    for item in updated_cart:

        if item["food_id"] == food_id:

            new_quantity = (
                item["quantity"] + quantity
            )

            validate_quantity(new_quantity)

            item["quantity"] = new_quantity

            return updated_cart

    # Add a new food item
    updated_cart.append({
        "food_id": food_id,
        "quantity": quantity
    })

    return updated_cart


# 4. Remove food from cart
def remove_from_cart(cart, food_id):

    validate_cart(cart)

    updated_cart = [
        item.copy() for item in cart
        if item["food_id"] != food_id
    ]

    if len(updated_cart) == len(cart):
        raise ValueError(
            "Food item not found in cart."
        )

    return updated_cart


# 5. Update item quantity
def update_quantity(cart, food_id, quantity):

    validate_cart(cart)
    validate_quantity(quantity)

    updated_cart = [
        item.copy() for item in cart
    ]

    for item in updated_cart:

        if item["food_id"] == food_id:

            item["quantity"] = quantity

            return updated_cart

    raise ValueError(
        "Food item not found in cart."
    )


# 6. Retrieve cart contents
def get_cart(cart):

    validate_cart(cart)

    return [
        {
            "food_id": item["food_id"],
            "quantity": item["quantity"]
        }
        for item in cart
    ]


# 7. Calculate cart total
def calculate_cart_total(cart, food_model):

    validate_cart(cart)

    if not cart:

        return {
            "items": [],
            "total_items": 0,
            "total_amount": "0.00"
        }

    # Reuse order service calculation
    result = calculate_total(
        cart,
        food_model
    )

    total_items = sum(
        item["quantity"] for item in cart
    )

    return {
        "items": result["items"],
        "total_items": total_items,
        "total_amount": result["total_amount"]
    }



def clear_cart(cart):

    validate_cart(cart)

    return []

def checkout_cart(
    user_id,
    cart,
    food_model,
    order_model
):

    validate_cart(cart)

    if not cart:
        raise ValueError("Cart is empty.")

    if not user_id:
        raise ValueError("User ID is required.")

    order = place_order(
        user_id,
        cart,
        food_model,
        order_model
    )

    if not order:
        raise RuntimeError(
            "Order creation failed."
        )

    return {
        "success": True,
        "message": "Order placed successfully.",
        "order": order,
        "cart": []
    }

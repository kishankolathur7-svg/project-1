
"""
Foodie's Restaurant Website
Menu Service
"""

from decimal import Decimal, InvalidOperation


# Allowed food fields
ALLOWED_FIELDS = {
    "name",
    "description",
    "price",
    "category",
    "image_url",
    "is_available"
}


# 1. Validate food price
def validate_price(price):

    try:
        price = Decimal(str(price))

        if not price.is_finite() or price <= 0:
            raise ValueError(
                "Food price must be greater than zero."
            )

        rounded = price.quantize(Decimal("0.01"))

        if price != rounded:
            raise ValueError(
                "Price cannot exceed two decimal places."
            )

        return str(rounded)

    except InvalidOperation:
        raise ValueError("Invalid food price.")


# 2. Validate food information
def validate_food_data(data, partial=False):

    if not isinstance(data, dict) or not data:
        raise ValueError("Invalid food data.")

    normalized_data = dict(data)
    if "available" in normalized_data and "is_available" not in normalized_data:
        normalized_data["is_available"] = normalized_data.pop("available")

    unknown_fields = set(normalized_data) - ALLOWED_FIELDS

    if unknown_fields:
        raise ValueError("Unsupported food fields.")

    validated = {}

    # Required fields for new food items
    if not partial:

        required_fields = {
            "name",
            "price",
            "category"
        }

        if not required_fields.issubset(normalized_data):
            raise ValueError(
                "Name, price and category are required."
            )

    # Validate text fields
    for field in [
        "name",
        "description",
        "category",
        "image_url"
    ]:

        if field in normalized_data:

            raw_value = normalized_data[field]

            if raw_value is None and field in {"description", "image_url"}:
                validated[field] = None
                continue

            if not isinstance(raw_value, str):
                raise ValueError(
                    f"{field} must be a string."
                )

            value = raw_value.strip()

            if field in {"name", "category"} and not value:
                raise ValueError(
                    f"{field} cannot be empty."
                )

            validated[field] = value or (None if field in {"description", "image_url"} else value)

    # Validate price
    if "price" in normalized_data:
        validated["price"] = validate_price(
            normalized_data["price"]
        )

    # Validate availability
    if "is_available" in normalized_data:

        if type(normalized_data["is_available"]) is not bool:
            raise ValueError(
                "Availability must be True or False."
            )

        validated["is_available"] = normalized_data["is_available"]

    elif not partial:

        validated["is_available"] = True

    return validated


# 3. Retrieve all available food items
def get_all_foods(food_model):

    foods = food_model.get_all_foods()

    return [
        food for food in foods
        if food.get("is_available", False)
    ]


# 4. Retrieve a particular food item
def get_food_by_id(food_id, food_model):

    if not food_id:
        raise ValueError("Food ID is required.")

    food = food_model.get_food_by_id(food_id)

    if not food or not food.get("is_available", False):
        raise ValueError("Food item not found.")

    return food


# 5. Filter food by category
def get_foods_by_category(category, food_model):

    if not isinstance(category, str) or not category.strip():
        raise ValueError("Category is required.")

    category = category.strip().lower()

    foods = get_all_foods(food_model)

    return [
        food for food in foods
        if (food.get("category") or "").lower() == category
    ]


# 6. Search food items
def search_food(keyword, food_model):

    if not isinstance(keyword, str) or not keyword.strip():
        raise ValueError("Search keyword is required.")

    keyword = keyword.strip().lower()

    foods = get_all_foods(food_model)

    return [
        food for food in foods
        if keyword in food["name"].lower()
        or keyword in (
            food.get("description") or ""
        ).lower()
    ]


# ADMIN OPERATIONS
# These functions must only be called by
# routes that verify administrator permissions.


# 7. Add a new food item
def add_food(data, food_model):

    validated_data = validate_food_data(data)

    return food_model.create_food(
        validated_data
    )


# 8. Update food information
def update_food(food_id, data, food_model):

    food = food_model.get_food_by_id(food_id)

    if not food:
        raise ValueError("Food item not found.")

    validated_data = validate_food_data(
        data,
        partial=True
    )

    return food_model.update_food(
        food_id,
        validated_data
    )


# 9. Remove food from the customer menu
def delete_food(food_id, food_model):

    food = food_model.get_food_by_id(food_id)

    if not food:
        raise ValueError("Food item not found.")

    # Soft deletion preserves historical orders
    return food_model.update_food(
        food_id,
        {"is_available": False}
    )


# 10. Update food availability
def update_availability(
    food_id,
    is_available,
    food_model
):

    if type(is_available) is not bool:
        raise ValueError(
            "Availability must be True or False."
        )

    food = food_model.get_food_by_id(food_id)

    if not food:
        raise ValueError("Food item not found.")

    return food_model.update_food(
        food_id,
        {"is_available": is_available}
    )
    
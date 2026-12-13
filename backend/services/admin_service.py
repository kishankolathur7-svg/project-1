
"""
Foodie's Restaurant Website
Admin Service
"""

from decimal import Decimal

from backend.services.auth_services import get_user

from backend.services.menu_service import (
    add_food,
    update_food,
    delete_food
)

from backend.services.order_service import (
    update_order_status
)

from backend.services.reservation_service import (
    update_reservation_status
)

from backend.services.payment_service import (
    update_payment_status
)


# 1. Verify administrator
def verify_admin(access_token):

    if not access_token:
        raise PermissionError(
            "Authentication is required."
        )

    response = get_user(access_token)

    user = response.user

    if not user:
        raise PermissionError("Invalid user.")

    metadata = user.app_metadata or {}
    if metadata.get("role") == "admin":
        return user

    from backend.models import user as user_model
    profile = user_model.get_profile_by_id(user.id)
    if profile and profile.get("role") == "admin":
        return user

    raise PermissionError(
        "Administrator access required."
    )


# 2. Calculate collected revenue
def calculate_revenue(payments):

    total = Decimal("0.00")

    for payment in payments:

        if payment.get("status") == "paid":

            amount = Decimal(
                str(payment["amount"])
            )

            if not amount.is_finite() or amount < 0:
                raise ValueError(
                    "Invalid payment amount."
                )

            total += amount

    return str(
        total.quantize(Decimal("0.01"))
    )


# 3. Get dashboard statistics
def get_dashboard_stats(
    access_token,
    user_model,
    food_model,
    order_model,
    reservation_model,
    payment_model
):

    verify_admin(access_token)

    customers = user_model.get_all_users()

    foods = food_model.get_all_foods()

    orders = order_model.get_all_orders()

    reservations = (
        reservation_model.get_all_reservations()
    )

    payments = payment_model.get_all_payments()

    return {
        "total_customers": sum(
            1 for user in customers
            if user.get("role") == "customer"
        ),

        "total_food_items": len(foods),

        "available_food_items": sum(
            1 for food in foods
            if food.get("is_available") is True
        ),

        "total_orders": len(orders),

        "pending_orders": sum(
            1 for order in orders
            if (order.get("status") or "").lower() in {"pending", "placed", "preparing", "ready"}
        ),

        "delivered_orders": sum(
            1 for order in orders
            if (order.get("status") or "").lower() in {"delivered", "completed"}
        ),

        "total_reservations": len(reservations),

        "pending_reservations": sum(
            1 for reservation in reservations
            if (reservation.get("status") or "").lower() == "pending"
        ),

        "confirmed_reservations": sum(
            1 for reservation in reservations
            if (reservation.get("status") or "").lower() == "confirmed"
        ),

        "total_revenue": calculate_revenue(
            payments
        ),

        "currency": "INR"
    }


# 4. Get all customers
def get_all_customers(
    access_token,
    user_model
):

    verify_admin(access_token)

    users = user_model.get_all_users()

    return [
        {
            "id": user.get("id"),
            "name": user.get("name"),
            "full_name": user.get("full_name") or user.get("name"),
            "email": user.get("email"),
            "phone": user.get("phone"),
            "address": user.get("address"),
            "city": user.get("city"),
            "pincode": user.get("pincode"),
            "created_at": user.get("created_at"),
        }
        for user in users
        if user.get("role") == "customer"
    ]


# 5. Get all orders
def get_all_orders(
    access_token,
    order_model
):

    verify_admin(access_token)

    return order_model.get_all_orders()


# 6. Get all reservations
def get_all_reservations(
    access_token,
    reservation_model
):

    verify_admin(access_token)

    return reservation_model.get_all_reservations()


# 7. Get all menu items
def get_all_menu_items(
    access_token,
    food_model
):

    verify_admin(access_token)

    return food_model.get_all_foods()


# 8. Add food
def admin_add_food(
    access_token,
    data,
    food_model
):

    verify_admin(access_token)

    return add_food(
        data,
        food_model
    )


# 9. Update food
def admin_update_food(
    access_token,
    food_id,
    data,
    food_model
):

    verify_admin(access_token)

    return update_food(
        food_id,
        data,
        food_model
    )


# 10. Delete food (soft delete)
def admin_delete_food(
    access_token,
    food_id,
    food_model
):

    verify_admin(access_token)

    return delete_food(
        food_id,
        food_model
    )


# 11. Update order status
def admin_update_order_status(
    access_token,
    order_id,
    new_status,
    order_model
):

    verify_admin(access_token)

    return update_order_status(
        order_id,
        new_status,
        order_model
    )


# 12. Update reservation status
def admin_update_reservation_status(
    access_token,
    reservation_id,
    new_status,
    reservation_model
):

    verify_admin(access_token)

    return update_reservation_status(
        reservation_id,
        new_status,
        reservation_model
    )


# 13. Update COD payment status
def admin_update_payment_status(
    access_token,
    payment_id,
    new_status,
    payment_model
):

    verify_admin(access_token)

    payment = payment_model.get_payment_by_id(
        payment_id
    )

    if not payment:
        raise ValueError("Payment not found.")

    if payment.get("payment_method") != "cod":
        raise PermissionError(
            "Online payments require gateway verification."
        )

    if new_status not in {
        "paid", "failed", "cancelled"
    }:
        raise ValueError(
            "Unsupported manual payment status."
        )

    return update_payment_status(
        payment_id,
        new_status,
        payment_model
    )

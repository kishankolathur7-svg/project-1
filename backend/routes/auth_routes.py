"""Authentication and customer profile API."""

from flask import Blueprint, current_app, jsonify, request

from backend.services.auth_services import (
    register_user,
    login_user,
    get_user,
    logout_user,
)

from importlib import import_module

try:
    AuthApiError = getattr(import_module("supabase_auth.errors"), "AuthApiError")
except ImportError:
    try:
        AuthApiError = getattr(import_module("gotrue.errors"), "AuthApiError")
    except (ImportError, AttributeError):
        class AuthApiError(Exception):
            pass


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


def get_access_token():
    authorization = request.headers.get("Authorization", "")
    parts = authorization.split()

    if len(parts) != 2:
        raise PermissionError("Authentication token is required.")

    if parts[0].lower() != "bearer":
        raise PermissionError("Invalid authorization format.")

    return parts[1]


def get_json_data():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        raise ValueError("Invalid JSON request.")

    return data


def authenticated_user():
    response = get_user(get_access_token())

    if not response.user:
        raise PermissionError("Invalid user.")

    return response.user


def synchronize_profile(user):
    from backend.models import user as user_model

    metadata = user.user_metadata or {}
    app_metadata = user.app_metadata or {}

    profile = user_model.get_profile_by_id(user.id)

    role = "customer"

    if (
        app_metadata.get("role") == "admin"
        or (profile and profile.get("role") == "admin")
    ):
        role = "admin"
    elif (
        app_metadata.get("role") == "staff"
        or (profile and profile.get("role") == "staff")
    ):
        role = "staff"

    full_name = (
        metadata.get("full_name")
        or metadata.get("name")
        or (profile or {}).get("full_name")
        or "Customer"
    )

    customer = user_model.get_customer_by_user_id(user.id)

    if not customer or not profile:
        customer = user_model.get_or_create_customer_for_user(
            user.id,
            full_name=(customer or {}).get("full_name") or full_name,
            email=user.email,
            phone=(customer or {}).get("phone") or metadata.get("phone"),
            role=role,
        )

    return {
        "id": str(user.id),
        "email": user.email,
        "name": customer.get("full_name") or full_name,
        "full_name": customer.get("full_name") or full_name,
        "role": role,
        "customer_id": customer.get("id"),
        "phone": customer.get("phone"),
        "address": customer.get("address"),
        "city": customer.get("city"),
        "pincode": customer.get("pincode"),
    }, customer


def handle_error(error):
    if isinstance(error, (PermissionError, AuthApiError)):
        return jsonify(
            success=False,
            message="Authentication failed."
        ), 401

    if isinstance(error, ValueError):
        return jsonify(
            success=False,
            message=str(error)
        ), 400

    current_app.logger.exception("Authentication operation failed")

    return jsonify(
        success=False,
        message="Unable to complete the authentication request."
    ), 500


@auth_bp.post("/register")
def register():
    try:
        data = get_json_data()

        name = data.get("full_name") or data.get("name")
        email = data.get("email")
        password = data.get("password")

        if not all(
            isinstance(value, str) and value.strip()
            for value in (name, email, password)
        ):
            raise ValueError("Name, email and password are required.")

        if len(password) < 8:
            raise ValueError("Use at least eight password characters.")

        register_user(name.strip(), email.strip(), password)

        return jsonify(
            success=True,
            message="Registration requested. Confirm your email if required."
        ), 200

    except AuthApiError:
        return jsonify(
            success=False,
            message="Registration failed."
        ), 400

    except Exception as error:
        return handle_error(error)


@auth_bp.post("/login")
def login():
    try:
        data = get_json_data()

        email = data.get("email")
        password = data.get("password")

        if not isinstance(email, str) or not email.strip():
            raise ValueError("Email is required.")

        if not isinstance(password, str) or not password:
            raise ValueError("Password is required.")

        response = login_user(email.strip(), password)

        if not response.user or not response.session:
            raise PermissionError("Login failed.")

        user, customer = synchronize_profile(response.user)

        return jsonify(
            success=True,
            message="Login successful.",
            user=user,
            access_token=response.session.access_token,
            refresh_token=response.session.refresh_token,
        ), 200

    except Exception as error:
        return handle_error(error)


@auth_bp.get("/profile")
def profile():
    try:
        user, customer = synchronize_profile(authenticated_user())

        return jsonify(
            success=True,
            user=user,
            customer=customer,
        ), 200

    except Exception as error:
        return handle_error(error)


@auth_bp.route("/profile", methods=["PUT", "PATCH"])
def update_profile():
    try:
        from backend.models import user as user_model

        auth_user = authenticated_user()
        data = get_json_data()

        full_name = data.get("full_name") or data.get("name")
        phone = data.get("phone")

        if not isinstance(full_name, str) or not full_name.strip():
            raise ValueError("Full name is required.")

        if not isinstance(phone, str) or not phone.strip():
            raise ValueError("Phone number is required.")

        updates = {
            "full_name": full_name.strip(),
            "phone": phone.strip(),
        }

        if len(updates["full_name"]) > 150 or len(updates["phone"]) > 30:
            raise ValueError("Name or phone number is too long.")

        for field, max_length in (
            ("address", 1000),
            ("city", 100),
            ("pincode", 12),
        ):
            if field in data:
                value = data[field]

                if not isinstance(value, str):
                    raise ValueError(f"Invalid {field}.")

                if len(value.strip()) > max_length:
                    raise ValueError(f"{field} is too long.")

                updates[field] = value.strip()

        synchronize_profile(auth_user)

        customer = user_model.update_customer_by_user_id(
            auth_user.id,
            updates,
        )

        if not customer:
            raise RuntimeError("Could not save profile.")

        return jsonify(
            success=True,
            message="Profile updated successfully.",
            customer=customer,
        ), 200

    except Exception as error:
        return handle_error(error)


@auth_bp.post("/logout")
def logout():
    try:
        access_token = get_access_token()
        data = get_json_data()

        refresh_token = data.get("refresh_token")

        if not isinstance(refresh_token, str) or not refresh_token.strip():
            raise ValueError("Refresh token is required.")

        logout_user(access_token, refresh_token)

        return jsonify(
            success=True,
            message="Logged out successfully."
        ), 200

    except Exception as error:
        return handle_error(error)
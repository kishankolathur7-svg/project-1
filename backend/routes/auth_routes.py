
"""
Foodie's Restaurant Website
Authentication Routes
"""

from flask import Blueprint, request, jsonify, current_app

from backend.services.auth_services import (
    register_user,
    login_user,
    get_user,
    logout_user
)

try:
    from supabase_auth.errors import AuthApiError
except ImportError:
    from gotrue.errors import AuthApiError


# Create authentication blueprint
auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


# Extract access token from request headers
def get_access_token():

    authorization = request.headers.get(
        "Authorization", ""
    )

    parts = authorization.split()

    if len(parts) != 2:
        raise PermissionError(
            "Authentication token is required."
        )

    if parts[0].lower() != "bearer":
        raise PermissionError(
            "Invalid authorization format."
        )

    return parts[1]


# Read JSON request data
def get_json_data():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        raise ValueError("Invalid JSON request.")

    return data


# 1. Register a new customer
@auth_bp.route("/register", methods=["POST"])
def register():

    try:

        data = get_json_data()

        name = data.get("name") or data.get("full_name")
        email = data.get("email")
        password = data.get("password")
        phone = data.get("phone")

        if not all(
            isinstance(value, str)
            for value in [name, email, password]
        ):
            raise ValueError(
                "Name, email and password are required."
            )

        response = register_user(name, email, password)

        if getattr(response, "user", None):
            try:
                from backend.models import user as user_model
                user_model.get_or_create_customer_for_user(
                    response.user.id,
                    full_name=name.strip(),
                    email=email.strip(),
                    phone=phone.strip() if isinstance(phone, str) and phone.strip() else None,
                    role="customer",
                )
            except Exception:
                current_app.logger.exception("Customer profile sync failed after registration")

        return jsonify({
            "success": True,
            "message": (
                "Registration request completed. "
                "Check your email if confirmation is required."
            )
        }), 200

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except AuthApiError:

        return jsonify({
            "success": False,
            "message": "Registration failed."
        }), 400

    except Exception:

        current_app.logger.exception(
            "Registration error"
        )

        return jsonify({
            "success": False,
            "message": "Internal server error."
        }), 500


# 2. Login customer
@auth_bp.route("/login", methods=["POST"])
def login():

    try:

        data = get_json_data()

        email = data.get("email")
        password = data.get("password")

        if not isinstance(email, str):
            raise ValueError("Email is required.")

        if not isinstance(password, str):
            raise ValueError("Password is required.")

        response = login_user(email, password)

        if not response.user or not response.session:

            return jsonify({
                "success": False,
                "message": "Login failed."
            }), 401

        role = (response.user.app_metadata or {}).get("role", "customer")
        full_name = (
            (response.user.user_metadata or {}).get("name")
            or (response.user.user_metadata or {}).get("full_name")
        )
        phone = (response.user.user_metadata or {}).get("phone")

        try:
            from backend.models import user as user_model
            profile = user_model.get_profile_by_id(response.user.id)
            if profile and profile.get("role"):
                role = profile["role"]
            user_model.get_or_create_customer_for_user(
                response.user.id,
                full_name=full_name,
                email=response.user.email,
                phone=phone,
                role=role,
            )
        except Exception:
            current_app.logger.exception("Customer profile sync failed during login")

        return jsonify({
            "success": True,
            "message": "Login successful.",

            "user": {
                "id": response.user.id,
                "email": response.user.email,
                "name": full_name,
                "role": role
            },

            "access_token": (
                response.session.access_token
            ),

            "refresh_token": (
                response.session.refresh_token
            )

        }), 200

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except AuthApiError:

        return jsonify({
            "success": False,
            "message": "Invalid credentials or login failed."
        }), 401

    except Exception:

        current_app.logger.exception("Login error")

        return jsonify({
            "success": False,
            "message": "Internal server error."
        }), 500


# 3. Get authenticated user profile
@auth_bp.route("/profile", methods=["GET"])
def profile():

    try:

        access_token = get_access_token()

        response = get_user(access_token)

        user = response.user

        if not user:
            raise PermissionError("Invalid user.")

        user_meta = user.user_metadata or {}
        app_meta = user.app_metadata or {}
        full_name = user_meta.get("full_name") or user_meta.get("name")
        role = app_meta.get("role", "customer")
        customer = None

        try:
            from backend.models import user as user_model
            db_profile = user_model.get_profile_by_id(user.id)
            if db_profile:
                role = db_profile.get("role") or role
                full_name = full_name or db_profile.get("full_name")
            customer = user_model.get_or_create_customer_for_user(
                user.id,
                full_name=full_name,
                email=user.email,
                phone=user_meta.get("phone"),
                role=role,
            )
        except Exception:
            current_app.logger.exception("Customer lookup failed on profile fetch")

        return jsonify({
            "success": True,

            "user": {
                "id": user.id,
                "email": user.email,
                "name": (customer or {}).get("full_name") or full_name,
                "full_name": (customer or {}).get("full_name") or full_name,
                "role": role,
                "customer_id": (customer or {}).get("id"),
                "phone": (customer or {}).get("phone") or user_meta.get("phone"),
                "address": (customer or {}).get("address"),
                "city": (customer or {}).get("city"),
                "pincode": (customer or {}).get("pincode"),
            },
            "customer": customer

        }), 200

    except (PermissionError, AuthApiError):

        return jsonify({
            "success": False,
            "message": "Unauthorized access."
        }), 401

    except Exception:

        current_app.logger.exception("Profile error")

        return jsonify({
            "success": False,
            "message": "Internal server error."
        }), 500


# 3b. Update authenticated customer profile
@auth_bp.route("/profile", methods=["PUT", "PATCH"])
def update_profile():

    try:

        access_token = get_access_token()

        response = get_user(access_token)

        user = response.user

        if not user:
            raise PermissionError("Invalid user.")

        data = get_json_data()

        full_name = data.get("full_name") or data.get("name")
        phone = data.get("phone")
        address = data.get("address", "")
        city = data.get("city", "")
        pincode = data.get("pincode", "")

        if not isinstance(full_name, str) or not full_name.strip():
            raise ValueError("Full name is required.")

        if not isinstance(phone, str) or not phone.strip():
            raise ValueError("Phone number is required.")

        from backend.models import user as user_model
        user_model.get_or_create_customer_for_user(
            user.id,
            full_name=full_name.strip(),
            email=user.email,
            phone=phone.strip(),
        )
        updated_customer = user_model.update_customer_by_user_id(
            user.id,
            {
                "full_name": full_name.strip(),
                "phone": phone.strip(),
                "address": address.strip() if isinstance(address, str) else "",
                "city": city.strip() if isinstance(city, str) else "",
                "pincode": pincode.strip() if isinstance(pincode, str) else "",
            }
        )

        return jsonify({
            "success": True,
            "message": "Profile updated successfully.",
            "customer": updated_customer
        }), 200

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except (PermissionError, AuthApiError):

        return jsonify({
            "success": False,
            "message": "Unauthorized access."
        }), 401

    except Exception:

        current_app.logger.exception("Profile update error")

        return jsonify({
            "success": False,
            "message": "Internal server error."
        }), 500


# 4. Logout authenticated user
@auth_bp.route("/logout", methods=["POST"])
def logout():

    try:

        access_token = get_access_token()

        data = get_json_data()

        refresh_token = data.get("refresh_token")

        if (
            not isinstance(refresh_token, str)
            or not refresh_token.strip()
        ):
            raise ValueError(
                "Refresh token is required."
            )

        logout_user(
            access_token,
            refresh_token
        )

        return jsonify({
            "success": True,
            "message": "Logout successful."
        }), 200

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except (PermissionError, AuthApiError):

        return jsonify({
            "success": False,
            "message": "Invalid authentication."
        }), 401

    except Exception:

        current_app.logger.exception("Logout error")

        return jsonify({
            "success": False,
            "message": "Internal server error."
        }), 500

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

        name = data.get("name")
        email = data.get("email")
        password = data.get("password")

        if not all(
            isinstance(value, str)
            for value in [name, email, password]
        ):
            raise ValueError(
                "Name, email and password are required."
            )

        register_user(name, email, password)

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

        return jsonify({
            "success": True,
            "message": "Login successful.",

            "user": {
                "id": response.user.id,
                "email": response.user.email,
                "name": (
                    response.user.user_metadata or {}
                ).get("name")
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

        return jsonify({
            "success": True,

            "user": {
                "id": user.id,
                "email": user.email,

                "name": (
                    user.user_metadata or {}
                ).get("name"),

                "role": (
                    user.app_metadata or {}
                ).get("role", "customer")
            }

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
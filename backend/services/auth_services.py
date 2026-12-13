
"""
Foodie's Restaurant Website
Authentication Service
"""

import importlib

try:
    flask = importlib.import_module("flask")
    current_app = flask.current_app
except (ImportError, AttributeError):
    current_app = None  # Fallback for environments where Flask is not installed

try:
    supabase_module = importlib.import_module("supabase")
    create_client = supabase_module.create_client
except (ImportError, AttributeError):
    create_client = None  # Fallback for environments where Supabase is not installed


# 1. Initialize Supabase client
def get_supabase_client():

    url = current_app.config.get("SUPABASE_URL")
    key = current_app.config.get("SUPABASE_KEY")

    if not url or not key:
        raise RuntimeError(
            "Supabase credentials are missing."
        )

    return create_client(url, key)


# 2. Register a new customer
def register_user(name, email, password):

    name = name.strip()
    email = email.strip()

    # Validate customer details
    if not name or not email or not password:
        raise ValueError("All fields are required.")

    if len(password) < 8:
        raise ValueError(
            "Password must contain at least 8 characters."
        )

    # Initialize Supabase
    supabase = get_supabase_client()

    # Create customer account
    response = supabase.auth.sign_up({
        "email": email,
        "password": password,
        "options": {
            "data": {
                "name": name
            }
        }
    })

    return response


# 3. Login an existing customer
def login_user(email, password):

    email = email.strip()

    # Validate login details
    if not email or not password:
        raise ValueError(
            "Email and password are required."
        )

    supabase = get_supabase_client()

    # Authenticate customer
    response = supabase.auth.sign_in_with_password({
        "email": email,
        "password": password
    })

    return response


# 4. Retrieve authenticated customer
def get_user(access_token):

    if not access_token:
        raise ValueError("Access token is required.")

    supabase = get_supabase_client()

    response = supabase.auth.get_user(access_token)

    return response


# 5. Logout customer
def logout_user(access_token, refresh_token):

    if not access_token or not refresh_token:
        raise ValueError(
            "Authentication tokens are required."
        )

    supabase = get_supabase_client()

    # Restore customer session
    supabase.auth.set_session(
        access_token,
        refresh_token
    )

    # Sign out customer
    supabase.auth.sign_out()

    return {
        "message": "Logout successful."
    }

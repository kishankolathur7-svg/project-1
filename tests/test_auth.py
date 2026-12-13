"""
Foodie's authentication, homepage, profile and reservation tests.
"""

from contextlib import contextmanager
from datetime import date, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import database.database as db_module

from backend import create_app
from backend.models import Base


# ==========================================
# TEMPORARY DATABASE FIXTURE
# ==========================================

@pytest.fixture()
def client_and_db(monkeypatch):

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    testing_session = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    Base.metadata.create_all(bind=engine)

    @contextmanager
    def test_session():

        session = testing_session()

        try:
            yield session
            session.commit()

        except Exception:
            session.rollback()
            raise

        finally:
            session.close()

    monkeypatch.setattr(
        db_module,
        "engine",
        engine
    )

    monkeypatch.setattr(
        db_module,
        "SessionLocal",
        testing_session
    )

    for model in (
        "food",
        "order",
        "reservation",
        "user",
        "payment",
    ):

        monkeypatch.setattr(
            f"backend.models.{model}.get_db_session",
            test_session
        )

    import backend as backend_pkg

    monkeypatch.setattr(
        backend_pkg,
        "engine",
        engine
    )

    app = create_app()

    app.config["TESTING"] = True

    try:

        with app.test_client() as client:

            yield client, test_session

    finally:

        engine.dispose()


# ==========================================
# HOMEPAGE AND HEALTH TEST
# ==========================================

def test_health_and_home_endpoints(client_and_db):

    client, _ = client_and_db

    response = client.get("/")

    assert response.status_code == 302

    assert response.headers["Location"].endswith(
        "/templates/index.html"
    )

    homepage = client.get(
        "/",
        follow_redirects=True
    )

    assert homepage.status_code == 200

    assert b"Foodie" in homepage.data

    health = client.get("/api/health")

    assert health.status_code == 200

    assert health.get_json()["database"] == "connected"


# ==========================================
# FRONTEND ASSET TESTS
# ==========================================

@pytest.mark.parametrize(
    "path",
    [
        "/css/foodies-modern.css",
        "/js/main.js",
        "/js/menu.js",
        "/js/homepage-menu.js",
        "/js/api.js",
    ]
)
def test_frontend_assets_exist(client_and_db, path):

    client, _ = client_and_db

    response = client.get(path)

    assert response.status_code == 200

    assert len(response.data) > 0


# ==========================================
# LOGIN AND PROFILE TEST
# ==========================================

def test_auth_login_and_profile_sync(
    client_and_db,
    monkeypatch
):

    client, _ = client_and_db

    user_id = str(uuid4())

    fake_user = SimpleNamespace(
        id=user_id,
        email="customer@example.com",
        user_metadata={
            "name": "Aarav Sharma",
            "phone": "9876543210",
        },
        app_metadata={
            "role": "customer",
        },
    )

    fake_session = SimpleNamespace(
        access_token="valid-customer-token",
        refresh_token="valid-refresh-token",
    )

    monkeypatch.setattr(
        "backend.routes.auth_routes.login_user",
        lambda email, password: SimpleNamespace(
            user=fake_user,
            session=fake_session
        ),
    )

    monkeypatch.setattr(
        "backend.routes.auth_routes.get_user",
        lambda token: SimpleNamespace(
            user=fake_user
            if token == "valid-customer-token"
            else None
        ),
    )

    login = client.post(
        "/api/auth/login",
        json={
            "email": "customer@example.com",
            "password": "Password123",
        }
    )

    assert login.status_code == 200

    assert login.get_json()["user"]["id"] == user_id

    headers = {
        "Authorization": "Bearer valid-customer-token"
    }

    profile = client.get(
        "/api/auth/profile",
        headers=headers
    )

    assert profile.status_code == 200

    data = profile.get_json()

    assert data["user"]["email"] == (
        "customer@example.com"
    )

    assert data["customer"]["user_id"] == user_id

    updated = client.put(
        "/api/auth/profile",
        headers=headers,
        json={
            "full_name": "Aarav S.",
            "phone": "9876543210",
            "address": "12 MG Road",
            "city": "Hyderabad",
            "pincode": "500001",
        },
    )

    assert updated.status_code == 200

    assert updated.get_json()["customer"]["city"] == (
        "Hyderabad"
    )


# ==========================================
# RESERVATION AND ADMIN SECURITY TEST
# ==========================================

def test_reservation_submission_retrieval_and_admin_update(
    client_and_db,
    monkeypatch
):

    client, _ = client_and_db

    customer_user = SimpleNamespace(
        id=str(uuid4()),
        email="guest@example.com",
        user_metadata={"name": "Priya"},
        app_metadata={"role": "customer"},
    )

    admin_user = SimpleNamespace(
        id=str(uuid4()),
        email="admin@example.com",
        user_metadata={"name": "Admin"},
        app_metadata={"role": "admin"},
    )

    def fake_get_user(token):

        if token == "cust-token":
            return SimpleNamespace(
                user=customer_user
            )

        if token == "admin-token":
            return SimpleNamespace(
                user=admin_user
            )

        raise PermissionError("Invalid user.")

    monkeypatch.setattr(
        "backend.routes.reservation_routes.get_user",
        fake_get_user
    )

    monkeypatch.setattr(
        "backend.routes.cart_routes.get_user",
        fake_get_user
    )

    monkeypatch.setattr(
        "backend.services.admin_service.get_user",
        fake_get_user
    )

    tomorrow = (
        date.today() + timedelta(days=1)
    ).isoformat()

    customer_headers = {
        "Authorization": "Bearer cust-token"
    }

    admin_headers = {
        "Authorization": "Bearer admin-token"
    }

    # Check reservation availability.

    availability = client.post(
        "/api/reservations/availability",
        json={
            "reservation_date": tomorrow,
            "reservation_time": "19:00",
            "guests": 4,
        },
    )

    assert availability.status_code == 200

    assert availability.get_json()["available"] is True

    # Create an authenticated reservation.

    booking = client.post(
        "/api/reservations/",
        headers=customer_headers,
        json={
            "customer_name": "Priya Nair",
            "phone": "9876501234",
            "email": "priya@example.com",
            "reservation_date": tomorrow,
            "reservation_time": "19:00",
            "guests": 4,
            "special_request": "Window seat",
        },
    )

    assert booking.status_code == 201

    reservation_id = (
        booking.get_json()["reservation"]["id"]
    )

    # Retrieve customer reservations.

    reservations = client.get(
        "/api/reservations/",
        headers=customer_headers,
    )

    assert reservations.status_code == 200

    assert reservations.get_json()["count"] == 1

    # Customers must not have administrator permissions.

    denied = client.patch(
        f"/api/reservations/{reservation_id}/status",
        headers=customer_headers,
        json={
            "status": "confirmed"
        },
    )

    assert denied.status_code == 403

    # Administrator confirms the reservation.

    confirmed = client.patch(
        f"/api/reservations/{reservation_id}/status",
        headers=admin_headers,
        json={
            "status": "confirmed"
        },
    )

    assert confirmed.status_code == 200

    assert (
        confirmed.get_json()["reservation"]["status"]
        == "Confirmed"
    )

    # Guest reservations must also work.

    guest = client.post(
        "/api/reservations/",
        json={
            "customer_name": "Walk-in Guest",
            "phone": "9123456789",
            "email": "walkin@example.com",
            "reservation_date": tomorrow,
            "reservation_time": "18:00",
            "guests": 2,
        },
    )

    assert guest.status_code == 201
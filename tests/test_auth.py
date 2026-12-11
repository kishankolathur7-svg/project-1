"""Authentication, profile sync, and reservation endpoint tests."""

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


@pytest.fixture()
def client_and_db(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    @contextmanager
    def _test_session():
        session = TestingSession()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    monkeypatch.setattr(db_module, "engine", engine)
    monkeypatch.setattr(db_module, "SessionLocal", TestingSession)
    monkeypatch.setattr("backend.models.food.get_db_session", _test_session)
    monkeypatch.setattr("backend.models.order.get_db_session", _test_session)
    monkeypatch.setattr("backend.models.reservation.get_db_session", _test_session)
    monkeypatch.setattr("backend.models.user.get_db_session", _test_session)
    monkeypatch.setattr("backend.models.payment.get_db_session", _test_session)
    import backend as backend_pkg
    monkeypatch.setattr(backend_pkg, "engine", engine)

    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client, _test_session


def test_health_and_home_endpoints(client_and_db):
    client, _ = client_and_db

    home_res = client.get("/")
    assert home_res.status_code == 200
    assert home_res.get_json()["success"] is True

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.get_json()["database"] == "connected"


def test_auth_login_and_profile_sync(client_and_db, monkeypatch):
    client, _ = client_and_db
    user_id = str(uuid4())

    fake_user = SimpleNamespace(
        id=user_id,
        email="customer@example.com",
        user_metadata={"name": "Aarav Sharma", "phone": "9876543210"},
        app_metadata={"role": "customer"},
    )
    fake_session = SimpleNamespace(
        access_token="valid-customer-token",
        refresh_token="valid-refresh-token",
    )

    monkeypatch.setattr(
        "backend.routes.auth_routes.login_user",
        lambda email, password: SimpleNamespace(user=fake_user, session=fake_session),
    )
    monkeypatch.setattr(
        "backend.routes.auth_routes.get_user",
        lambda token: SimpleNamespace(user=fake_user if token == "valid-customer-token" else None),
    )

    login_res = client.post(
        "/api/auth/login",
        json={"email": "customer@example.com", "password": "Password123"},
    )
    assert login_res.status_code == 200
    assert login_res.get_json()["user"]["id"] == user_id

    profile_res = client.get(
        "/api/auth/profile",
        headers={"Authorization": "Bearer valid-customer-token"},
    )
    assert profile_res.status_code == 200
    profile_data = profile_res.get_json()
    assert profile_data["user"]["email"] == "customer@example.com"
    assert profile_data["customer"]["user_id"] == user_id

    update_res = client.put(
        "/api/auth/profile",
        headers={"Authorization": "Bearer valid-customer-token"},
        json={
            "full_name": "Aarav S.",
            "phone": "9876543210",
            "address": "12 MG Road",
            "city": "Hyderabad",
            "pincode": "500001",
        },
    )
    assert update_res.status_code == 200
    assert update_res.get_json()["customer"]["city"] == "Hyderabad"


def test_reservation_submission_retrieval_and_admin_update(client_and_db, monkeypatch):
    client, _ = client_and_db
    user_id = str(uuid4())
    admin_id = str(uuid4())

    customer_user = SimpleNamespace(
        id=user_id,
        email="guest@example.com",
        user_metadata={"name": "Priya"},
        app_metadata={"role": "customer"},
    )
    admin_user = SimpleNamespace(
        id=admin_id,
        email="admin@example.com",
        user_metadata={"name": "Admin"},
        app_metadata={"role": "admin"},
    )

    def _fake_get_user(token):
        if token == "cust-token":
            return SimpleNamespace(user=customer_user)
        if token == "admin-token":
            return SimpleNamespace(user=admin_user)
        raise PermissionError("Invalid user.")

    monkeypatch.setattr("backend.routes.reservation_routes.get_user", _fake_get_user)
    monkeypatch.setattr("backend.routes.cart_routes.get_user", _fake_get_user)
    monkeypatch.setattr("backend.services.admin_service.get_user", _fake_get_user)

    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    # Check availability
    avail_res = client.post(
        "/api/reservations/availability",
        json={"reservation_date": tomorrow, "reservation_time": "19:00", "guests": 4},
    )
    assert avail_res.status_code == 200
    assert avail_res.get_json()["available"] is True

    # Submit authenticated reservation
    book_res = client.post(
        "/api/reservations/",
        headers={"Authorization": "Bearer cust-token"},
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
    assert book_res.status_code == 201
    reservation = book_res.get_json()["reservation"]
    res_id = reservation["id"]

    # Retrieve customer reservations
    list_res = client.get(
        "/api/reservations/",
        headers={"Authorization": "Bearer cust-token"},
    )
    assert list_res.status_code == 200
    assert list_res.get_json()["count"] == 1

    # Non-admin cannot update status
    forbid_res = client.patch(
        f"/api/reservations/{res_id}/status",
        headers={"Authorization": "Bearer cust-token"},
        json={"status": "confirmed"},
    )
    assert forbid_res.status_code == 403

    # Admin confirms reservation
    admin_res = client.patch(
        f"/api/reservations/{res_id}/status",
        headers={"Authorization": "Bearer admin-token"},
        json={"status": "confirmed"},
    )
    assert admin_res.status_code == 200
    assert admin_res.get_json()["reservation"]["status"] == "confirmed"

    # Guest reservation works without auth header
    guest_res = client.post(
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
    assert guest_res.status_code == 201

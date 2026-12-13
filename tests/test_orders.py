"""Order creation, backend total calculation, payment sync, and status tests."""

from contextlib import contextmanager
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
def order_client(monkeypatch):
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
    monkeypatch.setattr("backend.models.user.get_db_session", _test_session)
    monkeypatch.setattr("backend.models.payment.get_db_session", _test_session)
    import backend as backend_pkg
    monkeypatch.setattr(backend_pkg, "engine", engine)

    cust_id = str(uuid4())
    admin_id = str(uuid4())

    customer_user = SimpleNamespace(
        id=cust_id,
        email="buyer@example.com",
        user_metadata={"name": "Rohan"},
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

    monkeypatch.setattr("backend.routes.order_routes.get_user", _fake_get_user)
    monkeypatch.setattr("backend.routes.cart_routes.get_user", _fake_get_user)
    monkeypatch.setattr("backend.services.admin_service.get_user", _fake_get_user)

    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_order_creation_totals_and_admin_workflow(order_client):
    # Admin adds two foods
    f1 = order_client.post(
        "/api/menu/",
        headers={"Authorization": "Bearer admin-token"},
        json={"name": "Butter Chicken", "price": 250, "category": "Main Course"},
    ).get_json()["food"]

    f2 = order_client.post(
        "/api/menu/",
        headers={"Authorization": "Bearer admin-token"},
        json={"name": "Garlic Naan", "price": 50, "category": "Starters"},
    ).get_json()["food"]

    # Authenticated customer places an order with delivery fee
    order_res = order_client.post(
        "/api/orders/",
        headers={"Authorization": "Bearer cust-token"},
        json={
            "customer": {
                "name": "Rohan Verma",
                "phone": "9876543210",
                "email": "buyer@example.com",
                "address": "42 Jubilee Hills",
                "city": "Hyderabad",
                "pincode": "500033",
            },
            "items": [
                {"food_id": f1["id"], "quantity": 2},
                {"food_id": f2["id"], "quantity": 3},
            ],
            "payment_method": "Cash on Delivery",
            "delivery_fee": 40,
        },
    )
    assert order_res.status_code == 201
    order = order_res.get_json()["order"]
    assert order["subtotal"] == "650.00"
    assert order["delivery_fee"] == "40.00"
    assert order["total"] == "690.00"
    assert len(order["items"]) == 2
    assert order["order_number"].startswith("FD-")

    # Customer retrieves order history and details
    history_res = order_client.get(
        "/api/orders/",
        headers={"Authorization": "Bearer cust-token"},
    )
    assert history_res.status_code == 200
    assert history_res.get_json()["count"] == 1

    detail_res = order_client.get(
        f"/api/orders/{order['id']}",
        headers={"Authorization": "Bearer cust-token"},
    )
    assert detail_res.status_code == 200
    assert detail_res.get_json()["order"]["total"] == "690.00"

    # Admin updates order status
    status_res = order_client.patch(
        f"/api/orders/{order['id']}/status",
        headers={"Authorization": "Bearer admin-token"},
        json={"status": "preparing"},
    )
    assert status_res.status_code == 200
    assert status_res.get_json()["order"]["status"] == "Preparing"

    # Guest checkout works without auth header
    guest_res = order_client.post(
        "/api/orders/",
        json={
            "customer": {
                "name": "Guest Buyer",
                "phone": "9111122233",
                "address": "10 Banjara Hills",
            },
            "items": [{"menu_item_id": f1["id"], "quantity": 1}],
        },
    )
    assert guest_res.status_code == 201
    assert guest_res.get_json()["order"]["total"] == "290.00"

    # Admin dashboard stats reflect orders and customers
    dash_res = order_client.get(
        "/api/admin/dashboard",
        headers={"Authorization": "Bearer admin-token"},
    )
    assert dash_res.status_code == 200
    stats = dash_res.get_json()["dashboard"]
    assert stats["total_orders"] == 2
    assert stats["total_food_items"] == 2

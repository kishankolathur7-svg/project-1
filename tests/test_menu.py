"""Menu CRUD, filtering, and authorization tests."""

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
def menu_client(monkeypatch):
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
    monkeypatch.setattr("backend.models.user.get_db_session", _test_session)
    import backend as backend_pkg
    monkeypatch.setattr(backend_pkg, "engine", engine)

    admin_user = SimpleNamespace(
        id=str(uuid4()),
        email="admin@example.com",
        user_metadata={"name": "Admin"},
        app_metadata={"role": "admin"},
    )
    customer_user = SimpleNamespace(
        id=str(uuid4()),
        email="user@example.com",
        user_metadata={"name": "Customer"},
        app_metadata={"role": "customer"},
    )

    def _fake_get_user(token):
        if token == "admin-token":
            return SimpleNamespace(user=admin_user)
        if token == "cust-token":
            return SimpleNamespace(user=customer_user)
        raise PermissionError("Invalid user.")

    monkeypatch.setattr("backend.services.admin_service.get_user", _fake_get_user)

    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_menu_crud_and_filtering(menu_client):
    # Unauthorized POST rejected
    unauth = menu_client.post(
        "/api/menu/",
        json={"name": "Dosa", "price": 120, "category": "Starters"},
    )
    assert unauth.status_code == 401

    # Non-admin POST rejected
    non_admin = menu_client.post(
        "/api/menu/",
        headers={"Authorization": "Bearer cust-token"},
        json={"name": "Dosa", "price": 120, "category": "Starters"},
    )
    assert non_admin.status_code == 403

    # Admin creates two items
    create_1 = menu_client.post(
        "/api/menu/",
        headers={"Authorization": "Bearer admin-token"},
        json={
            "name": "Chicken Biryani",
            "description": "Fragrant basmati rice",
            "price": 249,
            "category": "Biryani",
            "is_available": True,
        },
    )
    assert create_1.status_code == 201
    item_1 = create_1.get_json()["food"]

    create_2 = menu_client.post(
        "/api/menu/",
        headers={"Authorization": "Bearer admin-token"},
        json={
            "name": "Paneer Tikka",
            "description": "Charcoal grilled paneer",
            "price": 199,
            "category": "Starters",
            "available": True,
        },
    )
    assert create_2.status_code == 201
    item_2 = create_2.get_json()["food"]

    # Public menu fetch
    list_res = menu_client.get("/api/menu/")
    assert list_res.status_code == 200
    assert list_res.get_json()["count"] == 2

    # Category filter
    cat_res = menu_client.get("/api/menu/category/Biryani")
    assert cat_res.status_code == 200
    assert cat_res.get_json()["count"] == 1
    assert cat_res.get_json()["foods"][0]["name"] == "Chicken Biryani"

    # Search
    search_res = menu_client.get("/api/menu/search?q=paneer")
    assert search_res.status_code == 200
    assert search_res.get_json()["count"] == 1

    # Update item
    update_res = menu_client.put(
        f"/api/menu/{item_1['id']}",
        headers={"Authorization": "Bearer admin-token"},
        json={"price": 269},
    )
    assert update_res.status_code == 200
    assert update_res.get_json()["food"]["price"] == "269.00"

    # Disable availability hides item from customer menu
    avail_res = menu_client.patch(
        f"/api/menu/{item_2['id']}/availability",
        headers={"Authorization": "Bearer admin-token"},
        json={"is_available": False},
    )
    assert avail_res.status_code == 200
    assert avail_res.get_json()["food"]["is_available"] is False

    list_after = menu_client.get("/api/menu/")
    assert list_after.get_json()["count"] == 1

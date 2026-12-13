from test_orders import order_client


ADMIN_HEADERS = {
    "Authorization": "Bearer admin-token"
}

CUSTOMER_HEADERS = {
    "Authorization": "Bearer cust-token"
}


def create_test_food(client):

    response = client.post(
        "/api/menu/",
        headers=ADMIN_HEADERS,
        json={
            "name": "Test Biryani",
            "description": "Restaurant test item",
            "category": "Biryani",
            "price": 200,
            "is_available": True,
        },
    )

    assert response.status_code == 201

    return response.get_json()["food"]


def create_test_order(client, food_id):

    return client.post(
        "/api/orders/",
        headers=CUSTOMER_HEADERS,
        json={
            "customer": {
                "name": "Test Customer",
                "phone": "9876543210",
                "email": "customer@example.com",
                "address": "Test Street",
                "city": "Chennai",
                "pincode": "600001",
            },

            "items": [
                {
                    "food_id": food_id,
                    "quantity": 2,
                    "price": 1,
                }
            ],

            # Attempted price and status manipulation
            "delivery_fee": -100,
            "total": 1,
            "status": "completed",
            "payment_status": "paid",
            "payment_method": "cod",
        },
    )


def test_customer_cannot_manipulate_price(order_client):

    food = create_test_food(order_client)

    response = create_test_order(
        order_client,
        food["id"],
    )

    assert response.status_code == 201

    order = response.get_json()["order"]

    assert order["subtotal"] == "400.00"
    assert order["delivery_fee"] == "40.00"
    assert order["total"] == "440.00"

    assert order["status"] == "Placed"
    assert order["payment_status"] == "Pending"


def test_customer_cannot_change_menu_price(order_client):

    food = create_test_food(order_client)

    response = order_client.put(
        f"/api/menu/{food['id']}",
        headers=CUSTOMER_HEADERS,
        json={
            "price": 1
        },
    )

    assert response.status_code == 403


def test_customer_cannot_change_order_status(order_client):

    food = create_test_food(order_client)

    response = create_test_order(
        order_client,
        food["id"],
    )

    assert response.status_code == 201

    order = response.get_json()["order"]

    update_response = order_client.patch(
        f"/api/orders/{order['id']}/status",
        headers=CUSTOMER_HEADERS,
        json={
            "status": "completed",
            "payment_status": "paid",
        },
    )

    assert update_response.status_code == 403


def test_admin_can_update_order_status(order_client):

    food = create_test_food(order_client)

    response = create_test_order(
        order_client,
        food["id"],
    )

    assert response.status_code == 201

    order = response.get_json()["order"]

    update_response = order_client.patch(
        f"/api/orders/{order['id']}/status",
        headers=ADMIN_HEADERS,
        json={
            "status": "ready"
        },
    )

    assert update_response.status_code == 200

    updated_order = update_response.get_json()["order"]

    assert updated_order["status"] == "Ready"


def test_invalid_order_status_transition(order_client):

    food = create_test_food(order_client)

    response = create_test_order(
        order_client,
        food["id"],
    )

    assert response.status_code == 201

    order = response.get_json()["order"]

    endpoint = f"/api/orders/{order['id']}/status"

    ready_response = order_client.patch(
        endpoint,
        headers=ADMIN_HEADERS,
        json={
            "status": "ready"
        },
    )

    assert ready_response.status_code == 200

    invalid_response = order_client.patch(
        endpoint,
        headers=ADMIN_HEADERS,
        json={
            "status": "preparing"
        },
    )

    assert invalid_response.status_code == 400


def test_payment_status_synchronization(order_client):

    food = create_test_food(order_client)

    response = create_test_order(
        order_client,
        food["id"],
    )

    assert response.status_code == 201

    order = response.get_json()["order"]

    update_response = order_client.patch(
        f"/api/orders/{order['id']}/status",
        headers=ADMIN_HEADERS,
        json={
            "payment_status": "paid"
        },
    )

    assert update_response.status_code == 200

    updated_order = update_response.get_json()["order"]

    assert updated_order["payment_status"] == "Paid"

    payment_response = order_client.get(
        f"/api/payments/order/{order['id']}",
        headers=CUSTOMER_HEADERS,
    )

    assert payment_response.status_code == 200

    payment = payment_response.get_json()["payment"]

    assert payment["status"] == "paid"
    assert payment["amount"] == "440.00"


def test_guest_order_not_visible_to_customer(order_client):

    food = create_test_food(order_client)

    response = order_client.post(
        "/api/orders/",
        json={
            "customer": {
                "name": "Guest Customer",
                "phone": "9876543210",
                "address": "Guest Address",
            },
            "items": [
                {
                    "food_id": food["id"],
                    "quantity": 1,
                }
            ],
        },
    )

    assert response.status_code == 201

    order = response.get_json()["order"]

    detail_response = order_client.get(
        f"/api/orders/{order['id']}",
        headers=CUSTOMER_HEADERS,
    )

    assert detail_response.status_code == 404
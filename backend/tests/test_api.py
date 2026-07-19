import os
from pathlib import Path

TEST_DB = Path(__file__).parent / "test_kitchenops.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["SECRET_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from app.main import app


def auth_headers(client: TestClient, email: str = "admin@kitchenops.io") -> dict[str, str]:
    response = client.post("/api/auth/login", json={"email": email, "password": "Kitchen123!"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_health_and_login():
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        headers = auth_headers(client)
        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["role"] == "super_admin"


def test_dashboard_and_order_flow():
    with TestClient(app) as client:
        headers = auth_headers(client, "manager@kitchenops.io")
        dashboard = client.get("/api/dashboard/summary", headers=headers)
        assert dashboard.status_code == 200
        assert dashboard.json()["metrics"]["total_orders"] > 0

        menu = client.get("/api/menu", headers=headers).json()
        payload = {
            "branch_id": 1,
            "customer_name": "Test Customer",
            "customer_phone": "+91 9999999999",
            "channel": "Direct",
            "payment_status": "paid",
            "payment_method": "UPI",
            "delivery_address": "Test Address",
            "delivery_fee": 30,
            "items": [{"menu_item_id": menu[0]["id"], "item_name": menu[0]["name"], "quantity": 2, "unit_price": menu[0]["price"], "station": menu[0]["station"]}],
        }
        created = client.post("/api/orders", json=payload, headers=headers)
        assert created.status_code == 201, created.text
        order_id = created.json()["id"]
        accepted = client.post(f"/api/orders/{order_id}/transition", json={"status": "accepted"}, headers=headers)
        assert accepted.status_code == 200
        assert accepted.json()["status"] == "accepted"


def test_inventory_adjustment():
    with TestClient(app) as client:
        headers = auth_headers(client, "inventory@kitchenops.io")
        items = client.get("/api/inventory", headers=headers).json()
        before = items[0]["quantity"]
        updated = client.post(f"/api/inventory/{items[0]['id']}/adjust", json={"change": 2.5, "reason": "Goods received"}, headers=headers)
        assert updated.status_code == 200
        assert updated.json()["quantity"] == before + 2.5

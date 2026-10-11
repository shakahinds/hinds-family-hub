import pytest
import sys
import os

# Add backend dir to path
sys.path.insert(0, os.path.dirname(__file__) + "/..")

from fastapi.testclient import TestClient
from database import init_db, get_db

from main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """Initialize a fresh DB before each test, then clean up."""
    init_db()
    yield
    # Clean up tables
    with get_db() as db:
        db.execute("DELETE FROM groceries")
        db.execute("DELETE FROM piggy_banks")
        db.execute("DELETE FROM chores")
        db.execute("DELETE FROM vacation")
        db.commit()


# ── Groceries ──
class TestGroceries:
    def test_list_empty(self):
        resp = client.get("/api/groceries")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_add_grocery(self):
        resp = client.post("/api/groceries", json={"name": "Milk"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Milk"
        assert data["checked"] is False

    def test_list_after_add(self):
        client.post("/api/groceries", json={"name": "Eggs"})
        resp = client.get("/api/groceries")
        assert len(resp.json()) == 1
        assert resp.json()[0]["name"] == "Eggs"

    def test_update_check(self):
        # Add first
        add_resp = client.post("/api/groceries", json={"name": "Bread"})
        item_id = add_resp.json()["id"]
        # Then update
        resp = client.put(f"/api/groceries/{item_id}", json={"checked": True})
        assert resp.status_code == 200
        # Verify
        list_resp = client.get("/api/groceries")
        assert list_resp.json()[0]["checked"] is True

    def test_delete_grocery(self):
        add_resp = client.post("/api/groceries", json={"name": "Snacks"})
        item_id = add_resp.json()["id"]
        resp = client.delete(f"/api/groceries/{item_id}")
        assert resp.status_code == 200
        assert len(client.get("/api/groceries").json()) == 0

    def test_delete_not_found(self):
        resp = client.delete("/api/groceries/999")
        assert resp.status_code == 404

    def test_invalid_name_empty(self):
        resp = client.post("/api/groceries", json={"name": ""})
        assert resp.status_code == 422  # Validation error


# ── Piggy Banks ──
class TestPiggy:
    def test_list_piggy(self):
        resp = client.get("/api/piggy")
        assert resp.status_code == 200
        data = resp.json()
        names = [p["name"] for p in data]
        assert "caylee" in names
        assert "sarah" in names

    def test_deposit(self):
        resp = client.post("/api/piggy/deposit", json={"name": "caylee", "amount": 10.0})
        assert resp.status_code == 200
        assert resp.json()["balance"] == 10.0

    def test_deposit_updates_balance(self):
        client.post("/api/piggy/deposit", json={"name": "sarah", "amount": 5.0})
        client.post("/api/piggy/deposit", json={"name": "sarah", "amount": 5.0})
        resp = client.get("/api/piggy")
        sarah = [p for p in resp.json() if p["name"] == "sarah"][0]
        assert sarah["balance"] == 10.0

    def test_withdraw(self):
        client.post("/api/piggy/deposit", json={"name": "caylee", "amount": 20.0})
        resp = client.post("/api/piggy/withdraw", json={"name": "caylee", "amount": 7.0})
        assert resp.status_code == 200
        assert resp.json()["balance"] == 13.0

    def test_withdraw_insufficient(self):
        resp = client.post("/api/piggy/withdraw", json={"name": "caylee", "amount": 100.0})
        assert resp.status_code == 400

    def test_withdraw_invalid_name(self):
        resp = client.post("/api/piggy/withdraw", json={"name": "shaka", "amount": 5.0})
        assert resp.status_code == 422  # Validation error


# ── Chores ──
class TestChores:
    def test_list_empty(self):
        resp = client.get("/api/chores")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_add_chore(self):
        resp = client.post("/api/chores", json={"name": "Clean Room", "assigned_to": "caylee"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "Clean Room"


# ── Vacation ──
class TestVacation:
    def test_list_empty(self):
        resp = client.get("/api/vacation")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_add_vacation(self):
        resp = client.post("/api/vacation", json={"label": "Family Trip", "date": "2026-12-20"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["label"] == "Family Trip"
        assert data["date"] == "2026-12-20"


# ── Health ──
class TestHealth:
    def test_health_ok(self):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
        assert "Hinds Family Hub API" in resp.json()["service"]

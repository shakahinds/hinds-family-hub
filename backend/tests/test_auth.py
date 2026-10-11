import sys
import os
sys.path.insert(0, os.path.dirname(__file__) + "/..")

from fastapi.testclient import TestClient

from database import init_db

from main import app

client = TestClient(app)


class TestAuth:
    @classmethod
    def setup_class(cls):
        """Initialize DB once before all auth tests."""
        init_db()

    def test_verify_correct_pin(self):
        resp = client.post("/api/auth/verify", json={"pin": "1234"})
        assert resp.status_code == 200
        assert resp.json()["ok"] is True

    def test_verify_wrong_pin(self):
        resp = client.post("/api/auth/verify", json={"pin": "9999"})
        assert resp.status_code == 403
        assert "Wrong" in resp.json()["detail"]

    def test_wrong_length(self):
        resp = client.post("/api/auth/verify", json={"pin": "12"})
        assert resp.status_code == 422

    def test_non_numeric(self):
        resp = client.post("/api/auth/verify", json={"pin": "abcd"})
        assert resp.status_code == 422

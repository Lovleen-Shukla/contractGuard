"""
Integration tests for Flask API routes.

Tests the full HTTP layer: request → response.
Uses the test client with an in-memory DB.
"""

import json
import pytest


class TestSampleAPI:
    def test_list_users_returns_200(self, client):
        response = client.get("/api/users")
        assert response.status_code == 200
        data = response.get_json()
        assert "users" in data
        assert "total" in data
        assert len(data["users"]) == 3

    def test_get_user_returns_correct_user(self, client):
        response = client.get("/api/users/1")
        assert response.status_code == 200
        data = response.get_json()
        assert data["id"] == 1
        assert data["username"] == "alice"

    def test_get_user_not_found_returns_404(self, client):
        response = client.get("/api/users/9999")
        assert response.status_code == 404
        data = response.get_json()
        assert "error" in data
        assert data["error"] == "not_found"

    def test_list_products_returns_200(self, client):
        response = client.get("/api/products")
        assert response.status_code == 200
        data = response.get_json()
        assert "products" in data

    def test_create_order_success(self, client):
        response = client.post(
            "/api/orders",
            json={"user_id": 1, "product_ids": [1, 2]},
        )
        assert response.status_code == 201
        data = response.get_json()
        assert data["status"] == "pending"
        assert data["user_id"] == 1

    def test_create_order_missing_fields_returns_400(self, client):
        response = client.post("/api/orders", json={"user_id": 1})
        assert response.status_code == 400


class TestContractGuardAPI:
    def test_stats_endpoint(self, client):
        response = client.get("/api/cg/stats")
        assert response.status_code == 200
        data = response.get_json()
        assert "total_requests" in data
        assert "drift_count" in data
        assert "pass_rate" in data

    def test_logs_endpoint(self, client):
        # Make a real request first to generate a log
        client.get("/api/users")
        response = client.get("/api/cg/logs")
        assert response.status_code == 200
        data = response.get_json()
        assert "logs" in data
        assert "total" in data

    def test_drift_events_endpoint(self, client):
        response = client.get("/api/cg/drift-events")
        assert response.status_code == 200
        data = response.get_json()
        assert "events" in data

    def test_create_alert_rule_success(self, client):
        response = client.post(
            "/api/cg/alert-rules",
            json={
                "name": "Test Rule",
                "endpoint": "/api/users",
                "threshold": 3,
                "window_minutes": 10,
            },
        )
        assert response.status_code == 201
        data = response.get_json()
        assert data["state"] == "active"
        assert data["name"] == "Test Rule"

    def test_create_alert_rule_validation_error(self, client):
        response = client.post(
            "/api/cg/alert-rules",
            json={"name": "Bad Rule", "endpoint": "/api/x", "threshold": -1, "window_minutes": 5},
        )
        assert response.status_code == 400
        data = response.get_json()
        assert data["error"] == "validation_error"

    def test_create_alert_rule_missing_body(self, client):
        response = client.post("/api/cg/alert-rules", data="not json")
        assert response.status_code == 400

    def test_resolve_nonexistent_rule_returns_404(self, client):
        response = client.post("/api/cg/alert-rules/9999/resolve")
        assert response.status_code == 404

    def test_resolve_active_rule_returns_409(self, client):
        """Cannot resolve an active rule — it must be triggered first."""
        create_response = client.post(
            "/api/cg/alert-rules",
            json={"name": "Active Rule", "endpoint": "/api/x", "threshold": 5, "window_minutes": 10},
        )
        rule_id = create_response.get_json()["id"]
        resolve_response = client.post(f"/api/cg/alert-rules/{rule_id}/resolve")
        assert resolve_response.status_code == 409

    def test_list_alert_rules(self, client):
        client.post(
            "/api/cg/alert-rules",
            json={"name": "Rule 1", "endpoint": "/api/users", "threshold": 3, "window_minutes": 5},
        )
        response = client.get("/api/cg/alert-rules")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data["rules"]) >= 1


class TestDriftDetection:
    def test_drifted_endpoint_creates_drift_event(self, client):
        """Calling the intentionally drifted endpoint should create a drift log."""
        # Call the drifted endpoint
        client.get("/api/users/drifted")

        # Check that a drift was recorded
        stats = client.get("/api/cg/stats").get_json()
        assert stats["drift_count"] >= 1

    def test_correct_endpoint_does_not_drift(self, client):
        """Calling a correct endpoint should not increase drift count."""
        before = client.get("/api/cg/stats").get_json()["drift_count"]
        client.get("/api/users")
        after = client.get("/api/cg/stats").get_json()["drift_count"]
        assert after == before

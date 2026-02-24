"""
Tests for ValidationEngine.

Covers: valid payload, missing required field, wrong type,
extra unexpected field, unchecked (no spec entry), engine errors.
"""

import pytest
from app.services.validation_engine import ValidationEngine


@pytest.fixture
def engine(spec_path):
    return ValidationEngine(spec_path)


class TestValidationEnginePassCases:
    def test_valid_user_response(self, engine):
        body = {
            "id": 1,
            "username": "alice",
            "email": "alice@example.com",
            "role": "admin",
            "created_at": "2024-01-01T00:00:00Z",
        }
        result = engine.validate("GET", "/api/users/1", 200, body)
        assert result.status == "pass"
        assert result.diff == []

    def test_valid_user_list_response(self, engine):
        body = {
            "users": [
                {"id": 1, "username": "alice", "email": "alice@example.com",
                 "role": "admin", "created_at": "2024-01-01T00:00:00Z"}
            ],
            "total": 1,
        }
        result = engine.validate("GET", "/api/users", 200, body)
        assert result.status == "pass"

    def test_valid_product_list(self, engine):
        body = {
            "products": [
                {"id": 1, "name": "Widget", "price_cents": 999, "in_stock": True}
            ]
        }
        result = engine.validate("GET", "/api/products", 200, body)
        assert result.status == "pass"


class TestValidationEngineFailCases:
    def test_missing_required_field(self, engine):
        """Missing 'role' field should be flagged as drift."""
        body = {
            "id": 1,
            "username": "alice",
            "email": "alice@example.com",
            # 'role' is missing
            "created_at": "2024-01-01T00:00:00Z",
        }
        result = engine.validate("GET", "/api/users/1", 200, body)
        assert result.status == "fail"
        assert len(result.diff) > 0
        issues = [d["issue"] for d in result.diff]
        assert "missing_required" in issues

    def test_wrong_type(self, engine):
        """price_cents as string instead of integer should be caught."""
        body = {
            "products": [
                {"id": 1, "name": "Widget", "price_cents": "999", "in_stock": True}
            ]
        }
        result = engine.validate("GET", "/api/products", 200, body)
        assert result.status == "fail"
        issues = [d["issue"] for d in result.diff]
        assert "wrong_type" in issues

    def test_extra_field_caught(self, engine):
        """Extra field 'password_hash' should be caught as drift."""
        body = {
            "id": 1,
            "username": "alice",
            "email": "alice@example.com",
            "role": "admin",
            "created_at": "2024-01-01T00:00:00Z",
            "password_hash": "secret",  # Not in spec
        }
        result = engine.validate("GET", "/api/users/1", 200, body)
        assert result.status == "fail"
        issues = [d["issue"] for d in result.diff]
        assert "extra_field" in issues

    def test_renamed_field(self, engine):
        """user_name instead of username — missing required + no extra_field."""
        body = {
            "id": 1,
            "user_name": "alice",  # Wrong field name
            "email": "alice@example.com",
            "role": "admin",
            "created_at": "2024-01-01T00:00:00Z",
        }
        result = engine.validate("GET", "/api/users/1", 200, body)
        assert result.status == "fail"


class TestValidationEngineUncheckedCases:
    def test_unknown_endpoint_returns_unchecked(self, engine):
        """Endpoints not in the spec return 'unchecked', not fail."""
        result = engine.validate("GET", "/api/some-unknown-route", 200, {"data": "anything"})
        assert result.status == "unchecked"

    def test_non_json_content_returns_unchecked(self, engine):
        """Empty/non-dict payloads that don't match any known schema."""
        result = engine.validate("GET", "/api/users/1", 500, {"error": "server error"})
        # 500 not in spec, so unchecked
        assert result.status == "unchecked"

    def test_engine_handles_invalid_spec_path_gracefully(self):
        """Engine with bad spec path returns unchecked, doesn't crash."""
        engine = ValidationEngine("/nonexistent/path/openapi.yaml")
        result = engine.validate("GET", "/api/users/1", 200, {"id": 1})
        assert result.status == "unchecked"

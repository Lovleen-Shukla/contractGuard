"""
Pytest configuration and shared fixtures.

Design: Tests use an in-memory SQLite DB and the real app factory.
No mocking of the DB — we test the real service layer behavior.
"""

import pytest
import os
import sys

# Ensure backend is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db as _db


@pytest.fixture(scope="session")
def spec_path():
    return os.path.join(os.path.dirname(__file__), "..", "openapi.yaml")


@pytest.fixture
def app(spec_path):
    """Create a test Flask app with in-memory SQLite."""
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "OPENAPI_SPEC_PATH": spec_path,
        "CG_SKIP_PREFIXES": ["/api/cg/"],
    })
    with test_app.app_context():
        _db.create_all()
        yield test_app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db_session(app):
    with app.app_context():
        yield _db.session

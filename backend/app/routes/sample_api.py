"""
Sample API Routes — these are the routes ContractGuard monitors.

These routes simulate a real product API. Some routes have intentional
drift modes to demonstrate ContractGuard catching violations.
"""

import random
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request

sample_bp = Blueprint("sample", __name__)

# --- Simulated data store ---
USERS = [
    {"id": 1, "username": "alice", "email": "alice@example.com", "role": "admin", "created_at": "2024-01-15T10:00:00Z"},
    {"id": 2, "username": "bob", "email": "bob@example.com", "role": "user", "created_at": "2024-02-20T14:30:00Z"},
    {"id": 3, "username": "charlie", "email": "charlie@example.com", "role": "viewer", "created_at": "2024-03-10T09:15:00Z"},
]

PRODUCTS = [
    {"id": 1, "name": "Laptop Pro", "price_cents": 149900, "in_stock": True, "category": "Electronics"},
    {"id": 2, "name": "Mechanical Keyboard", "price_cents": 12900, "in_stock": True, "category": "Accessories"},
    {"id": 3, "name": "USB-C Hub", "price_cents": 4999, "in_stock": False, "category": "Accessories"},
]

ORDERS = []
_order_counter = [1]


# ---- Users ----

@sample_bp.route("/api/users", methods=["GET"])
def list_users():
    """Returns correct response matching the spec."""
    return jsonify({"users": USERS, "total": len(USERS)})


@sample_bp.route("/api/users/<int:user_id>", methods=["GET"])
def get_user(user_id: int):
    user = next((u for u in USERS if u["id"] == user_id), None)
    if not user:
        return jsonify({"error": "not_found", "message": f"User {user_id} not found"}), 404
    return jsonify(user)


@sample_bp.route("/api/users/drifted", methods=["GET"])
def get_user_drifted():
    """
    INTENTIONAL DRIFT DEMO: Returns user_name instead of username,
    missing 'role' field, and adds an unexpected 'password_hash' field.
    ContractGuard will catch this.
    """
    return jsonify({
        "id": 99,
        "user_name": "drifted_user",   # DRIFT: should be 'username'
        "email": "drifted@example.com",
        # DRIFT: 'role' is missing (required field)
        "created_at": "2024-01-01T00:00:00Z",
        "password_hash": "abc123",     # DRIFT: extra field not in spec
    })


# ---- Products ----

@sample_bp.route("/api/products", methods=["GET"])
def list_products():
    return jsonify({"products": PRODUCTS})


@sample_bp.route("/api/products/drifted", methods=["GET"])
def list_products_drifted():
    """
    INTENTIONAL DRIFT DEMO: price_cents returned as string instead of integer.
    """
    drifted = [
        {**p, "price_cents": str(p["price_cents"])}  # DRIFT: type changed to string
        for p in PRODUCTS
    ]
    return jsonify({"products": drifted})


# ---- Orders ----

@sample_bp.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True)
    if not data or "user_id" not in data or "product_ids" not in data:
        return jsonify({"error": "validation_error", "message": "user_id and product_ids required"}), 400

    total_cents = sum(
        p["price_cents"] for p in PRODUCTS if p["id"] in data["product_ids"]
    )

    order = {
        "id": _order_counter[0],
        "user_id": data["user_id"],
        "product_ids": data["product_ids"],
        "status": "pending",
        "total_cents": total_cents,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    ORDERS.append(order)
    _order_counter[0] += 1
    return jsonify(order), 201


@sample_bp.route("/api/orders/<int:order_id>", methods=["GET"])
def get_order(order_id: int):
    order = next((o for o in ORDERS if o["id"] == order_id), None)
    if not order:
        return jsonify({"error": "not_found", "message": f"Order {order_id} not found"}), 404
    return jsonify(order)

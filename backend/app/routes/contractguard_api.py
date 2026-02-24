"""
ContractGuard Internal API Routes.

These endpoints serve the React dashboard.
They are NOT monitored by the interceptor (see CG_SKIP_PREFIXES config).
"""

from datetime import datetime
from flask import Blueprint, jsonify, request
from pydantic import ValidationError as PydanticValidationError
from app import db
from app.models.schemas import AlertRuleCreate
from app.services import log_service, alert_service

cg_bp = Blueprint("contractguard", __name__, url_prefix="/api/cg")


def _parse_datetime(value: str):
    """Parse ISO datetime string, return None on failure."""
    if not value:
        return None
    try:
        from dateutil import parser
        return parser.parse(value).replace(tzinfo=None)
    except Exception:
        return None


# ---- Logs & Stats ----

@cg_bp.route("/logs", methods=["GET"])
def get_logs():
    since = _parse_datetime(request.args.get("since"))
    endpoint = request.args.get("endpoint")
    status = request.args.get("status", "all")
    limit = min(int(request.args.get("limit", 50)), 200)

    logs, total = log_service.get_logs(
        db_session=db.session,
        since=since,
        endpoint=endpoint,
        status=status if status != "all" else None,
        limit=limit,
    )
    return jsonify({"logs": [l.to_dict() for l in logs], "total": total})


@cg_bp.route("/stats", methods=["GET"])
def get_stats():
    stats = log_service.get_stats(db.session)
    return jsonify(stats)


@cg_bp.route("/drift-events", methods=["GET"])
def get_drift_events():
    limit = min(int(request.args.get("limit", 20)), 100)
    events = log_service.get_drift_events(db.session, limit=limit)
    return jsonify({"events": [e.to_dict() for e in events]})


# ---- Alert Rules ----

@cg_bp.route("/alert-rules", methods=["GET"])
def list_alert_rules():
    rules = alert_service.get_all_rules(db.session)
    return jsonify({"rules": [r.to_dict() for r in rules]})


@cg_bp.route("/alert-rules", methods=["POST"])
def create_alert_rule():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "invalid_input", "message": "JSON body required"}), 400

    try:
        rule_data = AlertRuleCreate(**data)
    except PydanticValidationError as e:
        errors = [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
        return jsonify({"error": "validation_error", "message": "; ".join(errors)}), 400

    rule = alert_service.create_rule(db.session, rule_data)
    return jsonify(rule.to_dict()), 201


@cg_bp.route("/alert-rules/<int:rule_id>/resolve", methods=["POST"])
def resolve_alert_rule(rule_id: int):
    try:
        rule = alert_service.resolve_rule(db.session, rule_id)
        return jsonify(rule.to_dict())
    except ValueError as e:
        return jsonify({"error": "not_found", "message": str(e)}), 404
    except alert_service.InvalidStateTransitionError as e:
        return jsonify({"error": "invalid_state", "message": str(e)}), 409


# ---- Demo Endpoint ----

@cg_bp.route("/demo/trigger-drift", methods=["POST"])
def trigger_demo_drift():
    """
    Calls the /api/users/drifted endpoint internally to generate
    a demo drift event. Useful for demonstrations.
    """
    import requests as req
    try:
        # Fire a request to the drifted endpoint (it will be intercepted)
        req.get("http://localhost:5000/api/users/drifted", timeout=2)
        req.get("http://localhost:5000/api/products/drifted", timeout=2)
    except Exception:
        pass  # Even if the internal request fails, return success
    return jsonify({"message": "Demo drift triggered. Check the dashboard."})

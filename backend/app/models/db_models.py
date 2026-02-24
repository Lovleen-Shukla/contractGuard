"""
SQLAlchemy database models.

Design: Thin DB models — no business logic here.
All logic lives in service layer.
"""

from datetime import datetime
from app import db


class RequestLog(db.Model):
    __tablename__ = "request_logs"

    id = db.Column(db.Integer, primary_key=True)
    endpoint = db.Column(db.String(255), nullable=False, index=True)
    method = db.Column(db.String(10), nullable=False)
    status_code = db.Column(db.Integer, nullable=False)
    # "pass", "fail", "unchecked" (no spec entry found)
    validation_status = db.Column(db.String(20), nullable=False, default="unchecked")
    response_time_ms = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    # FK to drift event if validation failed
    drift_event_id = db.Column(db.Integer, db.ForeignKey("drift_events.id"), nullable=True)
    drift_event = db.relationship("DriftEvent", backref="request_logs")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "endpoint": self.endpoint,
            "method": self.method,
            "status_code": self.status_code,
            "validation_status": self.validation_status,
            "response_time_ms": self.response_time_ms,
            "created_at": self.created_at.isoformat() + "Z",
            "drift_event_id": self.drift_event_id,
        }


class DriftEvent(db.Model):
    __tablename__ = "drift_events"

    id = db.Column(db.Integer, primary_key=True)
    endpoint = db.Column(db.String(255), nullable=False, index=True)
    method = db.Column(db.String(10), nullable=False)
    status_code = db.Column(db.Integer, nullable=False)
    # JSON array of diff items: [{field, issue, expected, received}]
    diff_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self) -> dict:
        import json
        return {
            "id": self.id,
            "endpoint": self.endpoint,
            "method": self.method,
            "status_code": self.status_code,
            "diff": json.loads(self.diff_json),
            "created_at": self.created_at.isoformat() + "Z",
        }


class AlertRule(db.Model):
    __tablename__ = "alert_rules"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    endpoint = db.Column(db.String(255), nullable=False)
    # Drift count threshold within window_minutes to trigger
    threshold = db.Column(db.Integer, nullable=False)
    window_minutes = db.Column(db.Integer, nullable=False)
    # State machine: active → triggered → resolved → active
    state = db.Column(db.String(20), nullable=False, default="active")
    triggered_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "endpoint": self.endpoint,
            "threshold": self.threshold,
            "window_minutes": self.window_minutes,
            "state": self.state,
            "triggered_at": self.triggered_at.isoformat() + "Z" if self.triggered_at else None,
            "created_at": self.created_at.isoformat() + "Z",
        }


class AlertTrigger(db.Model):
    """Records each time an AlertRule fired."""
    __tablename__ = "alert_triggers"

    id = db.Column(db.Integer, primary_key=True)
    rule_id = db.Column(db.Integer, db.ForeignKey("alert_rules.id"), nullable=False)
    drift_count = db.Column(db.Integer, nullable=False)
    triggered_at = db.Column(db.DateTime, default=datetime.utcnow)
    rule = db.relationship("AlertRule", backref="triggers")

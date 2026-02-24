"""
Log Service — records request logs and drift events to the database.

Design: All functions accept db as a parameter (never use current_app).
This makes every function unit-testable without Flask context.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.db_models import RequestLog, DriftEvent
from app.models.schemas import ValidationResult

logger = logging.getLogger(__name__)


def record_request(
    db_session,
    endpoint: str,
    method: str,
    status_code: int,
    response_time_ms: Optional[int],
    validation_result: ValidationResult,
) -> RequestLog:
    """
    Record a single API request and its validation result.
    Creates a DriftEvent if validation failed.
    """
    drift_event = None

    if validation_result.status == "fail" and validation_result.diff:
        drift_event = DriftEvent(
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            diff_json=json.dumps([
                d if isinstance(d, dict) else d.model_dump()
                for d in validation_result.diff
            ]),
        )
        db_session.add(drift_event)
        db_session.flush()  # Get the ID before creating the log

    log = RequestLog(
        endpoint=endpoint,
        method=method,
        status_code=status_code,
        validation_status=validation_result.status,
        response_time_ms=response_time_ms,
        drift_event_id=drift_event.id if drift_event else None,
    )
    db_session.add(log)
    db_session.commit()
    return log


def get_logs(
    db_session,
    since: Optional[datetime] = None,
    endpoint: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
) -> tuple[List[RequestLog], int]:
    """
    Fetch request logs with optional filters.
    Returns (logs, total_count).
    """
    query = db_session.query(RequestLog)

    if since:
        query = query.filter(RequestLog.created_at > since)
    if endpoint:
        query = query.filter(RequestLog.endpoint == endpoint)
    if status and status != "all":
        query = query.filter(RequestLog.validation_status == status)

    total = query.count()
    logs = query.order_by(RequestLog.created_at.desc()).limit(limit).all()
    return logs, total


def get_drift_events(db_session, limit: int = 20) -> List[DriftEvent]:
    return (
        db_session.query(DriftEvent)
        .order_by(DriftEvent.created_at.desc())
        .limit(limit)
        .all()
    )


def get_stats(db_session) -> dict:
    """Aggregate stats for the dashboard."""
    from app.models.db_models import AlertRule

    total = db_session.query(RequestLog).count()
    drift_count = db_session.query(RequestLog).filter(
        RequestLog.validation_status == "fail"
    ).count()
    pass_count = db_session.query(RequestLog).filter(
        RequestLog.validation_status == "pass"
    ).count()

    endpoints = (
        db_session.query(RequestLog.endpoint)
        .distinct()
        .count()
    )

    active_rules = db_session.query(AlertRule).filter(AlertRule.state == "active").count()
    triggered_rules = db_session.query(AlertRule).filter(AlertRule.state == "triggered").count()

    pass_rate = round((pass_count / total * 100), 1) if total > 0 else 100.0

    return {
        "total_requests": total,
        "drift_count": drift_count,
        "pass_rate": pass_rate,
        "endpoints_monitored": endpoints,
        "active_alert_rules": active_rules,
        "triggered_alert_rules": triggered_rules,
    }


def count_recent_drifts(db_session, endpoint: str, window_minutes: int) -> int:
    """Count drift events for an endpoint within the last N minutes."""
    cutoff = datetime.utcnow() - timedelta(minutes=window_minutes)
    return (
        db_session.query(DriftEvent)
        .filter(
            DriftEvent.endpoint == endpoint,
            DriftEvent.created_at >= cutoff,
        )
        .count()
    )
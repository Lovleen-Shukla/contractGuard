"""
Alert Rule Service — manages alert rules and their state machine.

State Machine:
    active → triggered → resolved → active

Rules:
- A rule can only move to the NEXT state in the chain
- Skipping states is not allowed
- An "active" rule that reaches its threshold moves to "triggered"
- A "triggered" rule must be manually resolved
- A "resolved" rule automatically becomes "active" again
"""

import logging
from datetime import datetime
from typing import List, Optional
from app.models.db_models import AlertRule, AlertTrigger
from app.models.schemas import AlertRuleCreate, AlertRuleStateTransition

logger = logging.getLogger(__name__)


class InvalidStateTransitionError(Exception):
    """Raised when an invalid state machine transition is attempted."""
    pass


def create_rule(db_session, data: AlertRuleCreate) -> AlertRule:
    """Create a new alert rule. Starts in 'active' state."""
    rule = AlertRule(
        name=data.name,
        endpoint=data.endpoint,
        threshold=data.threshold,
        window_minutes=data.window_minutes,
        state="active",
    )
    db_session.add(rule)
    db_session.commit()
    return rule


def get_all_rules(db_session) -> List[AlertRule]:
    return db_session.query(AlertRule).order_by(AlertRule.created_at.desc()).all()


def get_rule(db_session, rule_id: int) -> Optional[AlertRule]:
    return db_session.query(AlertRule).filter(AlertRule.id == rule_id).first()


def transition_rule(db_session, rule: AlertRule, to_state: str) -> AlertRule:
    """
    Transition a rule to a new state.
    Raises InvalidStateTransitionError if the transition is not valid.
    """
    if not AlertRuleStateTransition.is_valid(rule.state, to_state):
        raise InvalidStateTransitionError(
            f"Cannot transition rule '{rule.name}' from '{rule.state}' to '{to_state}'. "
            f"Valid transitions from '{rule.state}': "
            f"{AlertRuleStateTransition.TRANSITIONS.get(rule.state, [])}"
        )

    rule.state = to_state

    if to_state == "triggered":
        rule.triggered_at = datetime.utcnow()
    elif to_state == "resolved" or to_state == "active":
        rule.triggered_at = None

    db_session.commit()
    return rule


def resolve_rule(db_session, rule_id: int) -> AlertRule:
    """
    Resolve a triggered rule (moves triggered → resolved → active automatically).
    Raises ValueError if rule not found.
    Raises InvalidStateTransitionError if rule is not in 'triggered' state.
    """
    rule = get_rule(db_session, rule_id)
    if not rule:
        raise ValueError(f"Alert rule {rule_id} not found")

    # Move triggered → resolved
    rule = transition_rule(db_session, rule, "resolved")
    # Immediately move resolved → active (resolved is a transient state for logging)
    rule = transition_rule(db_session, rule, "active")
    return rule


def check_and_trigger_rules(db_session, endpoint: str, drift_count: int) -> List[AlertRule]:
    """
    Check all active rules for the given endpoint.
    Triggers any rules where drift_count >= threshold.
    Returns list of newly triggered rules.
    """
    active_rules = (
        db_session.query(AlertRule)
        .filter(AlertRule.endpoint == endpoint, AlertRule.state == "active")
        .all()
    )

    triggered = []
    for rule in active_rules:
        if drift_count >= rule.threshold:
            try:
                rule = transition_rule(db_session, rule, "triggered")
                trigger = AlertTrigger(rule_id=rule.id, drift_count=drift_count)
                db_session.add(trigger)
                db_session.commit()
                triggered.append(rule)
                logger.warning(
                    f"Alert rule '{rule.name}' triggered: {drift_count} drifts "
                    f"on {endpoint} in {rule.window_minutes} min"
                )
            except InvalidStateTransitionError as e:
                logger.error(f"Failed to trigger rule: {e}")

    return triggered

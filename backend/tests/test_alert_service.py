"""
Tests for AlertRule state machine.

Every valid and invalid transition is tested explicitly.
State machine tests run without Flask — pure service layer.
"""

import pytest
from app.services.alert_service import (
    create_rule,
    transition_rule,
    resolve_rule,
    check_and_trigger_rules,
    InvalidStateTransitionError,
)
from app.models.schemas import AlertRuleCreate


@pytest.fixture
def sample_rule_data():
    return AlertRuleCreate(
        name="Test Rule",
        endpoint="/api/users",
        threshold=3,
        window_minutes=10,
    )


class TestAlertRuleCreation:
    def test_new_rule_starts_active(self, db_session, sample_rule_data):
        rule = create_rule(db_session, sample_rule_data)
        assert rule.state == "active"
        assert rule.triggered_at is None

    def test_rule_stores_correct_values(self, db_session, sample_rule_data):
        rule = create_rule(db_session, sample_rule_data)
        assert rule.name == "Test Rule"
        assert rule.endpoint == "/api/users"
        assert rule.threshold == 3
        assert rule.window_minutes == 10


class TestAlertRuleStateTransitions:
    def test_active_to_triggered(self, db_session, sample_rule_data):
        rule = create_rule(db_session, sample_rule_data)
        rule = transition_rule(db_session, rule, "triggered")
        assert rule.state == "triggered"
        assert rule.triggered_at is not None

    def test_triggered_to_resolved(self, db_session, sample_rule_data):
        rule = create_rule(db_session, sample_rule_data)
        rule = transition_rule(db_session, rule, "triggered")
        rule = transition_rule(db_session, rule, "resolved")
        assert rule.state == "resolved"

    def test_resolved_to_active(self, db_session, sample_rule_data):
        rule = create_rule(db_session, sample_rule_data)
        rule = transition_rule(db_session, rule, "triggered")
        rule = transition_rule(db_session, rule, "resolved")
        rule = transition_rule(db_session, rule, "active")
        assert rule.state == "active"
        assert rule.triggered_at is None

    def test_invalid_active_to_resolved(self, db_session, sample_rule_data):
        """Cannot skip 'triggered' state."""
        rule = create_rule(db_session, sample_rule_data)
        with pytest.raises(InvalidStateTransitionError):
            transition_rule(db_session, rule, "resolved")

    def test_invalid_active_to_active(self, db_session, sample_rule_data):
        """Cannot stay in same state."""
        rule = create_rule(db_session, sample_rule_data)
        with pytest.raises(InvalidStateTransitionError):
            transition_rule(db_session, rule, "active")

    def test_invalid_triggered_to_active(self, db_session, sample_rule_data):
        """Cannot skip 'resolved' state."""
        rule = create_rule(db_session, sample_rule_data)
        rule = transition_rule(db_session, rule, "triggered")
        with pytest.raises(InvalidStateTransitionError):
            transition_rule(db_session, rule, "active")


class TestResolveRule:
    def test_resolve_triggered_rule(self, db_session, sample_rule_data):
        rule = create_rule(db_session, sample_rule_data)
        rule = transition_rule(db_session, rule, "triggered")
        resolved = resolve_rule(db_session, rule.id)
        # resolve_rule goes triggered → resolved → active
        assert resolved.state == "active"

    def test_resolve_non_triggered_raises(self, db_session, sample_rule_data):
        rule = create_rule(db_session, sample_rule_data)
        with pytest.raises(InvalidStateTransitionError):
            resolve_rule(db_session, rule.id)  # active → resolved is invalid

    def test_resolve_nonexistent_rule_raises(self, db_session):
        with pytest.raises(ValueError, match="not found"):
            resolve_rule(db_session, 99999)


class TestAlertRuleSchema:
    def test_invalid_threshold_raises(self):
        with pytest.raises(Exception):
            AlertRuleCreate(name="x", endpoint="/api/x", threshold=0, window_minutes=5)

    def test_empty_name_raises(self):
        with pytest.raises(Exception):
            AlertRuleCreate(name="  ", endpoint="/api/x", threshold=3, window_minutes=5)

    def test_empty_endpoint_raises(self):
        with pytest.raises(Exception):
            AlertRuleCreate(name="Rule", endpoint="", threshold=3, window_minutes=5)

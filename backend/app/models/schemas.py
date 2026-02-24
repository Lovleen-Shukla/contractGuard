"""
Pydantic models for internal service layer communication.

These are NOT the DB models — they are typed data containers
passed between services. Provides free validation + IDE support.
"""

from typing import Optional, List, Literal, Dict
from pydantic import BaseModel, field_validator


class DiffItem(BaseModel):
    field: str
    issue: Literal["missing_required", "wrong_type", "extra_field", "wrong_format"]
    expected: str
    received: str


class ValidationResult(BaseModel):
    status: Literal["pass", "fail", "unchecked"]
    diff: List[dict] = []
    error: Optional[str] = None


class AlertRuleCreate(BaseModel):
    name: str
    endpoint: str
    threshold: int
    window_minutes: int

    @field_validator("threshold", "window_minutes")
    @classmethod
    def must_be_positive(cls, v: int) -> int:
        if v < 1:
            raise ValueError("must be >= 1")
        return v

    @field_validator("name", "endpoint")
    @classmethod
    def must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be empty")
        return v.strip()


class AlertRuleStateTransition:
    """
    Valid state transitions for AlertRule state machine.
    Plain class — NOT a Pydantic model.

    State machine: active -> triggered -> resolved -> active
    """
    TRANSITIONS: Dict[str, List[str]] = {
        "active": ["triggered"],
        "triggered": ["resolved"],
        "resolved": ["active"],
    }

    @staticmethod
    def is_valid(from_state: str, to_state: str) -> bool:
        return to_state in AlertRuleStateTransition.TRANSITIONS.get(from_state, [])
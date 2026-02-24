"""
OpenAPI Validation Engine.

Loads the OpenAPI spec once at startup and validates JSON payloads
against the corresponding response schema.

Design decisions:
- Spec loaded once, cached — no file I/O per request
- Returns ValidationResult, never raises
- Validates response body shape only (not headers, auth, query params)
- Treats additionalProperties violations as drift
- Type coercion NOT allowed ("123" != integer)
"""

import json
import yaml
import logging
from typing import Any, Optional
from jsonschema import Draft7Validator, SchemaError, ValidationError
from app.models.schemas import ValidationResult, DiffItem

logger = logging.getLogger(__name__)


class ValidationEngine:
    def __init__(self, spec_path: str):
        self._spec = self._load_spec(spec_path)
        self._validators_cache: dict = {}

    def _load_spec(self, spec_path: str) -> dict:
        try:
            with open(spec_path, "r") as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Failed to load OpenAPI spec: {e}")
            return {}

    def _resolve_ref(self, ref: str) -> dict:
        """Resolve a $ref like '#/components/schemas/User' to its schema dict."""
        parts = ref.lstrip("#/").split("/")
        node = self._spec
        for part in parts:
            if part not in node:
                raise KeyError(f"$ref path not found: {ref}")
            node = node[part]
        return node

    def _inline_refs(self, schema: Any) -> Any:
        """Recursively resolve all $ref in a schema."""
        if isinstance(schema, dict):
            if "$ref" in schema:
                resolved = self._resolve_ref(schema["$ref"])
                return self._inline_refs(resolved)
            return {k: self._inline_refs(v) for k, v in schema.items()}
        if isinstance(schema, list):
            return [self._inline_refs(item) for item in schema]
        return schema

    def _match_path(self, request_path: str) -> Optional[str]:
        """
        Match a concrete request path like /api/users/42 against OpenAPI
        path templates like /api/users/{user_id}.
        Returns the matched template string, or None if no match found.
        """
        import re
        paths = self._spec.get("paths", {})

        # Exact match first
        if request_path in paths:
            return request_path

        # Template matching: convert {param} to regex groups
        for template in paths:
            pattern = re.sub(r"\{[^}]+\}", r"[^/]+", template)
            pattern = f"^{pattern}$"
            if re.match(pattern, request_path):
                return template

        return None

    def _find_response_schema(self, method: str, path: str, status_code: int) -> Optional[dict]:
        """
        Look up the response schema for a given method/path/status_code in the spec.
        Returns None if not found (endpoint is not monitored).
        """
        paths = self._spec.get("paths", {})

        matched_template = self._match_path(path)
        if not matched_template:
            return None

        path_entry = paths.get(matched_template)
        if not path_entry:
            return None

        method_entry = path_entry.get(method.lower())
        if not method_entry:
            return None

        responses = method_entry.get("responses", {})
        response_entry = responses.get(str(status_code))
        if not response_entry:
            return None

        content = response_entry.get("content", {})
        json_content = content.get("application/json", {})
        schema = json_content.get("schema")
        if not schema:
            return None

        return self._inline_refs(schema)

    def validate(self, method: str, path: str, status_code: int, body: Any) -> ValidationResult:
        """
        Validate a response body against the spec.
        
        Returns:
            ValidationResult with status="pass", "fail", or "unchecked"
            Never raises — all errors are caught and logged.
        """
        try:
            schema = self._find_response_schema(method, path, status_code)
            if schema is None:
                return ValidationResult(status="unchecked")

            validator = Draft7Validator(schema)
            errors = list(validator.iter_errors(body))

            if not errors:
                return ValidationResult(status="pass")

            diff = self._build_diff(errors, body, schema)
            return ValidationResult(status="fail", diff=diff)

        except SchemaError as e:
            logger.error(f"Schema error in spec for {method} {path}: {e}")
            return ValidationResult(status="unchecked", error=str(e))
        except Exception as e:
            logger.error(f"Unexpected validation error for {method} {path}: {e}")
            return ValidationResult(status="unchecked", error=str(e))

    def _build_diff(self, errors: list, body: Any, schema: dict) -> list:
        """Convert jsonschema errors into our DiffItem format."""
        diff = []
        seen_fields = set()

        for error in errors:
            field = ".".join(str(p) for p in error.absolute_path) or "root"

            if field in seen_fields:
                continue
            seen_fields.add(field)

            issue, expected, received = self._classify_error(error, body)
            diff.append(DiffItem(
                field=field,
                issue=issue,
                expected=expected,
                received=received,
            ).model_dump())

        return diff

    def _classify_error(self, error: ValidationError, body: Any):
        """Map a jsonschema ValidationError to our issue types."""
        validator_name = error.validator

        if validator_name == "required":
            missing = error.validator_value
            # Find which specific field is missing
            for field in missing:
                if isinstance(body, dict) and field not in body:
                    return "missing_required", f"{field}: required field", "field absent"
            return "missing_required", str(missing), "field absent"

        elif validator_name == "type":
            expected_type = error.validator_value
            received_value = error.instance
            return (
                "wrong_type",
                f"type: {expected_type}",
                f"type: {type(received_value).__name__}",
            )

        elif validator_name == "additionalProperties":
            return (
                "extra_field",
                "no additional properties",
                f"unexpected field present",
            )

        elif validator_name == "format":
            return (
                "wrong_format",
                f"format: {error.validator_value}",
                f"invalid format",
            )

        elif validator_name == "enum":
            return (
                "wrong_type",
                f"one of {error.validator_value}",
                f"received: {error.instance!r}",
            )

        else:
            return (
                "wrong_type",
                str(error.schema.get("description", error.validator_value)),
                str(error.instance)[:100],
            )
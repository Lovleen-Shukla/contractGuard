"""
Response Validator Middleware — the core interceptor.

CRITICAL DESIGN RULE: This middleware is ALWAYS fail-open.
If anything inside this middleware crashes, the real API response
STILL goes through to the client. Observability must not cause outages.

How it works:
1. Intercepts every outgoing Flask response
2. Parses the JSON body
3. Looks up the response schema in openapi.yaml
4. Validates the body against the schema
5. Records the result to SQLite asynchronously (best-effort)
6. Always returns the original, unmodified response
"""

import json
import time
import logging
from io import BytesIO
from flask import Flask, Request
from werkzeug.wrappers import Response

logger = logging.getLogger(__name__)

# Routes that should never be validated (ContractGuard internals)
_DEFAULT_SKIP_PREFIXES = ["/api/cg/"]


class ResponseValidatorMiddleware:
    def __init__(self, wsgi_app, flask_app: Flask):
        self.wsgi_app = wsgi_app
        self.flask_app = flask_app
        self._engine = None  # Lazy-loaded

    def _get_engine(self):
        """Lazy-load the validation engine (spec file read once)."""
        if self._engine is None:
            from app.services.validation_engine import ValidationEngine
            spec_path = self.flask_app.config.get("OPENAPI_SPEC_PATH", "openapi.yaml")
            self._engine = ValidationEngine(spec_path)
        return self._engine

    def _should_skip(self, path: str) -> bool:
        skip_prefixes = self.flask_app.config.get("CG_SKIP_PREFIXES", _DEFAULT_SKIP_PREFIXES)
        return any(path.startswith(prefix) for prefix in skip_prefixes)

    def __call__(self, environ, start_response):
        """WSGI entry point. Wraps the real app."""
        path = environ.get("PATH_INFO", "")
        method = environ.get("REQUEST_METHOD", "GET")

        if self._should_skip(path):
            return self.wsgi_app(environ, start_response)

        # Capture response via a buffer
        start_time = time.time()
        captured = {"status": None, "headers": None, "body": b""}

        def capturing_start_response(status, headers, exc_info=None):
            captured["status"] = status
            captured["headers"] = headers
            return start_response(status, headers, exc_info)

        # Run the real app
        app_iter = self.wsgi_app(environ, capturing_start_response)

        try:
            # Collect the response body
            body_chunks = list(app_iter)
            body = b"".join(body_chunks)
            captured["body"] = body

            response_time_ms = int((time.time() - start_time) * 1000)
            status_code = int(captured["status"].split(" ")[0]) if captured["status"] else 0

            # Best-effort validation — never block the response
            self._validate_and_record(
                path=path,
                method=method,
                status_code=status_code,
                body=body,
                response_time_ms=response_time_ms,
            )

            return [body]

        except Exception as e:
            logger.error(f"Middleware capture error: {e}")
            # Fall through to original iterator if capture failed
            return app_iter
        finally:
            if hasattr(app_iter, "close"):
                app_iter.close()

    def _validate_and_record(
        self,
        path: str,
        method: str,
        status_code: int,
        body: bytes,
        response_time_ms: int,
    ) -> None:
        """
        Validate the response and record the result.
        This function MUST NOT raise — all exceptions are caught and logged.
        """
        try:
            # Only validate JSON responses
            content_type_ok = True  # We check by trying to parse
            try:
                parsed_body = json.loads(body)
            except (json.JSONDecodeError, UnicodeDecodeError):
                return  # Not JSON, skip validation

            engine = self._get_engine()
            result = engine.validate(method, path, status_code, parsed_body)

            with self.flask_app.app_context():
                from app import db
                from app.services.log_service import record_request, count_recent_drifts
                from app.services.alert_service import check_and_trigger_rules

                log = record_request(
                    db_session=db.session,
                    endpoint=path,
                    method=method,
                    status_code=status_code,
                    response_time_ms=response_time_ms,
                    validation_result=result,
                )

                # Check alert rules if drift was detected
                if result.status == "fail":
                    drift_count = count_recent_drifts(db.session, path, window_minutes=60)
                    check_and_trigger_rules(db.session, path, drift_count)

        except Exception as e:
            # FAIL-OPEN: log the error, never raise
            logger.error(f"Validation/recording failed for {method} {path}: {e}")

# CLAUDE.md — AI Agent Constraints for ContractGuard

This file defines the rules and constraints all AI agents (Claude, Copilot, Cursor, etc.)
must follow when working on this codebase. These rules exist to protect system integrity.

---

## ABSOLUTE RULES (Never Violate)

### 1. Every Flask Route MUST have an OpenAPI entry
If you add, rename, or remove a Flask route in `backend/app/routes/`, you MUST
update `backend/openapi.yaml` in the same change. A route without a spec entry
means the interceptor cannot validate it — this defeats the entire purpose of ContractGuard.

**Correct:**
```python
# Added to routes/users.py
@users_bp.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    ...
```
```yaml
# MUST also be added to openapi.yaml
/users/{user_id}:
  get:
    responses:
      '200':
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/User'
```

**Wrong:** Adding a route with no corresponding openapi.yaml entry.

---

### 2. The Middleware Must Always Be Fail-Open
The `ResponseValidatorMiddleware` in `backend/app/middleware/validator.py` must NEVER
raise an unhandled exception that blocks a real API response. All validation logic
must be wrapped in try/except. The real response ALWAYS goes through.

**Wrong:**
```python
def validate(self, response):
    result = schema.validate(data)  # If this throws, response is blocked
    return response
```

**Correct:**
```python
def validate(self, response):
    try:
        result = schema.validate(data)
    except Exception as e:
        log_validation_error(e)  # Log it, never raise it
    return response  # Always return the real response
```

---

### 3. Never Store Raw Request Bodies
ContractGuard logs endpoint paths, methods, status codes, and validation results.
It must NEVER log full request bodies — these may contain PII, passwords, or tokens.
Response bodies are stored only when a drift is detected (for diff display), never wholesale.

---

### 4. Alert Rule State Transitions Are Strict
Alert rules follow this state machine ONLY:
```
active → triggered → resolved → active
```
Do not add transitions that skip states (e.g., active → resolved directly without triggering).
The state machine is in `backend/app/services/alert_service.py` — do not duplicate this logic elsewhere.

---

### 5. Pydantic Models Are the Source of Internal Truth
All data passed between service layers must use Pydantic models defined in
`backend/app/models/`. Do NOT use raw dicts between services. Raw dicts are
only acceptable at the boundary (Flask request/response JSON parsing).

---

## Code Style Rules

- **Simplicity over cleverness**: If you're writing something clever, rewrite it simply.
- **Explicit over implicit**: No magic. No metaprogramming unless absolutely necessary.
- **One responsibility per function**: Functions that do two things should be two functions.
- **All service functions must be unit-testable without Flask**: No `current_app` or `g` inside services.
- **No circular imports**: `routes → services → models`. Never reverse this.

---

## What You Are Allowed to Generate

- New Flask routes (with corresponding openapi.yaml update)
- New Pydantic models in `backend/app/models/`
- New service functions in `backend/app/services/`
- New React components in `frontend/src/components/`
- New test cases in `backend/tests/`

## What You Must NOT Generate Without Human Review

- Changes to `ResponseValidatorMiddleware` (core system integrity)
- Changes to alert rule state transitions
- Any code that stores or logs request/response bodies wholesale
- Database schema migrations
- Changes to `openapi.yaml` schema `$ref` definitions (breaking change risk)

---

## Testing Requirements

Every service function you write must have a corresponding test in `backend/tests/`.
Tests must NOT require a running Flask app — use the service layer directly.
Validation logic tests must cover: valid payload, missing required field, wrong type, extra unexpected field.

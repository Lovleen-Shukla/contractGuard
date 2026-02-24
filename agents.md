# agents.md — AI Agent Workflow Guide

This file defines HOW AI agents should approach tasks in this codebase,
complementing the hard constraints in CLAUDE.md.

---

## Agent Mental Model

When working on ContractGuard, think of the system as three distinct layers:

```
Layer 1: CONTRACT    — openapi.yaml (never auto-generate, always human-reviewed)
Layer 2: ENFORCEMENT — middleware/validator.py (modify with extreme caution)
Layer 3: REPORTING   — routes, services, React UI (safe to iterate on)
```

Your work is almost always in Layer 3. Only touch Layer 2 if explicitly instructed.
Never auto-modify Layer 1 without generating a diff for human review first.

---

## Workflow for Adding a New Feature

1. **Identify the data shape first.** What does the DB store? Define the SQLAlchemy model.
2. **Define the Pydantic model.** What does the service layer accept/return?
3. **Write the service function.** Pure logic, no Flask dependencies.
4. **Write the test first.** At minimum: happy path + one invalid input case.
5. **Add the Flask route.** Thin wrapper: parse input → call service → return JSON.
6. **Update openapi.yaml.** Document the new endpoint's response schema.
7. **Add the React component.** Fetch from the new endpoint, display data.

Do NOT skip steps. Do NOT write the route before the service. Do NOT write the service before the test.

---

## Validation Engine Rules

The validation engine uses `openapi-spec-validator` + `jsonschema`. When writing
validation logic:

- Always resolve `$ref` references before validating
- Treat `additionalProperties: false` strictly — extra fields ARE drift
- Type coercion is NOT allowed — `"123"` is not valid for `type: integer`
- Nullable fields (`nullable: true`) must be handled explicitly
- Missing optional fields are NOT drift — only missing required fields are

---

## Diff Generation Rules

When generating the "Expected vs Received" diff for a drift event:

- Show only the DIVERGENT fields, not the entire schema
- Format: `{ field, expected_type, received_type, issue }` where issue is one of:
  `missing_required | wrong_type | extra_field | wrong_format`
- Never show sensitive field VALUES in the diff — show types and keys only

---

## React Component Rules

- Every component that fetches data must handle three states: loading, error, empty
- Use the custom `usePoll` hook for polling endpoints — never write raw setInterval
- Drift events must be visually distinct (red) from passing calls (green) — never use color alone (add icons for accessibility)
- The diff viewer must be readable without color (use symbols: ✓ ✗ ?)

---

## Prohibited Patterns

```python
# PROHIBITED: Raw dict between services
def get_logs():
    return {"logs": [...]}  # Use LogResponse Pydantic model instead

# PROHIBITED: Validation that can throw
def validate_response(data, schema):
    return schema.validate(data)  # Wrap in try/except

# PROHIBITED: current_app in service layer
from flask import current_app
def my_service():
    db = current_app.extensions['db']  # Pass db as parameter instead
```

```javascript
// PROHIBITED: Polling without the usePoll hook
useEffect(() => {
  setInterval(() => fetch('/api/cg/logs'), 2000)  // Memory leak risk
}, [])

// CORRECT:
const { data } = usePoll('/api/cg/logs', 2000)
```

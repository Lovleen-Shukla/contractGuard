# ContractGuard 🛡️

**The Real-Time API Drift Sentinel**

> *A backend dev renames `username` to `user_handle`. The frontend silently crashes. No error is thrown. No test catches it. The bug ships to production.*
>
> ContractGuard catches this automatically — in real time — before it ever reaches a user.

---

## What It Does

ContractGuard is an automated watchdog that sits between your Flask API and React frontend. It intercepts every outgoing API response, validates it against a defined OpenAPI specification, and surfaces any "contract drift" — field renames, type changes, missing required fields, extra unexpected fields — on a live dashboard with exact diffs.

**The problem is real.** In every fast-moving engineering team, the API contract (the silent agreement between backend and frontend about what data looks like) is broken constantly. It lives in people's heads, Slack threads, and outdated Notion docs. ContractGuard makes it a living, enforced artifact.

---

## Live Demo

```
Backend:   http://localhost:5000
Dashboard: http://localhost:5173
```

Click **Demo Launcher** buttons on the dashboard to fire real API calls and watch ContractGuard react instantly — green for passing, red for drift, with exact field-level diffs.

---

## Setup

### Prerequisites
- Python 3.10+
- Node.js 18+

### Backend
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
python run.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Run Tests
```bash
cd backend
pytest tests/ -v
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      openapi.yaml                            │
│                  (The Source of Truth)                       │
│   Defines every endpoint's required response shape.         │
│   Maintained by humans. Enforced by the system.             │
└──────────────────────────┬──────────────────────────────────┘
                           │ loaded once at startup
┌──────────────────────────▼──────────────────────────────────┐
│                  Flask Backend (Python)                      │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         ResponseValidatorMiddleware (WSGI)            │   │
│  │                                                      │   │
│  │  Every response → capture body                       │   │
│  │                 → validate against spec              │   │
│  │                 → record result to DB                │   │
│  │                 → ALWAYS return original response    │   │
│  │                   (fail-open, never blocks)          │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌────────────────────┐   ┌─────────────────────────────┐   │
│  │   Sample API       │   │   ContractGuard API          │   │
│  │   (monitored)      │   │   /api/cg/logs               │   │
│  │   /api/users       │   │   /api/cg/stats              │   │
│  │   /api/products    │   │   /api/cg/drift-events       │   │
│  │   /api/orders      │   │   /api/cg/alert-rules        │   │
│  └────────────────────┘   └─────────────────────────────┘   │
└──────────────────────────┬──────────────────────────────────┘
                           │ SQLite
┌──────────────────────────▼──────────────────────────────────┐
│                     Database Layer                           │
│  request_logs    — every API call + validation status       │
│  drift_events    — schema violations with field-level diffs │
│  alert_rules     — user-defined drift thresholds            │
│  alert_triggers  — fired rule history                       │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST polling every 2s
┌──────────────────────────▼──────────────────────────────────┐
│                React Dashboard (Frontend)                    │
│  Live Traffic Feed     — green/red per request, real-time   │
│  Drift Events Panel    — expandable field-level diffs       │
│  Alert Rules Manager   — create rules, resolve alerts       │
│  Stats Overview        — pass rate, drift count, endpoints  │
│  Demo Launcher         — fire API calls to trigger drift    │
└─────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
contractguard/
├── CLAUDE.md                        # AI agent hard constraints
├── agents.md                        # AI agent workflow guide
├── README.md
│
├── backend/
│   ├── openapi.yaml                 # Source of truth — all response schemas
│   ├── requirements.txt
│   ├── run.py                       # Entry point
│   ├── pytest.ini
│   │
│   ├── app/
│   │   ├── __init__.py              # App factory (create_app)
│   │   ├── middleware/
│   │   │   └── validator.py         # WSGI response interceptor (fail-open)
│   │   ├── models/
│   │   │   ├── db_models.py         # SQLAlchemy tables (no business logic)
│   │   │   └── schemas.py           # Pydantic models for service layer
│   │   ├── routes/
│   │   │   ├── sample_api.py        # Demo API routes (monitored)
│   │   │   └── contractguard_api.py # Dashboard API (not monitored)
│   │   └── services/
│   │       ├── validation_engine.py # OpenAPI schema validation
│   │       ├── alert_service.py     # Alert rule state machine
│   │       └── log_service.py       # DB read/write operations
│   │
│   └── tests/
│       ├── conftest.py              # Fixtures: app, client, db_session
│       ├── test_validation_engine.py
│       ├── test_alert_service.py
│       └── test_routes.py
│
└── frontend/
    └── src/
        ├── App.jsx
        ├── components/
        │   ├── StatsOverview.jsx
        │   ├── TrafficFeed.jsx
        │   ├── DriftEventsPanel.jsx
        │   ├── DriftDiffModal.jsx
        │   ├── AlertRulesPanel.jsx
        │   └── DemoLauncher.jsx
        ├── hooks/
        │   └── usePoll.js           # Safe polling hook (no memory leaks)
        └── utils/
            └── api.js               # All fetch calls centralised
```

---

## Key Technical Decisions

### 1. Fail-Open Middleware
The interceptor **never** blocks or modifies the real API response. Every line of validation logic is wrapped in `try/except`. If the validation engine crashes, if the spec file is malformed, if the database is locked — the original response still reaches the client.

```python
# This line always executes, no matter what
return [body]
```

**Why:** An observability tool that causes outages is worse than no observability tool at all. Reliability of the monitored system takes absolute priority.

### 2. Service Layer Has Zero Flask Dependencies
Every service function accepts `db_session` as a parameter. None of them import `current_app`, `g`, or anything Flask-specific.

```python
# Correct — testable without Flask
def create_rule(db_session, data: AlertRuleCreate) -> AlertRule: ...

# Wrong — requires Flask app context, untestable in isolation
def create_rule():
    db = current_app.extensions['db']  
```

**Why:** Services that depend on Flask context can only be tested through HTTP. Services that accept dependencies as parameters can be tested directly in milliseconds with no server.

### 3. Alert Rule State Machine
Rules follow a strict, unidirectional state machine:

```
active → triggered → resolved → active
```

All transitions go through a single `transition_rule()` function. Invalid transitions raise `InvalidStateTransitionError`. It is structurally impossible to skip states or go backwards.

**Why:** State bugs — a triggered rule that can't be resolved, a rule that fires twice — are among the hardest to diagnose in production. Making invalid states unreachable eliminates the entire category.

### 4. Pydantic Guards Every External Input
Every piece of data entering the system from outside goes through a Pydantic model before touching the database.

```python
class AlertRuleCreate(BaseModel):
    threshold: int

    @field_validator("threshold")
    def must_be_positive(cls, v):
        if v < 1:
            raise ValueError("must be >= 1")
        return v
```

**Why:** Scattered validation in route handlers is inconsistent and easy to forget. Centralising it in models means the check runs everywhere the model is used, automatically, with clear error messages.

### 5. Response Body Validation Only
ContractGuard validates response body shape — not headers, auth, or query parameters.

**Why:** Tight scope prevents false positives. A tool that flags too many things gets ignored and disabled. Validating the response body catches the most common and impactful contract violations: field changes and type mismatches.

### 6. SQLite With a Clear Upgrade Path
SQLite was chosen deliberately — zero dependencies, instant setup, no running process required.

To upgrade to PostgreSQL, change one environment variable:
```bash
DATABASE_URL=postgresql://user:pass@localhost/contractguard python run.py
```

SQLAlchemy abstracts the database entirely. No schema, query, or service code changes.

**Why:** Premature infrastructure complexity is a maintenance burden. The correct database for a dev tool in its first iteration is the simplest one that works.

### 7. Polling Over WebSockets
The dashboard polls every 2 seconds rather than maintaining a WebSocket connection.

**Why:** Polling is simpler to implement, debug, and reason about. For a developer tool used by small teams, 2-second latency is imperceptible. The `usePoll` hook centralises all polling logic — upgrading to SSE or WebSockets means changing one file, not six components.

### 8. App Factory Pattern
The Flask app is created via `create_app()`, not as a module-level global.

**Why:** Module-level app instances are created once with production config and can't be reconfigured for tests. The factory lets each test create a fresh app with its own in-memory database, ensuring full test isolation.

---

## How Drift Detection Works

For every non-ContractGuard response:

1. Middleware captures the JSON body
2. Engine matches the request path to an OpenAPI path template (exact match first, then `{param}` pattern matching)
3. Resolves all `$ref` schemas inline
4. Runs `jsonschema.Draft7Validator` against the response body
5. Classifies each violation as `missing_required`, `wrong_type`, `extra_field`, or `wrong_format`
6. Records the result and diff to SQLite

**Drift is detected for:**

| Violation | Example |
|---|---|
| Renamed field | `user_name` sent instead of `username` |
| Missing required field | Response omits `role` |
| Wrong type | `price_cents: "999"` (string) instead of `999` (integer) |
| Extra field | Response includes `password_hash` not in spec |
| Wrong format | `email` field fails format validation |

---

## Alert Rules

Alert rules let you define thresholds per endpoint:

> *"If `/api/users` drifts more than 3 times in 10 minutes — trigger an alert."*

### State Machine

```
┌──────────┐   threshold    ┌───────────┐   manual      ┌──────────┐
│  ACTIVE  │ ─────────────▶ │ TRIGGERED │ ────────────▶ │ RESOLVED │
└──────────┘   exceeded     └───────────┘   resolve      └──────────┘
     ▲                                                         │
     └─────────────────────────────────────────────────────────┘
                          auto-reactivates
```

A triggered rule stays triggered until manually resolved — preventing alert storms. Invalid transitions (resolving an active rule) return HTTP 409 Conflict.

---

## Tests

```bash
cd backend
pytest tests/ -v
```

| File | Coverage |
|---|---|
| `test_validation_engine.py` | Valid payload, missing field, wrong type, extra field, unknown endpoint, corrupted spec path |
| `test_alert_service.py` | Every valid transition, every invalid transition (raises correctly), rule creation, Pydantic validation |
| `test_routes.py` | All HTTP endpoints, 400/404/409 error cases, drift detection end-to-end |

All service tests run without a Flask server using an in-memory SQLite database. Full suite completes in under 3 seconds.

---

## AI Usage

This project was built with AI assistance. Here is exactly how it was used and controlled.

### What AI Generated
- Flask app factory and route scaffolding
- Pydantic model definitions from described requirements
- React component structure
- First draft of the OpenAPI spec from route descriptions
- Test case scaffolding

### How AI Was Controlled

**`CLAUDE.md`** defines non-negotiable hard rules:
- Never add a Flask route without a corresponding `openapi.yaml` entry
- The middleware must always be fail-open
- Never store raw request/response bodies (PII risk)
- State transitions must go through `transition_rule()` only
- Service functions must be testable without Flask

**`agents.md`** defines workflow constraints:
- Data model before services, services before routes, tests before done
- Never use raw dicts between service layers

### What Was Manually Reviewed
All middleware logic, state machine transitions, Pydantic validators, and every test assertion were hand-verified against actual behavior — not assumed correct because the AI wrote them.

### AI Mistakes Caught
AI generated `AlertRuleStateTransition` as a Pydantic `BaseModel` with an unannotated class variable, which caused a startup crash. The fix was identified by reading and understanding the error, not by re-prompting blindly. This is the expected outcome of treating AI output as a first draft, not a final answer.

---

## Tradeoffs and Weaknesses

| Weakness | Impact | Upgrade Path |
|---|---|---|
| SQLite under high traffic | Write contention at scale | `DATABASE_URL=postgres://...` — no other changes |
| 2s polling latency | Slightly delayed dashboard | Replace `usePoll` with SSE — one hook change |
| Response body only | Headers/auth not validated | Documented scope decision |
| No auth on `/api/cg/` | Internal endpoints exposed | Add API key middleware in `create_app()` |
| Spec requires server restart | Changes not live-reloaded | Add file watcher — one service change |

---

## Extending ContractGuard

The architecture is designed so new features touch one layer only.

**Add webhook alerts:** Add `webhook_url` to `AlertRule` model + one `requests.post()` in `alert_service.py`. Nothing else changes.

**CI integration:** `GET /api/cg/stats` already returns `drift_count`. Fail the build if it's greater than zero. Zero new code.

**Multi-service support:** Add `service` column to logs, namespace specs by service, read `X-Service-Name` header in middleware. Core validation unchanged.

**Drift history charts:** Add a `GET /api/cg/stats/history` endpoint querying logs by hour. Add a `recharts` component. No architecture changes.

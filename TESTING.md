# BriefReady Testing & Quality Assurance Guide

## 1. Backend Testing (Pytest + FastAPI TestClient)

All backend tests run against an isolated in-memory SQLite database configured in `backend/tests/conftest.py` with foreign-key enforcement enabled.

```bash
cd backend
# Activate virtual environment
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pytest -v
```

### Backend Test Modules (`backend/tests/`)
- `test_auth.py` — Registration, login, duplicate email rejection, JWT protection
- `test_projects.py` — Project CRUD and request attachment
- `test_requests.py` — Project request validation and deletion
- `test_requirements.py` — Requirement CRUD and `confirmed`/`unclear`/`missing` constraints
- `test_evidence.py` — Evidence quotation validation and vague-term detection
- `test_questions.py` — Clarification question ranking and client answer updates
- `test_scenarios.py` — ScenarioStress creation and client decision updates
- `test_feasibility.py` — RealityCheck feasibility records
- `test_scope.py` — ScopeGuard baseline and scope change tracking
- `test_briefs.py` — Brief version auto-incrementing
- `test_approvals.py` — Approval decisions updating brief and project status
- `test_database.py` — All 13 SQLAlchemy tables, seed data, and `/api/*` route registration
- `test_agents_skeleton.py` — Seven-agent imports, initialization, and placeholder interfaces
- `test_workflow_integration.py` — Orchestrator placeholder pipeline & cross-user isolation

> Note: Agent tests validate skeleton interfaces and explicit `"placeholder"` status only; AI reasoning is not yet implemented.

---

## 2. Frontend Testing (Vitest + React Testing Library)

```bash
cd frontend
npm test
npm run build
```

### Frontend Test Modules (`frontend/src/tests/`)
- `LandingPage.test.jsx` — Brand, core principle, and CTA rendering
- `AuthPages.test.jsx` — Login and Registration form rendering
- `DashboardAndStates.test.jsx` — Reusable Card, Button, Modal, StatusBadge, Gauge, Loading/Error/Empty states
- `PagesAndNavigation.test.jsx` — Dashboard, API error state, NewProject, Requirement sections, Questions, Brief editor, and AppLayout navigation

---

## 3. Quality Assurance Checklist

- Backend imports, 13 ORM models, and `/api/*` + `/api/v1/*` route registration verified via `test_database.py`.
- Environment template verified in `.env.example` (no real API keys or secrets committed).
- Docker & Compose configuration verified in `docker-compose.yml`, `backend/Dockerfile`, and `frontend/Dockerfile`.

# BriefReady Testing & Quality Assurance Guide

## 1. Backend Testing (Pytest + FastAPI TestClient)

All backend tests run against an isolated in-memory SQLite database configured in `backend/tests/conftest.py` with foreign-key enforcement enabled.

```bash
cd backend
# Activate virtual environment
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pytest -v            # or, faster: pip install pytest-xdist && pytest -n 4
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
- `test_database.py` — Seed data across the core tables, and `/api/*` route registration
- `test_agents.py` — Each agent's rules: quote matching, ranking, estimates, scope checks
- `test_discovery_engine.py` — Branch conditions, narrowing, stale answers, 150 random walks through the bank
- `test_discovery_flow.py` — Questionnaire to approved brief, invented AI quotes, Gemini failure, client link, access control
- `test_workflow_integration.py` — Orchestrator pipeline & cross-user isolation

> Tests never call the real Gemini API. `conftest.py` clears the key, and AI answers are faked.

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
- `Discovery.test.jsx` — Question card, narrowing questionnaire, client link, analysis hand-off
- `PagesAndNavigation.test.jsx` — Dashboard, API error state, NewProject, Requirement sections, Questions, Brief editor, and AppLayout navigation

---

## 3. Quality Assurance Checklist

- Backend imports, 15 ORM models, and `/api/*` + `/api/v1/*` route registration verified via `test_database.py`.
- Environment template verified in `.env.example` (no real API keys or secrets committed).
- Docker & Compose configuration verified in `docker-compose.yml`, `backend/Dockerfile`, and `frontend/Dockerfile`.

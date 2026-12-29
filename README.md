# BriefReady — AI-Powered Project Requirement Intelligence

Developed by **Team Commit2.0**.

> **Core Principle:** AI suggests. Code checks. People decide.

---

## 1. Project Introduction

**BriefReady** is an AI-powered project requirement intelligence and brief-generation platform that transforms vague client messages, emails, and project requests into structured, evidence-backed, and client-approved project briefs.

## 2. Problem Statement

Freelancers, independent developers, and software agencies routinely lose time and margin to ambiguous client requests, unstated edge cases, mismatched timeline/budget expectations, and unrecorded scope creep. BriefReady introduces a structured, evidence-first workflow so both parties align before implementation begins.

## 3. Key Features

- **Requirement Classification:** Organizes requirements into **Confirmed**, **Unclear**, and **Missing**.
- **Evidence & Quotation Traceability:** Links requirements to exact client quotes, flags vague terms, and visualizes traceability with **React Flow**.
- **Smart Question Manager & ScenarioStress:** Tracks ranked clarification questions and client-friendly multiple-choice edge-case scenarios.
- **RealityCheck & ScopeGuard:** Evaluates budget/timeline/feature feasibility on an advisory basis and tracks approved scope baselines and change-request impacts.
- **Mutual Understanding & Versioned Briefs:** Measures alignment score, versions markdown briefs, and records immutable client approval decisions.

## 4. Technology Stack

- **Frontend:** React.js, Vite, JavaScript, Tailwind CSS, React Router, Axios, React Flow, Lucide Icons
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, PyJWT, bcrypt
- **Database:** PostgreSQL
- **AI Layer:** Google Gemini API (backend-only configuration) + Seven-Agent Skeleton Architecture
- **Testing:** Pytest + FastAPI `TestClient`, Vitest + React Testing Library
- **Deployment & CI/CD:** Docker, Docker Compose, Render (`render.yaml`), Vercel (`frontend/vercel.json`), GitHub Actions (`.github/workflows/ci.yml`)

## 5. Architecture & Seven-Agent Responsibilities

Logical responsibilities inside `backend/agents/` (currently structured skeleton modules):

1. `orchestrator.py` (`OrchestratorAgent`) — Coordinates all seven agents, manages execution order, and assembles brief artifacts.
2. `requirement.py` (`RequirementAgent`) — Extracts requirements and classifies them into Confirmed, Unclear, or Missing.
3. `validation.py` (`ValidationAgent`) — Verifies exact client quotations, detects vague words/contradictions, and scores completeness (enforcing: no Confirmed requirement without a matching quote).
4. `questions.py` (`QuestionsAgent`) — Generates and ranks clarification questions and processes client answers.
5. `scenarios.py` (`ScenariosAgent`) — Identifies edge cases, generates client-friendly MCQs, and converts answers into requirements.
6. `reality_check.py` (`RealityCheckAgent`) — Provides advisory budget, timeline, and feature feasibility assessments and trade-offs.
7. `scope_guard.py` (`ScopeGuardAgent`) — Tracks approved scope baselines, detects scope changes, and calculates effort/cost/timeline impact.

## 6. Overall Workflow

`Client Input` → `Orchestrator` → `Requirement Intelligence` → `Evidence & Validation` → `Smart Questions` → `ScenarioStress` → `RealityCheck` → `ScopeGuard` → `Client Review` → `Mutual Understanding` → `Structured Brief` → `Client Approval` → `PostgreSQL Storage`

## 7. Folder Structure

```text
BRIEFREADY/
├── .github/workflows/ci.yml
├── .env.example
├── docker-compose.yml
├── render.yaml
├── TESTING.md
├── backend/
│   ├── main.py / config.py
│   ├── agents/          # 7 agent skeleton modules
│   ├── alembic/         # PostgreSQL migrations (0001, 0002)
│   ├── app/             # Core config, security, exceptions, models, schemas, routers
│   ├── database/        # Session, init_db.py, seed.py
│   ├── middleware/      # RequestContextMiddleware
│   ├── routes/          # 13 modular /api/* FastAPI routers
│   ├── services/        # Backend-only GeminiService interface
│   ├── tests/           # Pytest suite
│   ├── utils/
│   └── validators/
└── frontend/
    ├── vercel.json
    ├── Dockerfile
    └── src/
        ├── assets/
        ├── components/ui/
        ├── context/
        ├── flow/        # React Flow TraceabilityGraph
        ├── hooks/
        ├── layouts/     # Responsive AppLayout
        ├── pages/       # 16 application pages
        ├── routes/
        ├── services/    # Axios API clients
        ├── tests/       # Vitest + RTL suite
        └── utils/
```

## 8. API Endpoint Overview

Swagger UI is available at `/docs` and ReDoc at `/redoc`.

- `/api/auth` & `/api/v1/auth` — Registration & JWT login
- `/api/users` — Profile read/update & active user listing
- `/api/projects` & `/api/v1/projects` — Project CRUD
- `/api/requests` — Client request submission & listing
- `/api/requirements` — Requirement CRUD & category filtering
- `/api/evidence` — Evidence quotes & vague-term detection
- `/api/questions` — Ranked clarification questions & answers
- `/api/scenarios` — Edge-case MCQs & client decisions
- `/api/feasibility` — Advisory RealityCheck assessments
- `/api/scope` — Approved scope baselines & scope change tracking
- `/api/briefs` — Versioned markdown briefs
- `/api/approvals` — Client responses & brief approval records
- `/api/workflow/run` — Seven-agent placeholder pipeline trigger

## 9. Database Structure

13 PostgreSQL tables managed via SQLAlchemy ORM and Alembic:
`users`, `projects`, `project_requests`, `requirements`, `evidence`, `questions`, `scenarios`, `feasibility_assessments`, `approved_scopes`, `scope_changes`, `brief_versions`, `client_responses`, `approval_records`.

## 10. Environment & Local Setup

```bash
cp .env.example .env
# Set SECRET_KEY, DATABASE_URL, POSTGRES_PASSWORD, and GEMINI_API_KEY
```

### Backend Execution
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python database/seed.py   # Optional synthetic dev seed data
uvicorn main:app --reload --port 8000
```

### Frontend Execution
```bash
cd frontend
npm install
npm run dev
```

## 11. Database Migration Commands

```bash
cd backend
alembic upgrade head
alembic revision --autogenerate -m "describe_change"
```

## 12. Testing Commands

See [TESTING.md](TESTING.md) for full details.
```bash
# Backend (Pytest)
cd backend && pytest -v

# Frontend (Vitest + production build)
cd frontend && npm test && npm run build
```

## 13. Docker & Deployment Overview

```bash
docker compose up --build
```
- **Backend:** Render Blueprint configured in `render.yaml` (`alembic upgrade head && uvicorn app.main:app`).
- **Frontend:** Vercel SPA rewrite configured in `frontend/vercel.json`.
- **CI/CD:** GitHub Actions workflow in `.github/workflows/ci.yml` runs backend Pytest, frontend Vitest, and Vite production build.

## 14. Current Implementation Status & Roadmap

- **Implemented:** Complete 16-page React frontend, modular FastAPI backend (`/api/*` & `/api/v1/*`), 13-table PostgreSQL schema + Alembic migrations + seed script, JWT auth, seven-agent skeleton interfaces, Docker, CI/CD, and automated test suites.
- **Pending Future Work:** Implementing live Google Gemini LLM prompts and deterministic validation pipelines inside the seven `backend/agents/` modules, plus email/OAuth integrations (`RESEND_API_KEY`, `GOOGLE_CLIENT_ID`).

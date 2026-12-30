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
- **AI Layer:** Google Gemini API (backend-only configuration) + eight agents with rule-based fallback
- **Testing:** Pytest + FastAPI `TestClient`, Vitest + React Testing Library
- **Deployment & CI/CD:** Docker, Docker Compose, Render (`render.yaml`), Vercel (`frontend/vercel.json`), GitHub Actions (`.github/workflows/ci.yml`)

## 5. How It Works

1. The client or freelancer answers a questionnaire. Each answer decides which of the 120 questions still apply, so a portfolio site never sees payment or booking questions.
2. When nothing is left to ask, the narrowed set of questions and answers is locked and sent to Gemini.
3. Code checks what the AI returns. A requirement is **Confirmed** only if its quote appears word for word in the client's answers or messages.
4. The client answers follow-ups and edge cases, then approves the brief on their own page. Approval locks the scope.
5. The freelancer gets a development plan built from the approved scope.

Client and freelancer see the same five steps: **Questions → AI check → Follow-ups → Brief and approval → Build**. A freelancer can start and send the client a link, or a client can start and share the finished brief with a freelancer.

| Part | Location |
|---|---|
| Question bank and branch conditions (data only) | `backend/app/data/question_bank.json` |
| Branching engine | `backend/app/services/discovery/engine.py` |
| Facts, conflicts and technical notes | `backend/app/services/discovery/facts.py` |
| Agents (requirement, validation, questions, scenarios, reality check, scope guard, orchestrator) | `backend/agents/` |
| Storing results, brief, score, approval | `backend/app/services/analysis.py` |
| Client and freelancer roles, steps, sharing | `backend/app/services/collaboration.py` |
| PDF and development plan | `backend/app/services/pdf.py`, `backend/app/services/plan.py`, `backend/agents/planner.py` |
| Gemini client | `backend/app/services/gemini_service.py` |

**Branching choices that go beyond the PDF.** Sets 6, 8 and 9 have a one-line screening question when earlier answers do not settle whether they apply. Account questions are skipped when only public visitors use the product and no account is needed. The "last slot" question is skipped when there is no capacity limit. Questions about data loss, input errors, restricted actions and audit history are skipped for information-only sites that store nothing.

**Estimates are advisory.** RealityCheck uses the effort table in `backend/agents/reality_check.py`. The hours are starting points, so adjust them to your own projects.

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
│   ├── agents/          # 8 agents + shared base
│   ├── alembic/         # PostgreSQL migrations (0001 to 0004)
│   ├── app/             # Core config, security, exceptions, models, schemas, routers
│   ├── database/        # Session, init_db.py, seed.py
│   ├── middleware/      # RequestContextMiddleware
│   ├── routes/          # /api/* FastAPI routers
│   ├── services/        # Backend-only GeminiService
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
        ├── pages/       # Application pages
        ├── routes/
        ├── services/    # Axios API clients
        ├── tests/       # Vitest + RTL suite
        └── utils/
```

## 8. API Endpoint Overview

See [docs/API.md](docs/API.md) for the full list and the order to call it in. Swagger UI is at `/docs`.

## 9. Database Structure

16 PostgreSQL tables managed via SQLAlchemy ORM and Alembic:
`users`, `projects`, `project_requests`, `requirements`, `evidence`, `questions`, `scenarios`, `feasibility_assessments`, `approved_scopes`, `scope_changes`, `brief_versions`, `client_responses`, `approval_records`, `discovery_sessions`, `discovery_answers`, `development_plans`.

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

## 14. Status

- **Working:** conditional questionnaire with client link, AI analysis with evidence checks and rule-based fallback, follow-up questions, scenarios, feasibility, scope changes, understanding score, versioned briefs, approval by the client on their own page, client and freelancer dashboards, sharing by link, PDF download and development plan.
- **Not built yet:** email through Resend (links are shared by copy or WhatsApp) and Google sign-in.

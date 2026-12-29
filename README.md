# BriefReady — AI-Powered Project Requirement Intelligence

Developed by **Team Commit2.0**.

> **Core Principle:** AI suggests. Code checks. People decide.

BriefReady transforms vague client messages, emails, and project requests into structured, evidence-backed, and client-approved project briefs.

---

## Architecture Overview

- **Frontend:** React.js, Vite, JavaScript, Tailwind CSS, React Router, Axios, React Flow
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, JWT Authentication
- **Database:** PostgreSQL
- **AI Layer:** Google Gemini API (backend-only) + Seven-Agent Skeleton Architecture (`backend/agents/`)
- **Testing:** Pytest + FastAPI `TestClient`, Vitest + React Testing Library
- **Deployment:** Docker, Docker Compose, Render (backend), Vercel (frontend), GitHub Actions CI

---

## Seven-Agent Architecture (`backend/agents/`)

1. `orchestrator.py` — Workflow coordination
2. `requirement.py` — Requirement extraction and classification (`Confirmed`, `Unclear`, `Missing`)
3. `validation.py` — Evidence quotations, vague words, and contradiction checks
4. `questions.py` — Ranked clarification question generation
5. `scenarios.py` — Edge-case scenario stress questionnaire
6. `reality_check.py` — Budget, timeline, and feature feasibility evaluation
7. `scope_guard.py` — Approved scope and scope-change impact tracking

> Note: Agent modules are structured skeletons with interfaces, docstrings, and `TODO` markers for future AI pipeline implementation.

---

## Local Setup

### 1. Environment Configuration
```bash
cp .env.example .env
# Update SECRET_KEY, POSTGRES_PASSWORD, DATABASE_URL, and GEMINI_API_KEY
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs` and `http://localhost:8000/redoc`.

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

### 4. Docker Compose
```bash
docker compose up --build
```

---

## Running Tests

### Backend (Pytest)
```bash
cd backend
pytest -v
```

### Frontend (Vitest)
```bash
cd frontend
npm test
```

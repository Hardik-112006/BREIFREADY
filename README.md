# BriefReady — AI-Powered Project Requirement Intelligence

Developed by **Team Commit2.0**.

> **Core Principle:** AI suggests. Code checks. People decide.

---

## 1. Project Overview

**BriefReady** is an AI-powered project requirement intelligence and brief-generation platform that transforms vague client messages, emails, and project requests into structured, evidence-backed, and client-approved project briefs.

### Problem Statement
Freelancers, independent developers, and software agencies routinely lose time and margin to ambiguous client requests, unstated edge cases, mismatched timeline/budget expectations, and unrecorded scope creep. BriefReady introduces a structured, evidence-first workflow so both parties align before implementation begins.

### How BriefReady Works
- **Client–Freelancer Collaboration:** Both the client and freelancer operate on the same shared `Project` record and versioned `BriefVersion` history, with role-isolated dashboards and permissions.
- **Evidence-Backed Classification:** Requirements extracted from the client's submitted brief are classified into **Confirmed**, **Unclear**, and **Missing** — and a requirement cannot be marked **Confirmed** without verbatim supporting evidence.
- **Unclear → Confirmed Synchronization:** When the client answers clarification MCQs with specific, non-vague details, the backend automatically promotes the linked requirement to **Confirmed** and attaches the client's answer as supporting `Evidence` without creating duplicate records. Vague or undecided answers (`not sure`, `maybe`, etc.) keep the requirement **Unclear**.

---

## 2. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite 5, JavaScript, Tailwind CSS 3, React Router 7, Axios, React Flow 11, Lucide React |
| **Backend** | Python, FastAPI, Pydantic v2, pydantic-settings, SQLAlchemy 2, Alembic, PyJWT, bcrypt, fpdf2 |
| **Database** | PostgreSQL (production/Docker via `psycopg2`/`psycopg`), SQLite (`briefready_dev.db` for local dev & in-memory for tests) |
| **AI Provider** | Google Gemini API via `google-genai` (backend-only, default `gemini-3.8-flash` with fallback `gemini-3.5-flash-lite`) + rule-based fallback |
| **Testing** | Pytest + FastAPI `TestClient` (backend), Vitest + React Testing Library + jsdom (frontend) |
| **Deployment & CI/CD** | Docker, Docker Compose, Render (`render.yaml`), Vercel (`frontend/vercel.json`), GitHub Actions (`.github/workflows/ci.yml`) |

---

## 3. Complete Client Workflow

1. **Registration & Login:** Clients sign up (`/register?role=client`) or sign in (`/login`).
2. **Forgot & Reset Password:** Clicking **Forgot Password?** on `/login` opens `/forgot-password`. Only registered, active accounts receive a time-limited, single-use reset link (`/reset-password?token=...`), while the UI returns a generic confirmation message.
3. **Create & Submit Project:** From **My Projects** (`/dashboard`), the client opens `/projects/new`, enters project title, original idea/summary, and details, and can ask a freelancer straight away. The freelancer still has to accept.
   - **Find a freelancer** (`/find-freelancer/:id`): without a freelancer, the client answers up to 10 adaptive questions and sees the three best matches with reasons. They ask one at a time; after a decline they ask the next.
4. **Waiting Screen:** Once a freelancer has accepted, the client sees `Sent – Waiting for Freelancer Response` — no unrequested questionnaire is shown before the freelancer analyses the brief.
5. **Answer Initial 10 Interactive MCQs:** Once the freelancer generates and sends Round 1, the client sees interactive single-select radio buttons, multi-select checkboxes, optional `Other` text inputs, and optional clarification comments, with Previous/Next navigation and persistence.
6. **Answer Adaptive Follow-up Questions (Round 2):** After Round 1 submission, the freelancer generates and sends a mandatory second follow-up MCQ round. Conditional `ask_if` rules dynamically show or hide dependent questions based on prior answers.
7. **Review Structured Brief:** Once Step 1 is verified and the freelancer sends the brief, the client reviews it on their portal (`/client/:token`).
8. **Approve, Request Changes, or Decline:**
   - **Approve:** Locks the approved brief version, records approval in `ApprovalRecord`, and unlocks Stage 03 (`Build`) for the freelancer.
   - **Request Changes:** Returns the brief to the freelancer while preserving all previous client answers and brief versions.
   - **Decline:** Marks the project declined and keeps `Build` permanently locked.
9. **View Delivered Website:** After the freelancer completes all Build Plan tasks, marks the Build Plan completed, and sends the live URL, the client sees the delivery status and can open the delivered website directly from their dashboard.

---

## 4. Complete Freelancer Workflow

1. **Registration & Login:** Freelancers sign up or log in (`/login`) and access **Dashboard**, **Received Briefs** (`/received`), **My Clients** (`/clients`, view-only), and **Profile & Settings** (`/settings`).
   - **Profile and requests:** Freelancers add skills, smallest budget and availability in **Profile & Settings**. New client requests appear on the dashboard with **Accept** and **Decline**; the project opens only after accepting.
2. **Open Received Brief → Project Workspace:** Opening a received project lands directly on **Stage 01 – Requirement Analysis** (`/projects/:projectId/requirements`) — never on a client discovery questionnaire.
3. **Inspect Original Brief & Run Requirement Analysis:** View the read-only client brief (`project.summary` / `ProjectRequest`) and click **Analyze Brief** (`POST /api/requirements/analyze`) to classify requirements into **Confirmed**, **Unclear**, and **Missing** with **Evidence Viewer** and **RealityCheck** tabs.
4. **Initial Scenario Stress:** Run **ScenarioStress** (`POST /api/scenarios/analyze` + `POST /api/projects/{project_id}/scenarios/mark-tested`) to identify edge cases, contradictions, and hidden requirements.
5. **Generate & Send Initial 10 MCQs (Round 1):** Click **Generate Questions** (`POST /api/questions/generate`) to select up to 10 project-specific MCQs from the 120-question bank, review them, and click **Send to Client** (`POST /api/projects/{project_id}/followups/send`).
6. **Review Client Answers & Run Scenario Stress Again:** Inspect Round 1 answers (which automatically sync eligible requirements to **Confirmed**), then re-run Scenario Stress.
7. **Generate & Send Follow-up MCQs (Round 2):** Generate the follow-up batch (at most 3 per project, edge cases included) from the remaining eligible questions in the 120-question bank, send to the client, and review their responses.
8. **Verify Step 1:** Click **Verify & Complete Step 1** (`POST /api/projects/{project_id}/step1/verify`) to unlock **Stage 02 – Brief & Approval**.
9. **Prepare, Lock & Send Brief:** Edit/generate the structured brief (`/projects/:projectId/brief`), review **Mutual Understanding** (`/projects/:projectId/understanding`) and **Approval History** (`/projects/:projectId/approvals`), toggle draft locks if needed, and send the brief for client approval.
10. **Build Plan & ScopeGuard (Stage 03):** After client approval unlocks Stage 03, generate the **Development Plan** (`/projects/:projectId/plan`) and manage scope changes in **ScopeGuard** (`/projects/:projectId/scope`).
11. **Complete Tasks → Mark Build Plan Completed → Deliver Website:** Check off each individual Build Plan task, click **Mark Build Plan as Completed** (enabled only when 100% of tasks are complete), enter the live website URL, and click **Send Website to Client**.

---

## 5. AI Question Generation Architecture

BriefReady uses a shared, structured question bank in [`backend/app/data/question_bank.json`](backend/app/data/question_bank.json) paired with deterministic conditional logic and fuzzy relevance scoring:

- **Question Bank Structure:** **120 questions** organized into **12 topic sets** (`S01`–`S12`), including **3 initial screening/root questions** and `ask_if` conditional dependency rules (`q`, `in`, `not_in`, `all`, `any`, `not`) evaluated by [`backend/app/services/discovery/engine.py`](backend/app/services/discovery/engine.py).
- **Project-Specific Selection ([`backend/app/services/adaptive_questions.py`](backend/app/services/adaptive_questions.py)):**
  - Never dumps all 120 questions on the client.
  - Scores bank questions against the project summary, confirmed/unclear/missing requirements, and prior answers using fuzzy keyword/semantic matching.
  - Automatically pulls in required parent `ask_if` screening questions when a dependent question is selected.
  - Asks up to **10 main MCQs** once (`FIRST_ROUND_LIMIT = 10`), skipped when the client completed the questionnaire. After that a project gets at most **3 follow-ups**, questions and edge cases together (`FOLLOWUP_LIMIT = 3`).
- **Adaptive Branching & Round 2 Follow-ups:**
  - Previously asked/answered questions are excluded so Round 2 never repeats Round 1.
  - Questions ruled out by prior `ask_if` answers (e.g., skipping payment gateway questions when the client selects "No" for online payments) are excluded or hidden dynamically.
  - Even if all initial requirements are already **Confirmed**, Round 2 still selects relevant validation MCQs from the remaining eligible bank questions.
- **Fallback Behaviour Without AI Configuration:**
  - The 120-question bank, `ask_if` branching engine, fuzzy question scoring, evidence quote checking, and rule-based requirement/scenario/plan analysis work **without** `GEMINI_API_KEY`.
  - When `GEMINI_API_KEY` is unset or unreachable, `GeminiService.is_configured` is `False` and endpoints surface `ai_error` / rule-based notices rather than pretending AI output succeeded.

---

## 6. Project Stage Gating

The freelancer workspace enforces three sequential stages in both the UI ([`ProjectFlowBar.jsx`](file:///d:/PROJECTS/BRIEFREADY/frontend/src/components/ProjectFlowBar.jsx), [`AppLayout.jsx`](file:///d:/PROJECTS/BRIEFREADY/frontend/src/layouts/AppLayout.jsx)) and backend APIs ([`collaboration.py`](file:///d:/PROJECTS/BRIEFREADY/backend/app/services/collaboration.py)):

1. **Step 1 – Requirement Analysis**
   - Includes: Original brief inspection (`Request Editor`), `Requirement Analysis` (with `Evidence Viewer` & `RealityCheck` tabs), `Question Manager` (Round 1 & Round 2), `ScenarioStress`, and Step 1 verification.
   - Cannot complete until Requirement Analysis, ScenarioStress, Round 1, and Round 2 are all completed and verified via `POST /api/projects/{project_id}/step1/verify`.
2. **Step 2 – Brief & Approval** *(Locked until Step 1 is verified)*
   - Includes: `Brief Editor` (with persistent lock/unlock), `Mutual Understanding`, and `Approval History`.
   - Client–freelancer projects receive `409 Conflict` from `POST /api/brief/generate` if Step 1 is not verified.
3. **Step 3 – Build** *(Locked until explicit final client approval)*
   - Includes: `Development Plan`, `ScopeGuard`, task completion verification, and `Website Delivery`.
   - Direct API calls to `/plan`, `/build/complete`, `/delivery`, or `/scope` return `409 Conflict` before explicit client approval.

---

## 7. Build Plan and Website Delivery

- **Individual Task Tracking:** Every phase in `DevelopmentPlan` tracks per-task `done` booleans persisted via `PATCH /api/projects/{project_id}/plan/phases/{key}/tasks/{task_index}`.
- **Progress & Counts:** `plan_stats()` calculates `total_tasks`, `completed_tasks`, `pending_tasks`, `progress_percent`, and `all_completed`.
- **Strict Completion Gate:**
  - The **Mark Build Plan as Completed** button remains disabled while any task or milestone is pending.
  - `POST /api/projects/{project_id}/build/complete` verifies `is_build_unlocked(project)` and `is_plan_completed(project)` on the backend (`409` if any task is incomplete) and records `build_completed = True`, `build_completed_at`, and `build_completed_by_id`.
- **Website Delivery:**
  - The **Website Delivery** box unlocks **only** after explicit Build Plan completion (never merely because progress reached 100%).
  - `POST /api/projects/{project_id}/delivery` validates an `http://` or `https://` URL, persists `delivery_url`, `delivery_status = "sent"`, and `delivered_at`, and displays the clickable delivery link on the client's dashboard.

---

## 8. Installation and Local Setup

### Prerequisites
- Python 3.11+ (tested with Python 3.14)
- Node.js 18+ and npm
- PostgreSQL 16 (optional for local dev; SQLite `briefready_dev.db` works out of the box)

### 1. Clone & Configure Environment
```bash
git clone <your-repo-url>
cd BRIEFREADY
cp .env.example .env
```

### 2. Backend Setup & Migrations
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python database/seed.py   # Optional synthetic dev seed data
uvicorn main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev -- --port 5174
```

### 4. Docker Compose (PostgreSQL + Backend + Frontend)
```bash
docker compose up --build
```

---

## 9. Environment Variables

`.env.example` exists at the repository root (no `.env` file is committed). Key variables:

| Variable | Service | Purpose |
|---|---|---|
| `SECRET_KEY` | Backend | Signing key for JWT access tokens |
| `ALGORITHM` | Backend | JWT algorithm (default `HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Backend | JWT access token lifetime (default `60`) |
| `RESET_TOKEN_EXPIRE_MINUTES` | Backend | Password reset token lifetime in minutes (default `30`) |
| `DATABASE_URL` | Backend | PostgreSQL or SQLite SQLAlchemy URL |
| `CORS_ORIGINS` | Backend | Comma-separated allowed frontend origins |
| `FRONTEND_URL` | Backend | Base frontend URL used in password reset links |
| `GEMINI_API_KEY` | Backend | Google Gemini API key (backend-only, never exposed to frontend) |
| `GEMINI_MODEL` | Backend | Primary Gemini model (default `gemini-3.8-flash`) |
| `GEMINI_FALLBACK_MODEL` | Backend | Fallback Gemini model (default `gemini-3.5-flash-lite`) |
| `RESEND_API_KEY` | Backend | Optional Resend API key for password reset emails (logs link in dev if empty) |
| `VITE_API_BASE_URL` | Frontend | Backend API base URL (e.g. `http://localhost:8000/api/v1`) |
| `VITE_CURRENCY` | Frontend | Display currency code (default `INR`) |

---

## 10. API Documentation

Interactive Swagger documentation is available at `/docs` (and ReDoc at `/redoc`). See also [`docs/API.md`](docs/API.md). Core verified endpoints include:

- **Authentication (`/api/v1/auth`):**
  - `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me`, `GET /api/v1/auth/freelancers`
  - `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password`
- **Projects & Submission:**
  - `GET/POST /api/v1/projects`, `GET/PATCH/DELETE /api/v1/projects/{project_id}`
  - `POST /api/projects/{project_id}/submit`
  - `POST /api/projects/{project_id}/step1/verify`
- **Matching (score: skills 60, budget 20, workload 20; no AI, see `backend/app/services/matching.py`):**
  - `GET /api/match/skills`, `GET /api/projects/{project_id}/matches`
  - `POST /api/projects/{project_id}/match-requests`, `DELETE /api/projects/{project_id}/match-requests/{request_id}`
  - `GET /api/match-requests`, `POST /api/match-requests/{request_id}/accept`, `POST /api/match-requests/{request_id}/decline`
- **Requirement Analysis, Questions & Scenarios:**
  - `POST /api/requirements/analyze`, `POST /api/requirements/validate`
  - `POST /api/questions/generate`, `POST /api/scenarios/analyze`, `POST /api/projects/{project_id}/scenarios/mark-tested`
  - `POST /api/reality-check`, `POST /api/understanding-score`
- **Client Portal (`/api/public/portal/{token}`):**
  - `GET /api/public/portal/{token}`
  - `PUT /api/public/portal/{token}/followups/{kind}/{item_id}`
  - `POST /api/public/portal/{token}/followups/submit`
  - `POST /api/public/portal/{token}/brief/{brief_id}/decision`
- **Briefs, Lock & Approvals:**
  - `POST /api/brief/generate`, `POST /api/brief/{brief_id}/send`
  - `POST /api/brief/{brief_id}/lock`, `POST /api/brief/{brief_id}/unlock`
  - `GET/POST /api/v1/projects/{project_id}/briefs`, `PATCH /api/v1/projects/{project_id}/briefs/{brief_id}`
- **Build Plan, Scope & Website Delivery:**
  - `GET/POST /api/projects/{project_id}/plan`
  - `PATCH /api/projects/{project_id}/plan/phases/{key}`
  - `PATCH /api/projects/{project_id}/plan/phases/{key}/tasks/{task_index}`
  - `POST /api/projects/{project_id}/build/complete`
  - `POST /api/projects/{project_id}/delivery`
  - `GET/POST /api/v1/projects/{project_id}/scope`

---

## 11. Database Structure

Database tables managed via SQLAlchemy ORM and Alembic migrations (`0001` through `0011_matching`):

- `users` & `password_reset_tokens` (one-to-many hashed single-use reset tokens)
- `projects` (shared record linking `owner_id`, `client_id`, `freelancer_id`, `question_round`, `step1_verified_at`, `build_completed`, `build_completed_by_id`, `delivery_url`, `delivery_status`)
- `match_requests` (`pending` / `accepted` / `declined` / `cancelled`, at most one pending per project)
- `project_requests`
- `requirements` (`category`: `confirmed` / `unclear` / `missing`) & `evidence` (verbatim quotes + client clarification answers)
- `questions` (ranked MCQs with `bank_question_id`, `batch_id`, `multi_select`, `allow_other`, `is_required`, `selected_options`, `client_comment`, `condition_question_id`)
- `scenarios` & `feasibility_assessments`
- `brief_versions` (versioned markdown briefs with `status` and `is_locked`), `client_responses`, `approval_records`
- `approved_scopes` & `scope_changes`
- `discovery_sessions` & `discovery_answers`
- `development_plans` (JSON `phases` storing per-phase status and per-task `done` flags)

---

## 12. Testing

See [`TESTING.md`](TESTING.md) for the full test guide.

```bash
# Backend (Pytest + FastAPI TestClient)
cd backend
.\.venv\Scripts\python.exe -m pytest -q

# Frontend (Vitest + React Testing Library + Vite production build)
cd frontend
npm test
npm run build
```

Backend tests cover authentication, password recovery (`test_password_reset.py`), project submission, adaptive 10-MCQ generation & `ask_if` branching (`test_adaptive_mcq_and_lock.py`), mandatory Round 2 & sequential 3-stage gating (`test_sequential_stages_and_followup_round.py`), brief locking, approvals, Build Plan task completion, and website delivery (`test_user_flows.py`).

---

## 13. Project Structure

```text
BRIEFREADY/
├── .github/workflows/ci.yml
├── .env.example
├── docker-compose.yml
├── render.yaml
├── TESTING.md
├── docs/
│   └── API.md
├── backend/
│   ├── main.py / config.py
│   ├── agents/          # Orchestrator, Requirement, Validation, Questions, Scenarios, RealityCheck, ScopeGuard, Planner
│   ├── alembic/         # Migrations 0001 through 0010_build_completed_by
│   ├── app/
│   │   ├── api/routers/ # /api/v1/* endpoints
│   │   ├── core/        # Config, security, rate_limit, exceptions
│   │   ├── data/        # question_bank.json (120 questions, 12 sets)
│   │   ├── models/      # 17 SQLAlchemy ORM models
│   │   ├── schemas/     # Pydantic request/response schemas
│   │   └── services/    # analysis, adaptive_questions, collaboration, discovery, email, gemini_service, plan, pdf
│   ├── database/        # init_db.py, seed.py, session.py
│   ├── routes/          # /api/* routers including portal.py and intelligence.py
│   └── tests/           # Pytest suite
└── frontend/
    ├── vercel.json
    ├── Dockerfile
    └── src/
        ├── components/  # Reusable UI components, ProjectFlowBar, FollowupList, ProjectCards
        ├── context/     # AuthContext, ToastContext
        ├── flow/        # React Flow TraceabilityGraph
        ├── layouts/     # Responsive 3-stage AppLayout
        ├── pages/       # Auth, Password Reset, Dashboard, RequirementAnalysis, Questions, Scenarios, Brief, Plan, ScopeGuard
        ├── routes/      # AppRoutes, ProtectedRoute
        ├── services/    # Axios API clients
        ├── tests/       # Vitest + RTL test suite
        └── utils/       # flow.js, validators.js, navigation.js, formatters.js
```

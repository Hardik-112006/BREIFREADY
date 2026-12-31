# BriefReady API

Interactive documentation: `http://localhost:8000/docs`.

Every endpoint is available under `/api`. The frontend uses `/api/v1`. Send `Authorization: Bearer <token>` except where marked *public*. Errors return `{"detail": "..."}`.

## 1. Accounts you need

| Service | Purpose | Needed? | Where to put it |
|---|---|---|---|
| Google Gemini API | Requirements, follow-up questions, scenarios, trade-offs | Needed for AI. Without it, built-in rules are used | `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL` (used when the main model is busy) |
| PostgreSQL | Stores everything | Yes in production | `DATABASE_URL` |
| Resend | Email links and approvals | Optional, not built yet | `RESEND_API_KEY` |
| Google OAuth 2.0 | Google sign-in | Optional, not built yet | `GOOGLE_CLIENT_ID` |

## 2. Main flow, in order

| # | Method | Path | What it does |
|---|---|---|---|
| 1 | POST | `/api/auth/register`, `/api/auth/login` | Returns `access_token` |
| 2 | POST | `/api/projects` | `{title, client_name}` |
| 3 | GET | `/api/projects/{id}/discovery` | Next question, progress, answers, open items, conflicts |
| 4 | PUT | `/api/projects/{id}/discovery/answers/{question_id}` | `{"options": ["a"], "detail": "..."}`. Returns the next question |
| 5 | POST | `/api/projects/{id}/discovery/complete` | Locks the narrowed set. 409 while questions remain |
| 6 | GET | `/api/projects/{id}/discovery/final-set` | The questions and answers that go to the AI |
| 7 | POST | `/api/requirements/analyze` | `{project_id}`. Runs the AI and the checks |
| 8 | POST | `/api/brief/generate` | `{project_id}`. Creates a brief version |
| 9 | POST | `/api/brief/{id}/approve` | `{approver_name, decision}`. Approval locks the scope |

## 3. Discovery

| Method | Path | What it does |
|---|---|---|
| GET | `/api/discovery/question-bank` | All questions and their conditions |
| GET | `/api/projects/{id}/discovery/technical-notes` | Technical suggestions for the freelancer only |
| POST / DELETE | `/api/projects/{id}/discovery/share` | Create or turn off the client link |
| GET | `/api/public/discovery/{token}` | *Public.* Client view |
| PUT | `/api/public/discovery/{token}/answers/{question_id}` | *Public.* Client answers |
| POST | `/api/public/discovery/{token}/complete` | *Public.* Client sends the answers |

Answers use the option keys `a` to `d`, plus `other` (needs `detail`) and `not_sure` (becomes an open item). Questions with `"multi": true` accept several keys. Amounts are plain numbers and dates are `YYYY-MM-DD`.

## 4. Analysis

| Method | Path | Body besides `project_id` |
|---|---|---|
| POST | `/api/requirements/validate` | `apply`: move unsupported requirements to unclear |
| GET | `/api/requirements/{id}` | none |
| POST | `/api/questions/generate` | none |
| POST | `/api/scenarios/analyze` | none |
| POST | `/api/reality-check` | `client_budget`, `client_timeline_weeks`, `hourly_rate` (all optional) |
| POST | `/api/scope/analyze` | `change_description`, `change_title`, `save` |
| POST | `/api/understanding-score` | none |
| GET / PUT | `/api/brief/{id}` | PUT: `title`, `content_markdown`. Approved briefs are locked |
| POST | `/api/workflow/run?project_id=` | Analysis and brief in one call |

AI endpoints return `source`: `gemini`, `rules`, or `mixed`. If Gemini fails, the reason is in `ai_error` or `ai_errors` and the rules take over.

## 5. Client and freelancer

A project has two sides. The creator is one of them, and the other joins with a private link.

| Method | Path | What it does |
|---|---|---|
| POST | `/api/projects/{id}/followups/send` | Freelancer puts follow-up questions and edge cases on the client page |
| POST | `/api/brief/{id}/send` | Freelancer sends the newest draft for approval. The version is then locked |
| GET | `/api/public/portal/{token}` | *Public.* Follow-ups, shared brief, steps and next action |
| PUT | `/api/public/portal/{token}/followups/{question or scenario}/{id}` | *Public.* `{answer}` |
| POST | `/api/public/portal/{token}/brief/{id}/decision` | *Public.* `{approver_name, decision, comments}` |
| POST | `/api/public/portal/{token}/changes` | *Public.* `{description}`. The client asks for a change after approval |
| POST | `/api/public/portal/{token}/changes/{id}/decision` | *Public.* `{decision, impact_hours, impact_cost, impact_timeline_days}`. 409 if the estimate changed |
| POST | `/api/public/portal/{token}/claim` | A client account adds the project. From then on only that account can answer or decide |
| POST / DELETE | `/api/projects/{id}/freelancer-invite` | Client creates or turns off a single-use link |
| GET, POST | `/api/invites/{token}`, `/api/invites/{token}/accept` | Preview, then join as the freelancer |
| DELETE | `/api/projects/{id}/freelancer` | Client removes the freelancer, or the freelancer leaves |
| PATCH | `/api/projects/{id}/plan/phases/{key}` | `{status}`: todo, in_progress or done. The client sees it |
| GET | `/api/projects/{id}/matches` | Client: what the project needs, the three best freelancers with reasons, earlier requests |
| POST, DELETE | `/api/projects/{id}/match-requests`, `.../{request_id}` | Client: `{freelancer_id, message}` asks one freelancer, or cancels. 409 while another request is open |
| GET | `/api/match-requests` | Freelancer: open requests |
| POST | `/api/match-requests/{id}/accept`, `.../decline` | Freelancer: join the project, or say no with an optional `{reason}` |
| GET | `/api/brief/{id}/pdf`, `/api/public/portal/{token}/brief/pdf` | Brief as a PDF |
| GET / POST | `/api/projects/{id}/plan` | Freelancer reads or builds the development plan. 409 until the client approves |

`GET /api/projects` returns `my_role`, `steps` and `next_step` for the dashboards. Approval records have a `source`: `client_account`, `client_link` or `recorded_by_freelancer`.

## 6. Record management

List, create and update, with `?project_id=`: `/api/requests`, `/api/requirements`, `/api/evidence`, `/api/questions`, `/api/scenarios`, `/api/feasibility`, `/api/scope/approved`, `/api/scope/changes`, `/api/briefs`, `/api/approvals`, `/api/approvals/client-responses`. Profile: `/api/users/me`.

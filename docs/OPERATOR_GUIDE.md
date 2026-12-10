# ALPIC OS Operator Guide

This guide describes the implementation in this repository today. ALPIC OS is a local, CEO-controlled company workspace with persistent tasks and records. It is **not yet an unattended autonomous company**: AI work is manually started, several employees have narrow tools, and production infrastructure is incomplete. Use this guide to run the local application, give work, inspect outcomes, and recover from common issues without mistaking queued work for completed work.

## 1. What is in the system

### Application flow

```text
Browser (Next.js UI)
  -> authenticated FastAPI routes
      -> task runner / provider clients / Proxy Brain
          -> SQLite database in data/alpic.db
```

- `app/` is the Next.js and React interface. The main navigation and workspace pages are in `app/page.tsx`; the visual system is in `app/styles.css`.
- `app/components/EmployeeAvatar.tsx` maps employee IDs to the official PNGs in `public/assets/employee-logos/`. The source originals are retained in `emp_logo/`. EMP 002 has no logo and remains reserved.
- `app/components/EarthModelDialog.tsx` collects inputs for EARTH's deterministic financial model.
- `backend/api.py` is the FastAPI application, CEO token check, request validation, and HTTP endpoints.
- `backend/runner.py` executes an explicitly started task, stores results, and creates MARS review/revision handoffs.
- `backend/provider.py` calls OpenAI and Tavily when configured. It raises an error when required credentials are missing; it does not fabricate model output or web results.
- `backend/database.py` creates the SQLite schema and mirrors the employee registry. `data/alpic.db` is the local durable database.
- `backend/registry.py` defines the canonical employee identities, departments, and colors.
- `agents/<employee>/` contains each active employee's identity, responsibilities, system prompt, permission policy, README, entrypoint, and tool boundary. These folders define separation and instructions; they do **not** each contain a complete independent execution engine. Most execution currently goes through the shared runner.
- `agents/earth/financial_analysis.py` contains the local, deterministic course feasibility formulas.
- `proxy_brain/context_builder.py` builds a bounded, employee-scoped task brief; `memory_writer.py` appends sourced/verified memory records; `checkpoint_manager.py` writes recoverable execution checkpoints.
- `backend/tests/` contains API, workflow, memory, and official-logo checks.
- `README.md`, `ARCHITECTURE.md`, `ROADMAP.md`, and `DEVELOPMENT_LOG.md` are the short project status documents. This guide is the longer operating manual.

### Screens and what they do

| Screen | Current use | Current boundary |
| --- | --- | --- |
| Command Center | Shows employee cards, current tasks, recent activity, and lets you queue an objective for SUN. | Queueing an objective does not start it automatically. You must open its task and press Run. |
| Employee Directory | Lists employees and their current status; opens a profile. | EMP 002 is deliberately inactive/reserved. |
| Employee Profile | Shows the official employee image, role, status, and assigned task history. | Editing employee prompts and permissions is not implemented in the UI. |
| Task Manager | Creates assignments, filters by employee, shows task status, starts eligible tasks, exposes EARTH's model on EARTH tasks, and allows queued/blocked tasks to be cancelled. | Only the runner/review workflow can mark work in progress, under review, approved, or done. |
| Communication Center | Sends a CEO note to an active employee, stores the message, and copies it to that employee's memory. | This is internal database communication, not email, Slack, or an automatic agent conversation loop. |
| Approval Center | Creates a request with requester, optional task, reason, proposed action, evidence, and consequences; shows pending requests and decision history; lets the CEO approve, reject, or request changes. | The record is an auditable decision only; external actions are not wired to execute. |
| Company Memory | Searches saved continuity records and shows source/verification labels. | It is a bounded record search, not semantic/pgvector retrieval. |
| Resource Monitor | Shows recorded provider tokens, recorded costs if present, completed call duration, task token budgets, and tool outcomes. | A cost is unpriced unless an actual cost value exists; no current model price is inferred. |
| Reports & Analytics | Summarizes recorded task counts, completions, and recorded spend. | Metrics are based on database records, not forecasts or independently verified company results. |
| Integrations / Settings | Shows local provider and database configuration state and setup hints. | These pages are mostly read-only status information, not full integration or account management controls. |

The shared avatar component uses the official employee logo throughout the employee cards, directory, profiles, task assignments, communication, activity, memory, and reports where an employee identity appears. It preserves the source PNG and fits it with `object-fit: contain`.

## 2. Install and configure

### Prerequisites

- Python 3.11 or newer.
- Node.js 20 or newer and npm.
- Internet access only if you need to install packages or call configured external providers.
- Optional: an OpenAI or Gemini API key for model calls; a Tavily API key for MERCURY web search.

From the repository root (`Alpic os`), install dependencies once:

```powershell
python -m pip install -r requirements.txt
npm install
```

The Python requirements include FastAPI/Uvicorn, Pydantic, SQLite support through Python, OpenAI and HTTP clients. The frontend uses Next.js, React, TypeScript, and Lucide icons. PostgreSQL packages may appear in the requirements, but the application database adapter is SQLite-only today; installing those packages does not enable PostgreSQL support.

### Environment setup

The backend reads `.env` from the repository root. If `.env` already exists, keep it and edit it locally; do not overwrite it with the example. If you need to create one, copy `.env.example` first. Replace its sample CEO token with a strong random secret. You can generate one locally with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Put the generated value in the local `.env` as `CEO_API_TOKEN`. Do not paste that token or provider keys into a chat, screenshot, source file, or frontend variable.

| Variable | Required? | Purpose |
| --- | --- | --- |
| `CEO_API_TOKEN` | Yes | Shared bearer token used by the CEO UI/API. Use a unique, strong value. |
| `DATABASE_URL` | Local default | Keep `sqlite:///./data/alpic.db`. PostgreSQL URLs are rejected by the current adapter. |
| `AI_PROVIDER` | Optional | Select `openai` or `gemini`. If unset, Gemini is auto-detected when a Gemini key is present. |
| `OPENAI_API_KEY` | For OpenAI model calls | Server-side OpenAI credential. Keep blank if you are not enabling model calls. |
| `OPENAI_MODEL` | Optional | OpenAI model name; defaults to `gpt-4.1-mini`. Confirm your account supports it. |
| `GEMINI_API_KEY` | For Gemini model calls | Preferred server-side Google AI Studio credential. `GOOGLE_API_KEY` is also accepted; with `AI_PROVIDER=gemini`, a key in the legacy `OPENAI_API_KEY` field is accepted too. Never paste credentials into chat. |
| `GEMINI_MODEL` | Optional | Gemini model name; defaults to `gemini-3.1-flash-lite`, a current low-cost model. Confirm it is available to your AI Studio project. |
| `TAVILY_API_KEY` | For MERCURY | Server-side Tavily search credential. MERCURY also needs a configured AI provider to write the report. |
| `MAX_TOKENS_PER_TASK` | Recommended | Default per-task token cap when a task has no individual budget. A task stops before starting a model call if exhausted or fewer than 256 tokens remain. |
| `API_HOST`, `API_PORT` | Optional in example | The documented launch command uses `127.0.0.1:8000`; change the Uvicorn command explicitly if changing the port. |

Do not set provider keys or `TAVILY_API_KEY` as `NEXT_PUBLIC_*`: those values would be exposed to the browser. For Gemini, set `AI_PROVIDER=gemini` and add the key to `GEMINI_API_KEY`, `GOOGLE_API_KEY`, or the legacy `OPENAI_API_KEY` field; restart the backend after changing `.env`. `NEXT_PUBLIC_API_URL` is a frontend-only optional setting if the API is not at `http://localhost:8000`; restart Next.js after changing it. CORS is currently allowed for `localhost:3000` and `127.0.0.1:3000` only.

### Start the application

Open two PowerShell windows at the project root. Start the backend first:

```powershell
python -m uvicorn backend.api:app --reload --host 127.0.0.1 --port 8000
```

In the second window, start the frontend:

```powershell
npm run dev
```

Open `http://localhost:3000`. Enter the same `CEO_API_TOKEN` value configured in `.env`. The database is initialized automatically at `data/alpic.db` when the backend starts. `/api/health` is a public health/configuration check; the protected API's interactive schema is at `http://localhost:8000/docs`.

To stop development servers, focus each terminal and press `Ctrl+C`. Keep both terminals open while using the app.

## 3. How to give work

### Write an effective task

Give a short title and a clear objective. Include:

1. The business question or deliverable.
2. Context and constraints, including geography, audience, currency, and time period where relevant.
3. Required format (for example, a short memo with sources, a comparison table, or a calculation sheet).
4. What counts as evidence and what should be labeled as an assumption.
5. A clear boundary: no publishing, spending, external messages, deployment, or sensitive student information.

Do not include student names, contact details, assessment records, or other sensitive personal information. The current application is a development workspace, not a student-data system with production privacy controls.

### Assign and run

- For a narrow specialist task, use **New task** in Task Manager, choose the employee, fill the objective, and assign it. The task is stored immediately.
- For a broad objective, enter it in Command Center to queue it for SUN. Open the created SUN task in Task Manager and press its Run button. Queueing alone does not invoke the model.
- A task can run only while `ASSIGNED` or `WAITING`. A dependency must be `APPROVED` or `DONE`. Duplicate/concurrent starts are rejected.
- A successful non-MARS deliverable is saved and moved to `REVIEW`; a separate task for MARS is created. Open and run that review task manually. An approved review marks the original task `APPROVED`.
- If MARS requests a revision or rejects a deliverable, a revision task is created for the original employee. There are at most two automated revision rounds; after that, the task is blocked and escalated to the CEO.
- If credentials or a tool fail, the task should return to `WAITING` with a next step. Fix the underlying issue and run it again. Do not create duplicate tasks just because a run took time.

### Record a CEO decision

1. Open **Approval Center** and choose **New approval request**.
2. Select the active employee making the request. Optionally link the related task.
3. Write the reason, proposed action, supporting evidence, and potential consequences. A vague proposal without evidence is difficult to assess.
4. Save it. The record appears under **Waiting for your decision**; no external action is taken.
5. Choose **Approve record**, **Reject**, or **Request changes**. Add a short CEO note when prompted. The decision is one-time, audited, and appears in **Decision history**.

An approval record is currently an audit/workflow record. It does not publish a draft, spend money, send a message outside ALPIC, or deploy software.

### Employee capability guide

| Employee | Use for | What actually runs today |
| --- | --- | --- |
| SUN / EMP 001 | Break a broad CEO objective into specialist tasks. | OpenAI planning and plan validation when you manually run the SUN task. It can delegate up to 12 tasks. Delegated tasks depend on SUN's task being approved/done; run MARS on SUN's deliverable, then specialists. No background scheduler. |
| MERCURY / EMP 003 | Current web research and competitor/market questions. | Tavily advanced search (up to six result snippets) plus OpenAI synthesis. Needs both keys. The tool does not fetch full pages or guarantee publication-date verification. |
| VENUS / EMP 004 | Brand, marketing, and content drafts. | OpenAI text generation. No publishing, external send, or document integration. |
| EARTH / EMP 005 | Course economics and feasibility. | The **Model** calculator in an assigned EARTH task computes from supplied values. Fill all known costs; optional cost fields default to zero. Optional pessimistic and optimistic learner counts must be supplied together. It does not validate the assumptions against a market or company ledger. |
| MARS / EMP 006 | Independent deliverable review. | OpenAI review in JSON format. It can approve, request revision, reject, or escalate. Review requires the model provider and a manually started MARS task. |
| JUPITER / EMP 007 | Software engineering requests. | **Isolated command execution is disabled.** The runner intentionally refuses this employee's task until a secure sandbox exists. Do not assign code-execution or Git mutation work expecting it to run. |
| SATURN / EMP 008 | Basic operational snapshot. | A deterministic database report; it does not use an AI model. Resource monitoring is a separate CEO UI/API view, not a continuously running SATURN agent. |
| EMP 002 | None. | Reserved and inactive. Do not assign it. |

### EARTH calculations

EARTH calculates revenue, instructor compensation, fixed and variable costs, profit, contribution per learner, break-even learners, customer acquisition cost when learner count is nonzero, lead conversion when positive qualified-lead count is supplied, and optional learner scenarios. It stores the input/result report and creates a MARS review task.

Enter actual or explicitly estimated figures with the currency understood as INR. Do not leave a cost field at its default zero if that cost applies. Its BUILD / TEST MORE / DROP label is a calculation from the entered scenario; it is not permission to invest, hire, advertise, or launch. CEO judgment and approval remain necessary.

## 4. Company data, API, and records

Protected API calls use `Authorization: Bearer <CEO_API_TOKEN>`. A failing auth check returns `401`; missing server-side CEO configuration returns `503`. The API explorer is `/docs` while the backend is running.

| Route | What it does |
| --- | --- |
| `GET /api/health` | Reports API status, database type, and whether AI/search keys are configured (not the keys themselves). |
| `GET /api/bootstrap` | Loads directory, recent tasks, approvals, messages, activity, and headline recorded spend for the UI. CEO token required. |
| `GET /api/resources` | Aggregates model calls, input/output/cached tokens, recorded cost, duration, employee totals, active task budgets, and tool outcomes. CEO token required. |
| `POST /api/commands` | Saves a CEO objective as a high-priority SUN task. It does not run SUN. |
| `POST /api/tasks` | Creates and assigns an active employee task; the API rejects EMP 002. |
| `PATCH /api/tasks/{id}` | Cancels an ASSIGNED, WAITING, or BLOCKED task. Execution and review states cannot be set manually. |
| `POST /api/tasks/{id}/run` | Manually starts a provider-backed employee run. |
| `POST /api/tasks/{id}/earth-analysis` | Runs EARTH's local financial model for an EMP 005 task. |
| `GET/POST /api/messages` | Lists or sends internal structured messages. |
| `GET/POST /api/approvals` and `POST /api/approvals/{id}/decision` | Lists/creates validated approval records (including `status=ALL` history) and records one-time CEO decisions. |
| `GET/POST /api/memory` | Searches or appends continuity records. |
| `GET /api/audit` | Reads recent audit records. |

FastAPI validates many request shapes. Common response codes: `401` authentication; `404` missing record; `409` task status/dependency/concurrency conflict or already-decided approval; `422` invalid input/assignment; `429` task token limit; `503` missing provider/tool configuration; `500` unexpected server or persistence failure.

### Where data lives and how to care for it

- Company tasks, employee registry state, messages, approvals, memories, execution history, tool records, usage, and audit records live in `data/alpic.db`.
- The database is ignored by Git. Keep it on a backed-up local disk. It is not encrypted by this application.
- Back up by stopping the backend (`Ctrl+C`) and copying `data/alpic.db` to a secure, access-controlled backup location. A consistent SQLite backup API can also be used while running; do not copy a database file during active writes unless using a SQLite-aware backup method.
- Periodically check Task Manager for `WAITING`, `BLOCKED`, or old `IN_PROGRESS` items; check the activity feed, MARS review queue, and Resource Monitor. The application does not have an unattended recovery worker or automatic stale-task monitor.
- Do not edit SQLite tables manually unless you have a verified backup and understand foreign keys. Prefer the UI/API so audit records and related task/memory writes are created.
- Do not commit `.env`, provider credentials, real student records, or `data/alpic.db`. Rotate a secret if you accidentally expose it.
- Update packages intentionally: review dependency release notes, install in a development checkout, run the tests and `npm run build`, then retain a known-good backup before updating a live database. There are no migration files yet.

## 5. Limitations and CEO control

The capabilities below are **not implemented as production systems**: PostgreSQL adapter/migrations, durable job queue, automatic retries/restart recovery service, production user accounts/roles, rate limiting, global/daily/monthly budgets, configured token-to-dollar pricing, full-page research retrieval, spreadsheet/document processing, sandboxed JUPITER execution, isolated Git branches, automatic resource alerts, configurable employee prompt UI, database backup automation, production enforcement that gates future external integrations on approvals, deployment integrations, publishing, advertising spend, and external messaging.

OpenAI/Tavily model calls are synchronous and manually triggered. A browser/API timeout or machine shutdown can interrupt a request; checkpoints improve recovery but are not a queue. Token usage is saved for completed provider responses; actual API expenditure remains unknown unless a cost is recorded. The local bearer token is shared and stored in browser `sessionStorage`, so use ALPIC OS only on a trusted local machine/network. Do not expose port 8000 to the public internet.

The Approval Center now creates and lists requests, validates that a requester is an active employee, checks an optional linked task, and shows recorded decisions. An approval record does not execute an external operation. Keep final control over money, strategy, sensitive data, publishing, external contact, and deployments.

## 6. Troubleshooting

| Symptom | Check and recovery |
| --- | --- |
| Frontend says “API unavailable” | Confirm backend terminal is running. Open `http://localhost:8000/api/health`. Check `NEXT_PUBLIC_API_URL` if you changed the API host/port. Restart Next.js after changing frontend environment. |
| Health route works, but sign-in/API says unauthorized | Check that the token typed into the sign-in screen exactly matches the current `CEO_API_TOKEN` in root `.env`. Sign out, then sign in again. The UI keeps the token for the browser session only. |
| Health shows missing AI/search integration or a run returns `503` | Add the needed server-side credential to `.env`, restart Uvicorn, and retry the WAITING task. MERCURY needs both Tavily and OpenAI; most other model-based employees need OpenAI. EARTH's deterministic calculator does not. |
| SUN objective is present but nothing happens | This is expected: command submission queues only. Open the SUN task in Task Manager and press Run. After SUN creates child tasks, run MARS on SUN's review task; once the parent is approved, start the dependent specialist tasks manually. |
| MERCURY returns no report | Verify `TAVILY_API_KEY`, network access, and actual Tavily results. Empty search is an error condition; it must not be treated as completed research. Full-page retrieval is not supported. |
| Task returns `409` | Read its status and dependency. Only ASSIGNED/WAITING tasks run; required parent tasks must be APPROVED or DONE. Do not use the status arrow as a substitute for running/reviewing work. |
| Task returns `429` or becomes BLOCKED | The task reached its token limit or has less than 256 tokens left for a safe call. Review the task and configured `MAX_TOKENS_PER_TASK`; increase only if the task's scope warrants it, then retry safely. Budgets are per task, not company-wide. |
| Task is WAITING after a model error | Read `next_step` in Task Manager and inspect audit/task records. Resolve credentials, network, invalid provider output, or persistence issues before retrying. Completed task runs are not repeated by default. |
| JUPITER task refuses to run | Expected: no isolated command sandbox exists. Reassign to a person or handle code locally with review; do not enable arbitrary host execution as a workaround. |
| EARTH result looks too optimistic | Check every cost field: blank optional fields become zero. Confirm price, learner counts, qualified leads, and scenario units. The calculator only evaluates supplied values and does not verify their truth. |
| Resource Monitor shows “Unpriced” | Token counts may be available while no configured/returned dollar cost exists. The app intentionally does not invent a price. |
| Port 8000 or 3000 is already in use | Stop the other development server you own, or choose another backend port and update `NEXT_PUBLIC_API_URL`. CORS currently permits only frontend origins on localhost port 3000. |
| Windows build reports `spawn EPERM` | Retry `npm run build` from a normal local PowerShell session with permission to start Node worker processes; check endpoint security/antivirus process controls. A successful build must finish the TypeScript step, not only “compiled successfully.” |
| Database says locked or unavailable | Stop duplicate backend processes; let SQLite writes finish; check that the `data` directory is writable and the disk has space. Do not delete `data/alpic.db` to fix a lock. Restore from a known-good backup if the DB is corrupted. |

## 7. Checks to run after changes

From the repository root:

```powershell
python -m unittest backend.tests.test_proxy_brain backend.tests.test_api backend.tests.test_workflow backend.tests.test_employee_assets -v
python -m compileall -q backend proxy_brain agents
npm run build
```

These automated tests use mocked providers where appropriate. A green test suite does not verify live OpenAI/Tavily credentials, real provider billing, production security, PostgreSQL, or a JUPITER sandbox. Test those only after those integrations exist and are configured.

## 8. What to add next

For a dependable company system, the practical sequence is:

1. Build a durable worker queue and restart recovery with explicit job state, cancellation, retries, and timeouts.
2. Add production authentication, role-based access, rate limiting, secret management, encrypted backups, and privacy controls before any sensitive/student data.
3. Implement PostgreSQL migrations/adapter and a tested backup/restore procedure before multiple users or production deployment.
4. Complete and test employee-specific tool implementations, starting with reliable web page retrieval, document/spreadsheet tools, and auditable financial pricing.
5. Build a JUPITER sandbox with network/filesystem/resource limits and per-task Git worktrees; never run model-authored shell code on the host.
6. Ensure protected external actions are gated by approvals when those integrations are introduced; approval records alone currently do not execute or prevent an outside action.
7. Add global spend limits, provider-specific cost rates, alerts, and operational monitoring.
8. Add end-to-end tests for the manual task lifecycle and real-provider smoke tests in a separate, explicitly budgeted environment.

Do not move this local starter into production until those items are completed and independently reviewed.

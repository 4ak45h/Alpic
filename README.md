# ALPIC OS

ALPIC OS is a CEO-controlled workforce operations workspace for ALPIC. It contains a responsive web interface, a local API, task and approval persistence, a company communication log, employee-scoped continuity memory, and an eight-position employee registry (six active employees, SUN and SATURN included, plus reserved EMP 002).

## Run locally

1. Install Python 3.11+ and Node.js 20+.
2. Copy `.env.example` to `.env`; set `CEO_API_TOKEN` to a long random value. Do not put provider secrets in frontend variables.
3. Install backend packages with `python -m pip install -r requirements.txt`.
4. Start the API from the repository root: `python -m uvicorn backend.api:app --reload --port 8000`.
5. Install frontend packages: `npm install`.
6. Start the web app: `npm run dev`, then open `http://localhost:3000` and enter the configured CEO token.

The API creates `data/alpic.db` automatically on first run. Check `/api/health` for database and provider configuration state. API documentation is at `/docs` while the local backend is running.

For a detailed walkthrough of every screen and service, environment setup, task workflows, limits, backups, API routes, and troubleshooting, see [docs/OPERATOR_GUIDE.md](docs/OPERATOR_GUIDE.md).

## What works in this starter

- CEO token gate on protected API operations.
- Create, assign and update persisted tasks; reject assignment to the reserved seat.
- CEO business-objective intake persisted to SUN's queue.
- Explicit task runs from the board/profile when providers are configured; atomic task locks and recoverable error checkpoints prevent duplicate or lost work.
- SUN validates plans before delegating; specialist tasks wait for plan approval.
- MERCURY's Tavily search, source-linked deliverable and search-call logging; no credentials/results means no report is invented.
- Provider-reported input/output/cached tokens, review and revision tasks, and MARS feedback handoff to the original employee's memory.
- SATURN's deterministic operational snapshot without an LLM call.
- CEO approval request form, evidence/consequence review, decision history, and one-time approve, reject and request-changes decisions (approval records do not execute external actions).
- Structured internal messages copied into the recipient's memory namespace.
- Employee-specific memory, bounded task-context construction, source/verification labels and recoverable execution checkpoints.
- EARTH deterministic course-feasibility model from CEO-entered INR inputs, including break-even, unit contribution, acquisition cost and optional scenarios; results are saved as a deliverable and handed to MARS for independent review.
- Audit history and persisted employee registry.
- Responsive command center, employee directory/profile, task board, communication center, approval center, memory search, a resource monitor for recorded usage and task budgets, reports and runtime settings.

Agent execution is not simulated. No live provider run is performed during setup. Set `AI_PROVIDER=openai` with `OPENAI_API_KEY`, or `AI_PROVIDER=gemini` with `GEMINI_API_KEY`; then restart the backend. SUN objectives are queued; open the SUN task in Task Manager and select **Run** to start execution. MERCURY requires Tavily plus a configured AI provider. Missing credentials or provider errors leave a recoverable WAITING task. Execution is synchronous and manually triggered, not an unattended durable worker. Jupiter command execution remains disabled until an isolated sandbox exists.

## Persistence and deployment status

This development milestone uses SQLite so task and memory continuity can be run locally without external services. PostgreSQL is the required production database in the design brief, but the production adapter, migrations, backup/restore automation and pgvector retrieval are pending. The backend currently rejects a PostgreSQL `DATABASE_URL` rather than implying it works. Do not deploy this local starter as a production company system.

CEO auth is a shared bearer token for this local starter, not a production identity/session system. Set a strong token and keep the API bound to localhost. Production authentication, rate limiting, durable queue, isolated code execution, employee instruction editing, company-wide/daily/monthly budgets, sandboxing, Git isolation and deployment approvals are outstanding. Model call duration and provider token metadata are recorded. Cost values are not estimated when the provider does not report them; the resource monitor labels such calls as unpriced. Publishing/spend/deployment tools are not exposed.

## Checks

Run all local checks with `python -m unittest backend.tests.test_proxy_brain backend.tests.test_api backend.tests.test_workflow -v`. Frontend build: `npm run build`. Backend install/start commands are above. Mocked provider workflows are tested; no real-provider smoke test was run because credentials are not configured.

The Stitch HTML/PNG design references were extracted into `.design-reference/` for local design inspection and excluded from Git. They are not executable application code. The supplied official logos are retained under `emp_logo/` and served from `public/assets/employee-logos/`; tests verify the extracted files remain byte-identical to the served originals.

## How ALPIC OS works

ALPIC OS is a local development workspace, not yet an unattended autonomous company. Work is persisted in SQLite and started by the CEO from the UI. Configure provider keys on the backend only; missing providers leave tasks queued or waiting instead of inventing output.

### System architecture

```mermaid
flowchart LR
  CEO[Founder / CEO] --> UI[Next.js workspace]
  UI -->|Bearer token| API[FastAPI]
  API --> AUTH[CEO token check]
  AUTH --> RUNNER[Manual task runner]
  AUTH --> DB[(SQLite: tasks, memory, approvals, audit, usage)]
  RUNNER --> BRAIN[Proxy Brain context + checkpoints]
  RUNNER --> TOOLS[Employee tools]
  TOOLS --> OPENAI[OpenAI, when configured]
  TOOLS --> TAVILY[Tavily, for MERCURY]
  RUNNER --> DB
  DB --> UI
```

### Task and review workflow

```mermaid
flowchart TD
  A[CEO writes objective] --> B[Objective queued for SUN]
  B --> C{CEO starts SUN task}
  C -->|No| Q[Remains assigned in Task Manager]
  C -->|Yes| D[SUN drafts a validated plan]
  D --> E[Specialist tasks created with SUN dependency]
  E --> F[MARS review task created]
  F --> G{CEO starts MARS task}
  G -->|Approved| H[Parent approved; dependent work can be started manually]
  G -->|Revise / reject| I[Revision task or CEO escalation]
  H --> J[Specialist completes saved deliverable]
  J --> K[MARS review task]
  K --> L[CEO inspects deliverable and records decision]
```

SUN, specialists, and MARS do not run in the background. A task card's **Run** action starts one task synchronously. Provider-dependent steps need the selected OpenAI or Gemini provider; MERCURY additionally needs Tavily. The EARTH calculator is local and deterministic. External actions such as publishing or spending are not connected.

## UI design references

These are the Stitch reference screens supplied for ALPIC OS. They document the intended visual direction; they are design references, not screenshots of the currently running application.

### CEO Command Center

![ALPIC OS CEO command interface design](docs/assets/ui-reference/ceo-command.png)

### Command Center

![ALPIC OS command center design](docs/assets/ui-reference/command-center.png)

### Employee Directory

![ALPIC OS employee directory design](docs/assets/ui-reference/employee-directory.png)

### Task Manager

![ALPIC OS task manager design](docs/assets/ui-reference/task-manager.png)

### Approval Center

![ALPIC OS approval center design](docs/assets/ui-reference/approval-center.png)

## Small milestones

| Milestone | Delivered |
| --- | --- |
| 1. Local foundation | Next.js UI, FastAPI, SQLite persistence, CEO bearer-token gate, employee registry, and reserved EMP 002. |
| 2. Workforce workspace | Command Center, employee directory/profile, task board, communication, company memory, and official planetary logos through one reusable avatar component. |
| 3. Traceable task flow | Manual provider-gated runs, SUN plan delegation, MERCURY search, MARS review/revision handoff, checkpoints, and audit history. |
| 4. Business operations | EARTH financial feasibility calculator, resource monitor, approval request/history UI, and safeguards against manually marking unreviewed tasks complete. |
| 5. Production readiness (planned) | Durable worker queue, PostgreSQL migrations, production authentication, budget/pricing controls, and isolated JUPITER sandbox. |

## Operator guide

For the screen-by-screen walkthrough, setup details, employee capabilities, API route reference, task instructions, backup steps, limitations, and troubleshooting, see [docs/OPERATOR_GUIDE.md](docs/OPERATOR_GUIDE.md).

## Repository

GitHub: [4ak45h/Alpic](https://github.com/4ak45h/Alpic)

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

Agent execution is not simulated. No OpenAI or search credentials were present during setup, so no real provider run was performed. SUN objectives are queued; use the Task Manager run control to start explicit execution after configuring credentials. MERCURY requires both Tavily and OpenAI keys. Missing credentials or provider errors leave a recoverable WAITING task. Execution is synchronous and manually triggered, not an unattended durable worker. Jupiter command execution remains disabled until an isolated sandbox exists.

## Persistence and deployment status

This development milestone uses SQLite so task and memory continuity can be run locally without external services. PostgreSQL is the required production database in the design brief, but the production adapter, migrations, backup/restore automation and pgvector retrieval are pending. The backend currently rejects a PostgreSQL `DATABASE_URL` rather than implying it works. Do not deploy this local starter as a production company system.

CEO auth is a shared bearer token for this local starter, not a production identity/session system. Set a strong token and keep the API bound to localhost. Production authentication, rate limiting, durable queue, isolated code execution, employee instruction editing, company-wide/daily/monthly budgets, sandboxing, Git isolation and deployment approvals are outstanding. Model call duration and provider token metadata are recorded. Cost values are not estimated when the provider does not report them; the resource monitor labels such calls as unpriced. Publishing/spend/deployment tools are not exposed.

## Checks

Run all local checks with `python -m unittest backend.tests.test_proxy_brain backend.tests.test_api backend.tests.test_workflow -v`. Frontend build: `npm run build`. Backend install/start commands are above. Mocked provider workflows are tested; no real-provider smoke test was run because credentials are not configured.

The Stitch HTML/PNG design references were extracted into `.design-reference/` for local design inspection and excluded from Git. They are not executable application code. The supplied official logos are retained under `emp_logo/` and served from `public/assets/employee-logos/`; tests verify the extracted files remain byte-identical to the served originals.

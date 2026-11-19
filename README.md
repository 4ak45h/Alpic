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

## What works in this starter

- CEO token gate on protected API operations.
- Create, assign and update persisted tasks; reject assignment to the reserved seat.
- CEO business-objective intake persisted to SUN's queue.
- CEO approval queue with one-time approve, reject and request-changes decisions.
- Structured internal messages copied into the recipient's memory namespace.
- Employee-specific memory, bounded task-context construction, source/verification labels and recoverable execution checkpoints.
- Audit history and persisted employee registry.
- Responsive command center, employee directory/profile, task board, communication center, approval center, memory search, reports and runtime settings.

Agent execution is not simulated. No OpenAI or search credentials were present during setup, and this repository does not yet have a durable worker. SUN objectives are queued and clearly report that execution is pending. Mercury web search, provider-backed employee execution and resource accounting from actual provider usage require the worker/integration milestone. An AI key alone does not enable execution yet.

## Persistence and deployment status

This development milestone uses SQLite so task and memory continuity can be run locally without external services. PostgreSQL is the required production database in the design brief, but the production adapter, migrations, backup/restore automation and pgvector retrieval are pending. The backend currently rejects a PostgreSQL `DATABASE_URL` rather than implying it works. Do not deploy this local starter as a production company system.

CEO auth is a shared bearer token for this local starter, not a production identity/session system. Set a strong token and keep the API bound to localhost. Production authentication, rate limiting, durable queue, isolated code execution, employee instruction editing, full resource budgets, sandboxing, Git isolation and deployment approvals are outstanding. Publishing/spend/deployment tools are not exposed.

## Checks

Run persistence and continuity tests with `python -m unittest backend.tests.test_proxy_brain -v`. Frontend build: `npm run build`. Backend install/start commands are above. No real-provider smoke test is included until credentials and an execution worker are configured.

The Stitch HTML/PNG design references were extracted into `.design-reference/` for local design inspection and excluded from Git. They are not executable application code.

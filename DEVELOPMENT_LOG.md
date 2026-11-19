# Development log

## 2026-11-20 — Initial local implementation

### Implemented

- Inspected the workspace and attached Stitch ZIP; the workspace started empty. Retained the reference screens in `.design-reference/` (ignored by Git).
- Established a Next.js/React/TypeScript UI and Python/FastAPI API configuration.
- Implemented a restrained, responsive ALPIC workspace UI with command center, directory, profile, task board, communication center, approval queue, company memory, reports and integration/settings views.
- Added database-backed tasks, employee assignment notes, messages, approvals, decisions, execution checkpoints, memories, provider usage and audit events.
- Persisted employee registry and instruction versions; added normalized review, revision, tool-execution and knowledge-document tables.
- Added CEO bearer-token checks, a reserved EMP 002 entry and independent employee instruction/policy folders.
- Added proxy-brain context assembly, verification/source labels, append-only memory writes and task completion guard.
- Added unit tests for memory persistence, completed-task guard and checkpoint recovery.

### Verification

- Workspace and UI reference inspected.
- Installed npm and Python dependencies; created a lockfile.
- `npm run build` — passed (Next.js production build and TypeScript check).
- `python -m unittest backend.tests.test_proxy_brain backend.tests.test_api -v` — passed (5 tests).
- `python -m compileall -q backend proxy_brain agents` — passed.
- `npm audit --json` — zero reported vulnerabilities.
- FastAPI test-client checks confirmed CEO authentication, reserved-slot rejection, durable SUN objective queueing, and single-decision approval behavior.
- Provider credentials are absent; no real AI or web search call was made.

### Known gaps

- SQLite local persistence is implemented; production PostgreSQL adapter/migrations/backups are pending.
- Agent tasks queue durably but no execution worker is implemented; the interface states this explicitly.
- No production auth, worker, budgets, provider usage, real Mercury search, independent Mars workflow, sandbox, deployment or external-action integration yet.
- The initial UI is functional for the implemented API slice; settings and analytics are read-only views.

### Next steps

1. Install dependencies where network/package access permits; run unit tests and application build; fix resulting errors.
2. Add PostgreSQL migrations and the durable task worker.
3. Add configured provider/search clients and test safely with mocked integrations before any credential-gated smoke run.

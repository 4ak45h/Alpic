# Development log

## 2026-11-29 — EARTH financial model and official asset integrity

### Implemented

- Added EARTH's deterministic course feasibility calculations for revenue, fixed and variable costs, profit, contribution, break-even, acquisition cost, lead conversion and optional learner scenarios.
- Added a CEO-facing model dialog for assigned EARTH tasks. Submitting creates a saved deliverable and routes a separate review task to MARS.
- Added API workflow checks for successful calculations, employee restrictions, incomplete scenarios and MARS handoff.
- Added SHA-256 regression checks proving `emp_logo/` files remain byte-identical to the logos served by the UI.
- Added a CEO-authenticated resource endpoint and UI for recorded tokens, provider costs, model-call durations, task budget progress and tool outcomes.
- Recorded elapsed provider-call duration alongside usage metadata; costs stay unpriced unless an actual cost value is recorded.

### Boundary

- The model uses only values entered by the CEO. It does not perform market research, predict enrollment, access financial accounts or make a spending decision.
- Existing production gaps remain: PostgreSQL, durable background execution, real-provider verification, production authentication and Jupiter isolation.

### Verification

- `python -m unittest backend.tests.test_proxy_brain backend.tests.test_api backend.tests.test_workflow backend.tests.test_employee_assets -v` — 18 tests passed.
- `npm run build` — passed, including the production TypeScript check.
- `python -m compileall -q backend proxy_brain agents` and `git diff --check` — passed.
- No live OpenAI or Tavily request was made; the local test suite uses mocked integrations.

## 2026-11-29 — Approval request and decision history UI

### Implemented

- Added an approval request form that records the requester, optional task, reason, proposed action, supporting evidence, and consequences.
- Added complete decision history through the approval API and UI.
- Validated active requesters and existing linked tasks; reserved EMP 002 cannot request an approval.
- Corrected audit attribution so a CEO-created approval request is recorded under the authenticated CEO actor.

### Verification boundary

- Backend health reported OpenAI and Tavily as not configured at the time of this check. No provider credentials were read or displayed and no live paid API request was made.
- Approval records document decisions; they do not invoke external actions or gate external services that are not integrated.
- Backend suite — 19 tests passed; production frontend build and Python compilation passed.

## 2026-11-29 — Prevent manual task review bypass

- Restricted manual task status updates to cancellation of queued or blocked work. Only the execution and review runner can mark a task in progress, reviewed, approved, or done.
- Updated task cards to expose cancellation instead of misleading status-advance controls.
- Added API regression coverage for attempts to manually set execution/review states.
- Backend suite — 20 tests passed; production frontend build and Python compilation passed.

## 2026-11-20 — Initial local implementation

### Implemented

- Inspected the workspace and attached Stitch ZIP; the workspace started empty. Retained the reference screens in `.design-reference/` (ignored by Git).
- Established a Next.js/React/TypeScript UI and Python/FastAPI API configuration.
- Implemented a restrained, responsive ALPIC workspace UI with command center, directory, profile, task board, communication center, approval queue, company memory, reports and integration/settings views.
- Added database-backed tasks, employee assignment notes, messages, approvals, decisions, execution checkpoints, memories, provider usage and audit events.
- Persisted employee registry and instruction versions; added normalized review, revision, tool-execution and knowledge-document tables.
- Added CEO bearer-token checks, a reserved EMP 002 entry and independent employee instruction/policy folders.
- Added proxy-brain context assembly, verification/source labels, append-only memory writes and task completion guard.
- Added manual provider-gated task execution: validated SUN delegation, MERCURY search, provider usage capture, deterministic SATURN snapshots and MARS review/revision handoffs.
- Added unit tests for memory persistence, completed-task guard and checkpoint recovery.

### Verification

- Workspace and UI reference inspected.
- Installed npm and Python dependencies; created a lockfile.
- `npm run build` — passed (Next.js production build and TypeScript check).
- `python -m unittest backend.tests.test_proxy_brain backend.tests.test_api backend.tests.test_workflow -v` — passed (11 tests before the last added credential-gating test).
- `python -m compileall -q backend proxy_brain agents` — passed.
- `npm audit --json` — zero reported vulnerabilities.
- FastAPI test-client checks confirmed CEO authentication, reserved-slot rejection, durable SUN objective queueing, and single-decision approval behavior.
- Mocked integration workflow covers Mercury source-linked deliverable → MARS approval; missing credentials/results leave a recoverable WAITING task and do not create a fabricated report.
- Provider credentials are absent; no real AI or web search call was made.

### Known gaps

- SQLite local persistence is implemented; production PostgreSQL adapter/migrations/backups are pending.
- Task execution is synchronous/manual, not a durable background worker; real providers were not configured in this environment.
- PostgreSQL, production authentication, global spend limits, sandboxed Jupiter execution, deployment and external-action integrations remain pending.
- The initial UI is functional for the implemented API slice; settings and analytics are read-only views.

### Next steps

1. Add PostgreSQL migrations and a durable task worker/recovery scheduler.
2. Add richer review verdict and revision history views.
3. Add global budget enforcement and the Jupiter sandbox; run credential-gated smoke checks after configuring providers.

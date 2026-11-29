# ALPIC OS roadmap

## Done in this workspace

- [x] Inspect blank workspace and Stitch reference ZIP; extract the five screen references under `.design-reference/`.
- [x] Establish Next.js/TypeScript and Python/FastAPI project configuration.
- [x] Create independent employee directories and preserve all employee IDs; keep EMP 002 reserved.
- [x] Add relational local schema for task state, dependencies, executions, messages, approvals, memories, decisions, usage and audit events.
- [x] Add CEO token gate and approval decision endpoints.
- [x] Add employee-scoped proxy-brain briefing, append-only memory and checkpoints.
- [x] Add explicit provider-gated execution, Tavily search, provider usage capture, SATURN reports and MARS review/revision handoffs.
- [x] Implement live UI flows for tasks, messages, approvals, memory, directory and analytics.
- [x] Document actual capability boundary and provider configuration requirements.

## Pending milestones

- [x] Install dependencies; compile frontend and exercise API routes in this environment.
- [ ] PostgreSQL adapter, Alembic migrations, backup/restore and deployment health checks.
- [ ] Production CEO identity/session auth, role controls, rate limiting and security review.
- [ ] Durable worker queue with restart recovery and Saturn monitoring (runs are currently synchronous/manual with compare-and-set locks).
- [ ] Company-wide and daily/monthly budgets; provider token use is recorded, cost pricing is not estimated.
- [ ] Mercury page retrieval/date extraction beyond Tavily snippets; live search requires configured credentials.
- [ ] Earth spreadsheet/forecast tools and Jupiter isolated test runner.
- [x] MARS review/revision flow and provider-backed VENUS drafts.
- [x] EARTH course-feasibility model with traceable formulas, validated CEO inputs and MARS review handoff.
- [x] Preserve official employee logo files and verify ID-to-logo mappings plus extracted-original hashes.
- [x] Resource monitor backed by persisted provider usage, model-call duration and active task token budgets; missing price data remains explicitly unpriced.
- [x] CEO approval creation UI and decision history; active requester and linked-task validation.
- [ ] Delegated task dependency/review links and enforceable approval gates for future external operations.
- [ ] Editable instruction/settings storage and production backup operations.
- [x] Mocked-provider workflow validation; credential-gated real integrations remain untested.

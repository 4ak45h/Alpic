# ALPIC OS roadmap

## Done in this workspace

- [x] Inspect blank workspace and Stitch reference ZIP; extract the five screen references under `.design-reference/`.
- [x] Establish Next.js/TypeScript and Python/FastAPI project configuration.
- [x] Create independent employee directories and preserve all employee IDs; keep EMP 002 reserved.
- [x] Add relational local schema for task state, dependencies, executions, messages, approvals, memories, decisions, usage and audit events.
- [x] Add CEO token gate and approval decision endpoints.
- [x] Add employee-scoped proxy-brain briefing, append-only memory and checkpoints.
- [x] Implement live UI flows for tasks, messages, approvals, memory, directory and analytics.
- [x] Document actual capability boundary and provider configuration requirements.

## Pending milestones

- [x] Install dependencies; compile frontend and exercise API routes in this environment.
- [ ] PostgreSQL adapter, Alembic migrations, backup/restore and deployment health checks.
- [ ] Production CEO identity/session auth, role controls, rate limiting and security review.
- [ ] Durable worker queue with idempotency locks, restart recovery and Saturn monitoring.
- [ ] Real OpenAI worker integration with provider-reported token/cost budgets and safe rest states.
- [ ] Mercury search/page retrieval integration, source/date extraction and research evidence workflow.
- [ ] Earth spreadsheet/forecast tools, Mars review/revision engine, Venus content drafts and Jupiter isolated test runner.
- [ ] CEO approval creation UI, decision history UI and delegated task dependencies/review links.
- [ ] Resource monitor, editable instruction/settings storage and production backup operations.
- [ ] End-to-end mocked-provider and credential-gated integration validation.

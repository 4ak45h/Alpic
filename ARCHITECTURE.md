# ALPIC OS architecture

## Request flow

`app/page.tsx` is the client UI. It authenticates API calls with a CEO bearer token held in session storage and loads actual company data from the FastAPI backend. The API validates request shapes with Pydantic and records state changes and audit entries in a database transaction. The employee registry is configuration, not invented execution telemetry.

## Company services

- `backend/api.py`: authenticated CEO/task, explicit run, message, approval, memory and audit endpoints.
- `backend/provider.py`: opt-in OpenAI completions and Tavily search with bounded timeouts.
- `backend/runner.py`: idempotent task starts, task token caps, provider usage capture, SUN delegation, MARS review/revisions, SATURN's deterministic reports and EARTH's locally calculated course feasibility model.
- `backend/database.py`: relational local SQLite schema and transaction boundaries.
- `GET /api/resources`: CEO-authenticated aggregation of actual token usage, recorded costs, completed call duration, active task budgets and tool outcomes.
- `backend/registry.py`: employee identities, colors and departments; EMP 002 is reserved.
- `agents/<employee>/`: separate identity, system instructions, responsibilities, permission policy, entrypoint, tool boundary, memory/log namespace and documentation.
- `proxy_brain/`: bounded task briefing, append-only memory writes and durable execution checkpoints.

## Continuity and trust

Memory rows preserve employee ID, task ID, event type, source, verification state and timestamp. Context retrieval scopes by employee and current task, includes only the most recent relevant events, and refuses to rerun tasks marked DONE or CANCELLED. External data must be treated as untrusted; employee prompts require source/evidence labels and prohibit fabricated tool results. Company decisions are kept append-only in a separate table. Important actions create audit entries.

## Human control

Task and draft operations are available to the CEO. Approval records validate an active employee and optional task reference, retain evidence and consequences, and support one-time decisions plus history. Decisions are audit logged. There are currently no publish, spend, external-send, production-deploy or record-deletion integrations exposed to agents; approval records do not themselves execute or gate an external system.

EARTH's `/api/tasks/{task_id}/earth-analysis` endpoint accepts bounded, validated financial inputs only for EMP 005 tasks. The Python formulas do not fetch external data or invent defaults beyond zero-valued optional cost fields. The report and inputs are persisted and routed to a MARS review task.

## Current boundary

This is a local application slice, not a production-grade multi-agent runtime. Provider execution is synchronous and manually started; durable queue/workers, PostgreSQL migrations, production authentication, rate limits, a code sandbox, company-wide cost limits and real-provider smoke tests remain planned. SQLite is explicitly identified in the API health response and documentation. Do not configure a PostgreSQL URL until the adapter is implemented.

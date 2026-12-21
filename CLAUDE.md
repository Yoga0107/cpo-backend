# CLAUDE.md: CPO Backend

Prompt context for Claude Code. Read fully before modifying code.

## TL;DR

- **Stack**: Python + FastAPI, PostgreSQL + SQLAlchemy + Alembic, Pydantic, pytest, Docker, Vue.js
- **Pattern**: modular monolith now → microservices later (implementation strategy, not target change)
- **Domain-first**: each domain = own folder + interface + own DB schema; no cross-domain imports, joins, or FKs
- **Target modules**: OEE, Productivity, IPMANS. Workforce Attendance is an external app, not a CPO module.
- **Data engineering**: Airflow + Spark (off the request-response path)

## Language Convention

Everything in English: code, APIs, tables, migrations, docs, prompts, comments, commit messages, and user-facing strings.

## Hard Rules (do not violate)

1. **Domain isolation** — business logic, models, repos stay inside their domain folder. Cross-domain communication only via interfaces / DTOs / events.
2. **Schema-per-domain** — one PostgreSQL, separate schema per domain. No cross-schema joins. Store IDs as references, validate via interface.
3. **Extractability** — every domain must be extractable to a standalone service without rewriting logic. Extract only when justified (independent deploy, scale, change isolation).
4. **Auth ≠ RBAC** — two separate modules. Auth = login/session/password/SSO abstraction. RBAC = user→role→permission + enforcement.
5. **Module Review displays, doesn't decide** — it combines Module Registry (status) + RBAC (permission). It stores no permission rules of its own.
6. **Workforce Attendance is external** — owns its own backend/DB, syncs from CPO via REST API (full + incremental, idempotent upsert). Never reads CPO DB directly.
7. **No blocking on open questions** — see "Open Questions" section. Proceed with a reasonable default, mark with `ASSUMPTION:` or `TODO(decision):`, keep it behind an interface or config so it's replaceable.

## Stack & Constraints

**Allowed**: FastAPI, SQLAlchemy, Alembic, Pydantic, pytest, Docker, Vue.js, Nginx/Traefik, Airflow, Spark, Prometheus + Grafana, local auth (SSO-ready).

**Forbidden without explicit approval**: Kubernetes, Kafka, service mesh, or any heavy new library.

## Repo Structure

```
app/
  core/                 # config, db, logging, exceptions, standard response
  domains/
    auth/               # api/, service/, repository/, models/, schemas/, interface.py
    rbac/
    identity/
    module_registry/
    master_data/
    audit/
    oee/  productivity/  ipmans/   # later
  integrations/         # workforce_attendance, etc.
  main.py
migrations/             # Alembic
tests/
```

## Roadmap (sequential, do not skip phases)

1. **Core Foundation** — repo structure, env config, DB + SQLAlchemy, Alembic, API versioning, standard response, logging, exceptions, testing foundation. Audit built alongside.
2. **Authentication** — login, hashing, session, logout, forgot-password request, SSO provider abstraction.
3. **Authorization / RBAC** — user, role, permission, mappings, module-level permission, API enforcement.
4. **Module Registry & Review** — registry, release/deploy status, permission check, module list API.
5. **Microservices Readiness** — service contracts, service-to-service auth, DB ownership, async events if needed, independent deploy pipelines, centralized logging/metrics/tracing.

## Open Questions (notes only — do not block work)

Treat these as context, not gates. Pick a sensible default, mark it, make it replaceable.

- Session strategy: HttpOnly/Secure/SameSite cookie vs token-based.
- Session TTL and "remember me" policy.
- Forgot-password operational flow.
- RBAC permission granularity and format (e.g. `oee.report.read`).
- User/Identity profile: separate service or part of `identity` domain initially.
- Inter-service communication and need for a message broker.
- Criteria and order for microservice extraction.
- Ownership of user/role data and identity integration with external apps.

## Agreed Decisions

- Microservices target, starting from modular monolith.
- CPO Core first; Auth + RBAC as foundation.
- Email/username login, local auth, SSO-ready architecture.
- Module Review shows only released/deployed modules the user has permission for.
- Workforce Attendance is a separate app.
- Airflow + Spark are data-engineering only.

## Code Conventions

- Type hints + Pydantic schemas for all inputs/outputs.
- Every DB change → Alembic migration.
- Every new logic → pytest test.
- Consistent response/error shape; API versioning `/api/v1/...`.
- Passwords: argon2 or bcrypt. Never log secrets, passwords, or tokens.
- Audit important actions via the Audit interface, never write to its table directly.

## Developer Prompt Guide

### Template: feature task

```
Context: CLAUDE.md
Task: implement <feature> in domain <domain>
Requirements:
  - <bullet 1>
  - <bullet 2>
Constraints:
  - follow Hard Rules
  - add migration + tests
  - mark assumptions with ASSUMPTION: or TODO(decision):
Output:
  - list files created/changed
  - tests run
  - assumptions made
  - cross-domain impact
```

### Template: bugfix

```
Context: CLAUDE.md
Bug: <symptom>
Repro: <steps>
Expected: <behavior>
Domain: <domain>
Constraints: minimal diff, add regression test.
```

### Template: refactor

```
Context: CLAUDE.md
Goal: <what to improve>
Scope: <domains/files>
Non-goals: <what not to touch>
Constraints: preserve behavior, add/update tests.
```

### Do's

- Reference files by path, don't dump contents.
- One domain per task when possible.
- Ask before adding new dependencies.
- Keep PRs focused on a single domain/decision.

### Don'ts

- Don't import models/repos across domains.
- Don't join across schemas.
- Don't put authorization only in frontend.
- Don't make Module Review store permission rules.
- Don't add K8s/Kafka/service mesh without approval.
- Don't skip phases in the roadmap.

### Definition of Done

- [ ] Code follows Hard Rules
- [ ] Migration exists for any DB change
- [ ] Tests exist for new logic
- [ ] No secrets in logs or code
- [ ] Audit calls go through the Audit interface
- [ ] Assumptions marked with `ASSUMPTION:` or `TODO(decision):`
- [ ] Report at end: files, tests, assumptions, cross-domain impact

## Reporting (mandatory at end of every task)

1. Files created / changed
2. Tests run + result
3. Assumptions made (with `ASSUMPTION:` tags)
4. Cross-domain impact (if any)
5. Open questions raised (if any)
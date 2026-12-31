# CLAUDE.md: CPO Backend

Prompt context for Claude Code. Read fully before modifying code.

## TL;DR

- **Stack**: Python + FastAPI, PostgreSQL + SQLAlchemy + Alembic, Pydantic, pytest, Docker, Vue.js
- **Pattern**: modular monolith now → microservices later (implementation strategy, not target change)
- **Domain-first**: each domain = own folder + interface + own DB schema; no cross-domain imports, joins, or FKs
- **Target modules**: OEE, Productivity, IPMANS. Workforce Attendance is an external app, not a CPO module.
- **Plant-scoped access**: a user is assigned to one or more plants; module access is granted per user per plant.
- **Data engineering**: Airflow + Spark (off the request-response path)

## Language Convention

Everything in English: code, APIs, tables, migrations, docs, prompts, comments, commit messages, and user-facing strings.

## Hard Rules (do not violate)

1. **Domain isolation** — business logic, models, repos stay inside their domain folder. Cross-domain communication only via interfaces / DTOs / events.
2. **Schema-per-domain** — one PostgreSQL, separate schema per domain. No cross-schema joins. Store IDs as references, validate via interface. Exception: `user_management` is stateless orchestration and owns no schema.
3. **Extractability** — every domain must be extractable to a standalone service without rewriting logic. Extract only when justified (independent deploy, scale, change isolation).
4. **Auth ≠ RBAC** — two separate modules. Auth = login/session/password/SSO abstraction. RBAC = user→role→permission, plant membership, per-plant module access, and enforcement.
5. **Module Review displays, doesn't decide** — it combines Module Registry (status) + Plant (validity) + RBAC (membership and permission). It stores no permission rules of its own.
6. **Workforce Attendance is external** — owns its own backend/DB, syncs from CPO via REST API (full + incremental, idempotent upsert). Never reads CPO DB directly.
7. **No blocking on open questions** — see "Open Questions" section. Proceed with a reasonable default, mark with `ASSUMPTION:` or `TODO(decision):`, keep it behind an interface or config so it's replaceable.
8. **Plant scope is mandatory for module access** — module access is evaluated per plant. A user must be a member of the plant (RBAC) and the plant must be active (Plant domain). Global roles grant system permissions (`rbac.manage`, `user_management.manage`, `module_registry.manage`) and apply inside every plant the user is a member of. Plant grants never apply to a plant the user is not a member of.
9. **Plant owns plants, RBAC owns access** — the Plant domain stores plants only. Membership and per-plant module grants live in RBAC and reference plant IDs without FKs.
10. **User Management orchestrates only** — it composes Identity, Auth, RBAC, Plant and Module Registry through their interfaces. It validates plants and modules before writing and stores no data of its own.
11. **Plant Management is a global module with restricted access** — it is a module in the registry with `scope = global`, so it is listed without a plant. Access is the permission `plant_management.access`, held through the dedicated role `plant-management`. The `admin` role never carries restricted permissions, so being an admin does not grant it. Global modules cannot be granted per plant.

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
    plant/
    module_registry/
    user_management/    # api/, service/, schemas/ (no models, no schema)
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
6. **Plant & User Management** — plant CRUD, user↔plant membership (many-to-many), per-plant module access, plant-scoped Module Review, user management API (create user, list, assign plants and modules).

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
- Plant-scoped roles (a role limited to one plant) vs the current per-plant module grants.
- Plant hierarchy (site → plant → line) and whether grants inherit.
- Effect of deactivating a plant or user on live sessions.
- User deactivation and password reset by an administrator.

## Agreed Decisions

- Microservices target, starting from modular monolith.
- CPO Core first; Auth + RBAC as foundation.
- Email/username login, local auth, SSO-ready architecture.
- Module Review shows only released/deployed modules the user has permission for, within one plant the user belongs to. With `include_upcoming=true` it also lists non-live modules as display-only roadmap cards (`in_development` / `coming_soon`, no entry path, no permission check).
- Workforce Attendance is a separate app.
- Airflow + Spark are data-engineering only.
- A user can belong to more than one plant.
- Module access is assigned per user per plant through User Management.
- Plant is its own domain (`plant` schema); membership and grants live in the `rbac` schema.
- User Management is the single entry point for assigning plants and module access.
- Plant Management API (`plant_management.access`): list with `q` and `status` filters, per-plant `member_count`, detail, and a members list with granted modules. Counts and members come from RBAC and Identity through their interfaces.
- Modules have a scope: `plant` (granted per user per plant) or `global` (granted through global roles). `GET /modules/review` without `plant_id` returns the global modules the user may open; with `plant_id` it adds the plant-scoped ones for that plant.
- Plant Management is shown to users as a module card (entry path `/plants`), not as a menu link. Right now only `yogaputra0107` holds the `plant-management` role; grant or revoke with `python -m app.cli grant-role|revoke-role --username U --role plant-management` and list holders with `role-members`.
- Plants are never hard-deleted. Deactivation hides a plant from its members and from Module Review; existing assignments are kept so reactivation restores access.

## Code Conventions

- Type hints + Pydantic schemas for all inputs/outputs.
- Every DB change → Alembic migration.
- Every new logic → pytest test.
- Consistent response/error shape; API versioning `/api/v1/...`.
- Passwords: argon2 or bcrypt. Never log secrets, passwords, or tokens.
- Audit important actions via the Audit interface, never write to its table directly.
- Endpoints that mutate state commit explicitly before returning.
- Plant-scoped reads and writes always take an explicit `plant_id`; never infer it.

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
- Don't store plant membership or module grants in the Plant domain.
- Don't hard-delete plants; deactivate them.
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

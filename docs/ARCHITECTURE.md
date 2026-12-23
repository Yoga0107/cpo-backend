# CPO Backend: architecture notes (Phase 5: microservices readiness)

## Ownership
| Domain | Schema | Public API | Internal API (`/internal/v1`, service token) | Depends on (via interface) |
|---|---|---|---|---|
| audit | `audit` | none (TODO) | `POST /audit/events` | none |
| identity | `identity` | none (CLI) | users get/lookup/list/create | audit |
| auth | `auth` | `/auth/*` | none (TODO: remote session validation) | identity, audit |
| rbac | `rbac` | `/rbac/*` | permissions (optional `plant_id`), plants, plant-access, access | auth, identity, audit |
| plant | `plant` | `/plants/*` | none | rbac, auth, audit |
| module_registry | `module_registry` | `/modules/*` | none | rbac, plant, auth, audit |
| user_management | none | `/user-management/*` | none | identity, auth, rbac, plant, module_registry, audit |

External: Workforce Attendance pulls `GET /integrations/v1/workforce-attendance/sync/users`
(service `workforce_attendance`; full = omit `updated_since`, incremental = pass it, page with
`after_id`; upsert by `id` on their side). It never touches the CPO DB.

## Service contracts
A domain's contract is its `interface.py` (Protocol + DTOs) plus its `internal_router`.
`get_<domain>()` factories return the in-process implementation, or an HTTP client when
`CPO_REMOTE_<DOMAIN>_URL` is set, so callers do not change when a domain is extracted.
`tests/test_architecture.py` enforces: cross-domain imports only via `interface`, `core` knows no
domain, one schema per domain, no cross-schema foreign keys.

## Service-to-service auth
`X-Service-Token: <service>:<unix_ts>:<hmac_sha256(secret, "service:ts")>`, 60 s window,
secrets per caller in `CPO_SERVICE_SECRETS`, outgoing identity in `CPO_SERVICE_NAME/SECRET`.

## Observability
Logs: JSON to stdout with `request_id` and `trace_id` (collect with the platform's log shipper).
Metrics: `GET /metrics` (Prometheus text, route templates) + Prometheus/Grafana in compose.
Tracing: W3C `traceparent` accepted, propagated on every remote call, returned as `X-Trace-ID`.
Restrict `/metrics` at the reverse proxy.

## Extraction checklist (per domain)
1. Run the same image with `CPO_ENABLED_DOMAINS=<domain>` (see `docker-compose.split.yml`).
2. Point callers at it with `CPO_REMOTE_<DOMAIN>_URL`; register callers in the new service's
   `CPO_SERVICE_SECRETS`.
3. Give it its own DB role (`scripts/db_roles.sql`) and, later, its own database.
4. Split the Alembic chain per domain (TODO(decision)).
5. Replace in-process `get_current_principal` with remote session validation if Auth moves.

## Known limits (deliberate)
- Remote Audit/Identity writes are not atomic with the caller's transaction.
- Events: in-process bus only (`app/core/events.py`); broker is TODO(decision), Kafka needs approval.

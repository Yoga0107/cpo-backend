# CPO Backend

Modular monolith (FastAPI + PostgreSQL), built to be extracted into services. Rules: CLAUDE.md.
Architecture and extraction: docs/ARCHITECTURE.md.

```
cp .env.example .env
docker compose up --build        # api :8000, prometheus :9090, grafana :3000
CPO_NEW_USER_PASSWORD='at-least-12-chars' python -m app.cli create-user \
    --email you@example.com --username you --admin       # first admin
pip install -r requirements-dev.txt && pytest
```
Endpoints (all under `/api/v1`): `/auth/{login,logout,me,password/forgot}`, `/rbac/*`,
`/plants`, `/user-management/*`, `/modules/review?plant_id=` and `/modules`, `/health`, `/health/ready`; `/metrics` at the root.

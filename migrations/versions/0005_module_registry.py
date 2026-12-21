"""module_registry schema: modules (+ seed OEE, Productivity, IPMANS as planned)

Revision ID: 0005
Revises: 0004
"""
import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

_SEED = [
    ("oee", "OEE", "Overall Equipment Effectiveness"),
    ("productivity", "Productivity", "Productivity monitoring"),
    ("ipmans", "IPMANS", "IPMANS module"),
]


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS module_registry")
    op.create_table(
        "modules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(32), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("description", sa.String(512), nullable=True),
        sa.Column("release_status", sa.String(16), nullable=False),
        sa.Column("deploy_status", sa.String(16), nullable=False),
        sa.Column("entry_path", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_modules"),
        sa.UniqueConstraint("key", name="uq_modules_key"),
        sa.CheckConstraint("release_status IN ('planned','in_development','released')",
                           name="ck_modules_release_status_valid"),
        sa.CheckConstraint("deploy_status IN ('not_deployed','deployed')",
                           name="ck_modules_deploy_status_valid"),
        schema="module_registry",
    )
    modules = sa.table(
        "modules",
        sa.column("id", sa.Uuid()), sa.column("key", sa.String()), sa.column("name", sa.String()),
        sa.column("description", sa.String()), sa.column("release_status", sa.String()),
        sa.column("deploy_status", sa.String()), sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        schema="module_registry",
    )
    now = datetime.now(timezone.utc)
    op.bulk_insert(modules, [
        {"id": uuid.uuid4(), "key": k, "name": n, "description": d, "release_status": "planned",
         "deploy_status": "not_deployed", "created_at": now, "updated_at": now}
        for k, n, d in _SEED
    ])


def downgrade() -> None:
    op.drop_table("modules", schema="module_registry")
    op.execute("DROP SCHEMA IF EXISTS module_registry")

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "modules",
        sa.Column("scope", sa.String(8), nullable=False, server_default="plant"),
        schema="module_registry",
    )
    op.alter_column("modules", "scope", server_default=None, schema="module_registry")
    op.create_check_constraint(
        "ck_modules_scope_valid", "modules", "scope IN ('plant','global')", schema="module_registry"
    )

    modules = sa.table(
        "modules",
        sa.column("id", sa.Uuid()), sa.column("key", sa.String()), sa.column("name", sa.String()),
        sa.column("description", sa.String()), sa.column("scope", sa.String()),
        sa.column("release_status", sa.String()), sa.column("deploy_status", sa.String()),
        sa.column("entry_path", sa.String()), sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        schema="module_registry",
    )
    now = datetime.now(timezone.utc)
    op.bulk_insert(modules, [{
        "id": uuid.uuid4(), "key": "plant_management", "name": "Plant Management",
        "description": "Add plants, activate or deactivate them and see who is assigned",
        "scope": "global", "release_status": "released", "deploy_status": "deployed",
        "entry_path": "/plants", "created_at": now, "updated_at": now,
    }])

    op.execute("""
        UPDATE rbac.permissions
           SET code = 'plant_management.access', description = 'Open the Plant Management module'
         WHERE code = 'plant.manage'
           AND NOT EXISTS (SELECT 1 FROM rbac.permissions WHERE code = 'plant_management.access')
    """)
    op.execute("""
        INSERT INTO rbac.roles (id, name, description, is_system)
        SELECT gen_random_uuid(), 'plant-management', 'Access to the Plant Management module', true
         WHERE EXISTS (SELECT 1 FROM rbac.permissions WHERE code = 'plant_management.access')
           AND NOT EXISTS (SELECT 1 FROM rbac.roles WHERE name = 'plant-management')
    """)
    op.execute("""
        INSERT INTO rbac.role_permissions (role_id, permission_id)
        SELECT r.id, p.id FROM rbac.roles r, rbac.permissions p
         WHERE r.name = 'plant-management' AND p.code = 'plant_management.access'
           AND NOT EXISTS (
             SELECT 1 FROM rbac.role_permissions rp WHERE rp.role_id = r.id AND rp.permission_id = p.id)
    """)
    op.execute("""
        DELETE FROM rbac.role_permissions
         WHERE role_id = (SELECT id FROM rbac.roles WHERE name = 'admin')
           AND permission_id = (SELECT id FROM rbac.permissions WHERE code = 'plant_management.access')
    """)


def downgrade() -> None:
    op.execute("""
        INSERT INTO rbac.role_permissions (role_id, permission_id)
        SELECT r.id, p.id FROM rbac.roles r, rbac.permissions p
         WHERE r.name = 'admin' AND p.code = 'plant_management.access'
           AND NOT EXISTS (
             SELECT 1 FROM rbac.role_permissions rp WHERE rp.role_id = r.id AND rp.permission_id = p.id)
    """)
    op.execute("""
        DELETE FROM rbac.role_permissions
         WHERE role_id = (SELECT id FROM rbac.roles WHERE name = 'plant-management')
    """)
    op.execute("DELETE FROM rbac.user_roles WHERE role_id = (SELECT id FROM rbac.roles WHERE name = 'plant-management')")
    op.execute("DELETE FROM rbac.roles WHERE name = 'plant-management'")
    op.execute("UPDATE rbac.permissions SET code = 'plant.manage', description = 'Manage plants' WHERE code = 'plant_management.access'")
    op.execute("DELETE FROM module_registry.modules WHERE key = 'plant_management'")
    op.drop_constraint("ck_modules_scope_valid", "modules", schema="module_registry")
    op.drop_column("modules", "scope", schema="module_registry")

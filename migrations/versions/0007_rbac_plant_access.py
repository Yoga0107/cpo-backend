import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_plants",
        sa.Column("user_id", sa.String(64), nullable=False),
        sa.Column("plant_id", sa.String(64), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "plant_id", name="pk_user_plants"),
        schema="rbac",
    )
    op.create_table(
        "user_plant_modules",
        sa.Column("user_id", sa.String(64), nullable=False),
        sa.Column("plant_id", sa.String(64), nullable=False),
        sa.Column("module_key", sa.String(32), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "plant_id", "module_key", name="pk_user_plant_modules"),
        schema="rbac",
    )


def downgrade() -> None:
    op.drop_table("user_plant_modules", schema="rbac")
    op.drop_table("user_plants", schema="rbac")

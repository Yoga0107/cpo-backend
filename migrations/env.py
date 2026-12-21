from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings

# Register each domain's metadata here as domains are added (migration tooling only,
# not a runtime cross-domain import).
from app.domains.audit.models import Base as AuditBase
from app.domains.auth.models import Base as AuthBase
from app.domains.identity.models import Base as IdentityBase
from app.domains.module_registry.models import Base as ModuleRegistryBase
from app.domains.rbac.models import Base as RbacBase

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

target_metadata = [
    AuditBase.metadata, IdentityBase.metadata, AuthBase.metadata,
    RbacBase.metadata, ModuleRegistryBase.metadata,
]


def run_migrations_offline() -> None:
    context.configure(
        url=get_settings().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        include_schemas=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(get_settings().database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata, include_schemas=True
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

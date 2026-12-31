import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.db import get_db
from app.core.metrics import metrics
from app.domains.audit.models import Base as AuditBase
from app.domains.auth.models import Base as AuthBase
from app.domains.identity.models import Base as IdentityBase
from app.domains.module_registry.models import Base as ModuleRegistryBase
from app.domains.plant.models import Base as PlantBase
from app.domains.rbac.models import Base as RbacBase
from app.main import create_app

BASES = [AuditBase, IdentityBase, AuthBase, RbacBase, PlantBase, ModuleRegistryBase]
SCHEMAS = {b.metadata.schema: None for b in BASES}
SERVICE_SECRETS = {"cpo-test": "s3cret", "workforce_attendance": "wa-secret"}


@pytest.fixture(autouse=True)
def settings_env(monkeypatch):
    monkeypatch.setenv("CPO_SESSION_COOKIE_SECURE", "false")
    monkeypatch.setenv("CPO_SERVICE_NAME", "cpo-test")
    monkeypatch.setenv("CPO_SERVICE_SECRET", "s3cret")
    monkeypatch.setenv("CPO_SERVICE_SECRETS", json.dumps(SERVICE_SECRETS))
    get_settings.cache_clear()
    metrics.reset()
    yield
    get_settings.cache_clear()


@pytest.fixture
def engine():
    eng = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    ).execution_options(schema_translate_map=SCHEMAS)
    for base in BASES:
        base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session


@pytest.fixture
def app(engine):
    application = create_app()
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def _get_db():
        s: Session = factory()
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    application.dependency_overrides[get_db] = _get_db
    return application


@pytest.fixture
def client_factory(app):
    return lambda: TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def client(client_factory):
    return client_factory()


@pytest.fixture
def service_headers():
    from app.core.service_auth import SERVICE_HEADER, sign_service_token

    def make(service="cpo-test", secret="s3cret"):
        return {SERVICE_HEADER: sign_service_token(service, secret)}

    return make


PASSWORD = "correct-horse-battery"


@pytest.fixture
def make_user(db):
    from app.cli import create_user

    def make(username="alice", admin=False, password=PASSWORD, plant_manager=None):
        manager = admin if plant_manager is None else plant_manager
        uid = create_user(db, email=f"{username}@example.com", username=username,
                          password=password, admin=admin or manager,
                          roles=["plant-management"] if manager else None)
        db.commit()
        return uid

    return make


@pytest.fixture
def login(client_factory):
    def do(username, password=PASSWORD, remember_me=False):
        c = client_factory()
        r = c.post("/api/v1/auth/login", json={"identifier": username, "password": password,
                                               "remember_me": remember_me})
        assert r.status_code == 200, r.text
        return c

    return do

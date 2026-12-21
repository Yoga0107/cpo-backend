from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CPO_", extra="ignore")

    app_name: str = "CPO Backend"
    environment: str = "local"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    log_json: bool = True
    database_url: str = "postgresql+psycopg://cpo:cpo@localhost:5432/cpo"

    # --- Auth (Phase 2). ASSUMPTION: opaque server-side session in an HttpOnly cookie.
    session_cookie_name: str = "cpo_session"
    session_cookie_secure: bool = True
    session_cookie_samesite: str = "lax"
    session_ttl_minutes: int = 480
    remember_me_ttl_days: int = 30
    password_reset_ttl_minutes: int = 30
    password_min_length: int = 12
    auth_provider: str = "local"

    # --- Microservices readiness (Phase 5)
    enabled_domains: str = "*"  # comma-separated domain names, "*" = all (+ integrations)
    service_name: str = "cpo"  # caller identity on outgoing service calls
    service_secret: str = ""  # secret used to sign OUTGOING service calls
    service_secrets: dict[str, str] = {}  # INCOMING: caller name -> shared secret
    service_token_ttl_seconds: int = 60
    remote_audit_url: str | None = None  # set => Audit runs as a remote service
    remote_identity_url: str | None = None
    remote_rbac_url: str | None = None
    metrics_enabled: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()

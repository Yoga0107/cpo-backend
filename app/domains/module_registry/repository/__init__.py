from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.module_registry.models import Module


class ModuleRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def add(self, m: Module) -> Module:
        self._s.add(m)
        self._s.flush()
        return m

    def get_by_key(self, key: str) -> Module | None:
        return self._s.scalars(select(Module).where(Module.key == key)).first()

    def list_all(self) -> list[Module]:
        return list(self._s.scalars(select(Module).order_by(Module.key)))

    def list_visible(self) -> list[Module]:
        stmt = select(Module).where(
            Module.release_status == "released", Module.deploy_status == "deployed"
        )
        return list(self._s.scalars(stmt.order_by(Module.key)))

    def list_not_live(self) -> list[Module]:
        stmt = select(Module).where(
            (Module.release_status != "released") | (Module.deploy_status != "deployed")
        )
        return list(self._s.scalars(stmt.order_by(Module.key)))

    def global_keys_in(self, keys: list[str]) -> set[str]:
        return set(self._s.scalars(select(Module.key).where(Module.key.in_(keys), Module.scope == "global")))

    def keys_in(self, keys: list[str]) -> set[str]:
        return set(self._s.scalars(select(Module.key).where(Module.key.in_(keys))))

    def flush(self) -> None:
        self._s.flush()


__all__ = ["ModuleRepository"]

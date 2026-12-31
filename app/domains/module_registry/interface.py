from collections.abc import Iterable
from typing import Protocol

from sqlalchemy.orm import Session

from app.domains.module_registry.service import ModuleRegistryService

__all__ = ["ModuleRegistryInterface", "get_registry"]


class ModuleRegistryInterface(Protocol):
    def existing_keys(self, keys: Iterable[str]) -> set[str]: ...
    def global_keys(self, keys: Iterable[str]) -> set[str]: ...


def get_registry(session: Session) -> ModuleRegistryInterface:
    return ModuleRegistryService(session)

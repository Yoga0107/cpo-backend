"""Async-events readiness. In-process only now; a broker is TODO(decision) and Kafka is forbidden
without approval. Keep publishers/subscribers on this interface so a transport can be swapped."""
import logging
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from typing import Any, Protocol

from app.core.time import utcnow

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Event:
    name: str  # e.g. "module_registry.module_released"
    payload: dict[str, Any] = field(default_factory=dict)
    occurred_at: datetime = field(default_factory=utcnow)


Handler = Callable[[Event], None]


class EventBus(Protocol):
    def publish(self, event: Event) -> None: ...
    def subscribe(self, name: str, handler: Handler) -> None: ...


class InProcessEventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, name: str, handler: Handler) -> None:
        self._handlers[name].append(handler)

    def publish(self, event: Event) -> None:
        for handler in self._handlers.get(event.name, []):
            try:
                handler(event)
            except Exception:  # noqa: BLE001 - one bad subscriber must not break the publisher
                logger.exception("Event handler failed")


@lru_cache
def get_event_bus() -> EventBus:
    return InProcessEventBus()

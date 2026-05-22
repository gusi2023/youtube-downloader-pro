"""Bus de eventos ligero (pub/sub) para desacoplar UI y servicios."""

from __future__ import annotations

import logging
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger(__name__)

Listener = Callable[["Event"], None]


class EventType(str, Enum):
    QUEUE_UPDATED = "queue_updated"
    QUEUE_PROGRESS = "queue_progress"
    PREVIEW_READY = "preview_ready"
    PREVIEW_LOADING = "preview_loading"
    PREVIEW_ERROR = "preview_error"
    THEME_CHANGED = "theme_changed"
    SETTINGS_SAVED = "settings_saved"
    TOAST = "toast"
    DOWNLOAD_LOG = "download_log"
    DEPS_CHECKED = "deps_checked"
    UPDATE_AVAILABLE = "update_available"


@dataclass
class Event:
    type: EventType
    payload: dict[str, Any] = field(default_factory=dict)


class EventBus:
    """Publicador/suscriptor thread-safe."""

    def __init__(self) -> None:
        self._listeners: dict[EventType, list[Listener]] = defaultdict(list)
        self._lock = threading.Lock()

    def subscribe(self, event_type: EventType, listener: Listener) -> None:
        with self._lock:
            if listener not in self._listeners[event_type]:
                self._listeners[event_type].append(listener)

    def unsubscribe(self, event_type: EventType, listener: Listener) -> None:
        with self._lock:
            if listener in self._listeners[event_type]:
                self._listeners[event_type].remove(listener)

    def publish(self, event: Event) -> None:
        with self._lock:
            listeners = list(self._listeners.get(event.type, []))
        for listener in listeners:
            try:
                listener(event)
            except Exception:
                logger.exception("Error en listener de %s", event.type)

    def emit(self, event_type: EventType, **payload: Any) -> None:
        self.publish(Event(type=event_type, payload=payload))

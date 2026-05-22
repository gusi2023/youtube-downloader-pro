"""Historial persistente de descargas."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import MAX_HISTORY_ENTRIES
from app.utils.paths import get_app_data_dir

logger = logging.getLogger(__name__)


@dataclass
class HistoryEntry:
    """Registro de una descarga completada o intentada."""

    url: str
    output_dir: str
    mode: str
    timestamp: str
    items_count: int = 0
    success: bool = True

    @classmethod
    def now(cls, **kwargs: Any) -> HistoryEntry:
        kwargs.setdefault(
            "timestamp",
            datetime.now(timezone.utc).isoformat(),
        )
        return cls(**kwargs)


class DownloadHistory:
    """Almacena y recupera el historial en JSON."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or (get_app_data_dir() / "history.json")
        self._entries: list[HistoryEntry] = []
        self.load()

    def load(self) -> None:
        if not self._path.exists():
            self._entries = []
            return
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            self._entries = [HistoryEntry(**item) for item in data]
        except (json.JSONDecodeError, TypeError, KeyError) as exc:
            logger.warning("Historial corrupto, se reinicia: %s", exc)
            self._entries = []

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        trimmed = self._entries[-MAX_HISTORY_ENTRIES:]
        payload = [asdict(e) for e in trimmed]
        self._path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def add(self, entry: HistoryEntry) -> None:
        self._entries.append(entry)
        if len(self._entries) > MAX_HISTORY_ENTRIES:
            self._entries = self._entries[-MAX_HISTORY_ENTRIES:]
        self.save()

    @property
    def entries(self) -> list[HistoryEntry]:
        return list(reversed(self._entries))

    def clear(self) -> None:
        self._entries = []
        self.save()

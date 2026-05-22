"""Persistencia de configuración con migración segura."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from app.config import DEFAULT_OUTPUT_DIR
from app.domain.dto import SETTINGS_SCHEMA_VERSION, AppSettings
from app.infrastructure.events import EventBus, EventType
from app.utils.paths import get_settings_path, is_portable_mode

logger = logging.getLogger(__name__)


class SettingsService:
    def __init__(self, bus: EventBus, path: Path | None = None) -> None:
        self._path = path or get_settings_path()
        self._bus = bus
        self._settings = AppSettings()
        self.load()

    @property
    def settings(self) -> AppSettings:
        return self._settings

    def load(self) -> AppSettings:
        if not self._path.exists():
            self._settings = self._default_settings()
            self.save()
            return self._settings

        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            self._settings = self._migrate(raw)
        except (json.JSONDecodeError, OSError, TypeError) as exc:
            logger.warning("Settings corruptos, usando defaults: %s", exc)
            self._settings = self._default_settings()
        return self._settings

    def save(self) -> None:
        self._settings.schema_version = SETTINGS_SCHEMA_VERSION
        self._settings.portable_mode = is_portable_mode()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(self._settings.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._bus.emit(EventType.SETTINGS_SAVED, settings=self._settings)

    def update(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            if hasattr(self._settings, key):
                setattr(self._settings, key, value)
        self.save()

    def _default_settings(self) -> AppSettings:
        return AppSettings(output_dir=str(DEFAULT_OUTPUT_DIR))

    def _migrate(self, raw: dict[str, Any]) -> AppSettings:
        version = int(raw.get("schema_version", 1))
        settings = AppSettings.from_dict(raw)

        if version < 2:
            pass  # reservado
        if version < 3 and not settings.output_dir:
            settings.output_dir = str(DEFAULT_OUTPUT_DIR)

        settings.schema_version = SETTINGS_SCHEMA_VERSION
        return settings

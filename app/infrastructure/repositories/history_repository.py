"""Repositorio de historial de descargas."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.infrastructure.database.connection import Database
from app.utils.paths import get_app_data_dir

logger = logging.getLogger(__name__)


@dataclass
class HistoryRecord:
    id: int | None
    url: str
    title: str
    output_dir: str
    mode: str
    items_count: int
    success: bool
    bytes_downloaded: int
    duration_ms: int
    extractor: str
    created_at: str


class HistoryRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def add(
        self,
        url: str,
        output_dir: str,
        mode: str,
        *,
        title: str = "",
        items_count: int = 0,
        success: bool = True,
        bytes_downloaded: int = 0,
        duration_ms: int = 0,
        extractor: str = "",
    ) -> None:
        self._db.execute(
            """
            INSERT INTO download_history (
                url, title, output_dir, mode, items_count, success,
                bytes_downloaded, duration_ms, extractor, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                url,
                title,
                output_dir,
                mode,
                items_count,
                int(success),
                bytes_downloaded,
                duration_ms,
                extractor,
                datetime.now(timezone.utc).isoformat(),
            ),
        )

    def search(self, query: str, limit: int = 50) -> list[HistoryRecord]:
        q = f"%{query}%"
        rows = self._db.fetchall(
            """
            SELECT * FROM download_history
            WHERE url LIKE ? OR title LIKE ?
            ORDER BY created_at DESC LIMIT ?
            """,
            (q, q, limit),
        )
        return [self._row_to_record(r) for r in rows]

    def recent(self, limit: int = 50) -> list[HistoryRecord]:
        rows = self._db.fetchall(
            "SELECT * FROM download_history ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [self._row_to_record(r) for r in rows]

    def migrate_from_json(self) -> int:
        """Importa history.json legado si existe."""
        legacy = get_app_data_dir() / "history.json"
        if not legacy.exists():
            return 0
        try:
            data = json.loads(legacy.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Migración historial fallida: %s", exc)
            return 0

        count = 0
        for item in data:
            try:
                self.add(
                    url=item["url"],
                    output_dir=item["output_dir"],
                    mode=item.get("mode", "MP3"),
                    items_count=item.get("items_count", 0),
                    success=item.get("success", True),
                )
                count += 1
            except (KeyError, TypeError):
                continue

        backup = legacy.with_suffix(".json.bak")
        legacy.rename(backup)
        logger.info("Migrados %d registros de historial JSON", count)
        return count

    @staticmethod
    def _row_to_record(row) -> HistoryRecord:
        return HistoryRecord(
            id=row["id"],
            url=row["url"],
            title=row["title"] or "",
            output_dir=row["output_dir"],
            mode=row["mode"],
            items_count=row["items_count"],
            success=bool(row["success"]),
            bytes_downloaded=row["bytes_downloaded"],
            duration_ms=row["duration_ms"],
            extractor=row["extractor"] or "",
            created_at=row["created_at"],
        )

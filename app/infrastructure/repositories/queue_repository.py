"""Repositorio de cola de descargas."""

from __future__ import annotations

from datetime import datetime, timezone

from app.domain.dto import QueueItemDTO
from app.domain.enums import DownloadMode, QueueStatus
from app.infrastructure.database.connection import Database


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class QueueRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def add(self, item: QueueItemDTO) -> int:
        cur = self._db.execute(
            """
            INSERT INTO queue_items (
                url, title, status, priority, progress, mode, quality, output_dir,
                single_video, embed_thumbnail, retry_count, error_message, extractor,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.url,
                item.title,
                item.status.value,
                item.priority,
                item.progress,
                item.mode.value,
                item.quality,
                item.output_dir,
                int(item.single_video),
                int(item.embed_thumbnail),
                item.retry_count,
                item.error_message,
                item.extractor,
                _now(),
                _now(),
            ),
        )
        return int(cur.lastrowid)

    def update(self, item: QueueItemDTO) -> None:
        if item.id is None:
            return
        self._db.execute(
            """
            UPDATE queue_items SET
                title=?, status=?, priority=?, progress=?, mode=?, quality=?,
                output_dir=?, single_video=?, embed_thumbnail=?, retry_count=?,
                error_message=?, updated_at=?
            WHERE id=?
            """,
            (
                item.title,
                item.status.value,
                item.priority,
                item.progress,
                item.mode.value,
                item.quality,
                item.output_dir,
                int(item.single_video),
                int(item.embed_thumbnail),
                item.retry_count,
                item.error_message,
                _now(),
                item.id,
            ),
        )

    def delete(self, item_id: int) -> None:
        self._db.execute("DELETE FROM queue_items WHERE id=?", (item_id,))

    def get(self, item_id: int) -> QueueItemDTO | None:
        row = self._db.fetchone("SELECT * FROM queue_items WHERE id=?", (item_id,))
        return self._row_to_dto(row) if row else None

    def list_all(self) -> list[QueueItemDTO]:
        rows = self._db.fetchall(
            "SELECT * FROM queue_items ORDER BY priority DESC, id ASC"
        )
        return [self._row_to_dto(r) for r in rows]

    def list_active(self) -> list[QueueItemDTO]:
        rows = self._db.fetchall(
            """
            SELECT * FROM queue_items
            WHERE status IN ('waiting', 'downloading', 'paused')
            ORDER BY priority DESC, id ASC
            """
        )
        return [self._row_to_dto(r) for r in rows]

    def clear_completed(self) -> None:
        self._db.execute(
            "DELETE FROM queue_items WHERE status IN ('completed', 'canceled', 'error')"
        )

    @staticmethod
    def _row_to_dto(row) -> QueueItemDTO:
        return QueueItemDTO(
            id=row["id"],
            url=row["url"],
            title=row["title"] or "",
            status=QueueStatus(row["status"]),
            priority=row["priority"],
            progress=row["progress"],
            mode=DownloadMode(row["mode"]),
            quality=row["quality"],
            output_dir=row["output_dir"],
            single_video=bool(row["single_video"]),
            embed_thumbnail=bool(row["embed_thumbnail"]),
            retry_count=row["retry_count"],
            error_message=row["error_message"] or "",
            extractor=row["extractor"] or "youtube",
        )

"""Estadísticas locales de uso."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone

from app.infrastructure.database.connection import Database


@dataclass
class LocalStats:
    total_downloads: int = 0
    total_bytes: int = 0
    total_seconds_saved: int = 0
    mp3_count: int = 0
    mp4_count: int = 0
    last_download_at: str | None = None


class StatsRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def get(self) -> LocalStats:
        row = self._db.fetchone("SELECT * FROM download_stats WHERE id=1")
        if not row:
            return LocalStats()
        return LocalStats(
            total_downloads=row["total_downloads"],
            total_bytes=row["total_bytes"],
            total_seconds_saved=row["total_seconds_saved"],
            mp3_count=row["mp3_count"],
            mp4_count=row["mp4_count"],
            last_download_at=row["last_download_at"],
        )

    def record_download(
        self,
        mode: str,
        bytes_count: int = 0,
        media_duration_sec: int = 0,
    ) -> None:
        mp3 = 1 if "mp3" in mode.lower() or "audio" in mode.lower() else 0
        mp4 = 1 if not mp3 else 0
        now = datetime.now(timezone.utc).isoformat()
        self._db.execute(
            """
            UPDATE download_stats SET
                total_downloads = total_downloads + 1,
                total_bytes = total_bytes + ?,
                total_seconds_saved = total_seconds_saved + ?,
                mp3_count = mp3_count + ?,
                mp4_count = mp4_count + ?,
                last_download_at = ?
            WHERE id = 1
            """,
            (bytes_count, media_duration_sec, mp3, mp4, now),
        )

    def log_event(self, event_type: str, payload: dict | None = None) -> None:
        self._db.execute(
            "INSERT INTO analytics_events (event_type, payload, created_at) VALUES (?, ?, ?)",
            (event_type, json.dumps(payload or {}), datetime.now(timezone.utc).isoformat()),
        )

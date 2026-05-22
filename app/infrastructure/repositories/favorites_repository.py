"""Repositorio de favoritos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.infrastructure.database.connection import Database


@dataclass
class Favorite:
    id: int | None
    url: str
    title: str
    extractor: str
    created_at: str


class FavoritesRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def add(self, url: str, title: str = "", extractor: str = "") -> None:
        self._db.execute(
            """
            INSERT OR REPLACE INTO favorites (url, title, extractor, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (url, title, extractor, datetime.now(timezone.utc).isoformat()),
        )

    def remove(self, url: str) -> None:
        self._db.execute("DELETE FROM favorites WHERE url=?", (url,))

    def list_all(self) -> list[Favorite]:
        rows = self._db.fetchall("SELECT * FROM favorites ORDER BY created_at DESC")
        return [
            Favorite(
                id=r["id"],
                url=r["url"],
                title=r["title"] or "",
                extractor=r["extractor"] or "",
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def is_favorite(self, url: str) -> bool:
        return self._db.fetchone("SELECT 1 FROM favorites WHERE url=?", (url,)) is not None

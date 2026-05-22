"""Interfaz base para plugins de extractores."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Pattern

from app.domain.dto import PreviewInfo


class SitePlugin(ABC):
    """Contrato que debe cumplir cada plugin de sitio."""

    id: str = "generic"
    display_name: str = "Generic"
    url_patterns: tuple[Pattern[str], ...] = ()

    def matches(self, url: str) -> bool:
        return any(p.search(url) for p in self.url_patterns)

    @abstractmethod
    def build_extract_opts(self, single_video: bool = False) -> dict:
        """Opciones extra de yt-dlp específicas del sitio."""

    def enrich_preview(self, info: dict, url: str) -> PreviewInfo:
        """Construye PreviewInfo desde el dict de yt-dlp."""
        entries = info.get("entries")
        is_playlist = entries is not None and not info.get("noplaylist")
        count = len([e for e in (entries or []) if e]) if is_playlist else 1

        return PreviewInfo(
            url=url,
            title=info.get("title") or info.get("playlist_title") or "",
            channel=info.get("uploader") or info.get("channel") or "",
            duration_seconds=int(info.get("duration") or 0),
            view_count=int(info.get("view_count") or 0),
            thumbnail_url=info.get("thumbnail") or "",
            is_playlist=bool(is_playlist and count > 1),
            playlist_count=count,
            playlist_title=info.get("playlist_title") or "",
            extractor=info.get("extractor_key") or self.id,
            description=(info.get("description") or "")[:300],
        )

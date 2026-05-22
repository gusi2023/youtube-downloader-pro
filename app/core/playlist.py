"""Análisis de playlists y vídeos individuales."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlaylistEntry:
    """Entrada de playlist o vídeo."""

    title: str
    url: str
    index: int = 0


class PlaylistService:
    """Obtiene metadatos de listas sin descargar."""

    @staticmethod
    def fetch_entries(url: str, single_video: bool = False) -> list[PlaylistEntry]:
        """
        Extrae títulos y URLs de una playlist o vídeo.

        Args:
            url: URL de YouTube.
            single_video: Si True, ignora el resto de la playlist.

        Returns:
            Lista de entradas; vacía si falla.
        """
        try:
            import yt_dlp
        except ImportError:
            logger.error("yt-dlp no instalado")
            return []

        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "skip_download": True,
        }
        if single_video:
            opts["noplaylist"] = True

        entries: list[PlaylistEntry] = []

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as exc:
            logger.exception("Error analizando URL: %s", exc)
            return []

        if not info:
            return []

        raw_entries = info.get("entries")
        if raw_entries:
            for idx, item in enumerate(raw_entries, start=1):
                if not item:
                    continue
                title = item.get("title") or f"Pista {idx}"
                entry_url = item.get("url") or item.get("webpage_url") or url
                entries.append(PlaylistEntry(title=title, url=entry_url, index=idx))
        else:
            title = info.get("title") or "Vídeo"
            entry_url = info.get("webpage_url") or url
            entries.append(PlaylistEntry(title=title, url=entry_url, index=1))

        return entries

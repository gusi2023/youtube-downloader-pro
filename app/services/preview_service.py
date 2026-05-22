"""Preview de metadatos y thumbnail vía yt-dlp."""

from __future__ import annotations

import logging
import threading
import urllib.request
from pathlib import Path
from typing import Callable

from app.domain.dto import PreviewInfo
from app.plugins.registry import PluginRegistry
from app.utils.paths import get_thumbnails_dir

logger = logging.getLogger(__name__)


class PreviewService:
    def __init__(self, plugins: PluginRegistry | None = None) -> None:
        self._plugins = plugins or PluginRegistry()
        self._cache: dict[str, PreviewInfo] = {}

    def fetch_async(
        self,
        url: str,
        *,
        single_video: bool = False,
        on_ready: Callable[[PreviewInfo], None],
        on_error: Callable[[str], None],
    ) -> None:
        threading.Thread(
            target=self._fetch,
            args=(url, single_video, on_ready, on_error),
            daemon=True,
            name="PreviewWorker",
        ).start()

    def _fetch(
        self,
        url: str,
        single_video: bool,
        on_ready: Callable[[PreviewInfo], None],
        on_error: Callable[[str], None],
    ) -> None:
        try:
            preview = self.fetch(url, single_video=single_video)
            on_ready(preview)
        except Exception as exc:
            logger.exception("Preview error")
            on_error(str(exc))

    def fetch(self, url: str, *, single_video: bool = False) -> PreviewInfo:
        if url in self._cache:
            return self._cache[url]

        plugin = self._plugins.resolve(url)
        if not plugin:
            raise ValueError("URL no soportada por ningún plugin.")

        import yt_dlp

        opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "extract_flat": False,
            **plugin.build_extract_opts(single_video),
        }

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        if not info:
            raise ValueError("No se pudo extraer información.")

        preview = plugin.enrich_preview(info, url)
        preview.available_qualities = self._extract_qualities(info)
        preview.thumbnail_path = self._download_thumbnail(preview.thumbnail_url, url)
        self._cache[url] = preview
        return preview

    @staticmethod
    def _extract_qualities(info: dict) -> list[str]:
        formats = info.get("formats") or []
        heights = sorted(
            {f.get("height") for f in formats if f.get("height")},
            reverse=True,
        )
        return [f"{h}p" for h in heights[:8] if h]

    def _download_thumbnail(self, thumb_url: str, url: str) -> str:
        if not thumb_url:
            return ""
        dest = get_thumbnails_dir() / f"{abs(hash(url))}.jpg"
        if dest.exists():
            return str(dest)
        try:
            req = urllib.request.Request(
                thumb_url,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                dest.write_bytes(resp.read())
            return str(dest)
        except Exception as exc:
            logger.debug("Thumbnail no descargado: %s", exc)
            return ""

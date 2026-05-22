"""Actualizador de yt-dlp, comprobación de releases y ffmpeg."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import urllib.request
from dataclasses import dataclass
from typing import Callable

from app.config import APP_VERSION
from app.utils.dependencies import DependencyChecker

logger = logging.getLogger(__name__)


@dataclass
class UpdateInfo:
    component: str
    current: str
    latest: str
    update_available: bool
    notes: str = ""


class UpdaterService:
    def __init__(self, deps: DependencyChecker | None = None) -> None:
        self._deps = deps or DependencyChecker()

    def update_yt_dlp(self, on_line: Callable[[str], None] | None = None) -> bool:
        return self._deps.update_yt_dlp(on_line)

    def check_app_update(self, github_repo: str) -> UpdateInfo:
        current = APP_VERSION
        latest = current
        notes = ""
        try:
            url = f"https://api.github.com/repos/{github_repo}/releases/latest"
            req = urllib.request.Request(url, headers={"User-Agent": "YouTubeDownloader"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
            latest = (data.get("tag_name") or current).lstrip("v")
            notes = (data.get("body") or "")[:500]
        except Exception as exc:
            logger.debug("No se pudo comprobar actualización: %s", exc)
        return UpdateInfo(
            component="app",
            current=current,
            latest=latest,
            update_available=self._version_gt(latest, current),
            notes=notes,
        )

    @staticmethod
    def _version_gt(a: str, b: str) -> bool:
        try:
            pa = [int(x) for x in a.split(".")[:3]]
            pb = [int(x) for x in b.split(".")[:3]]
            return pa > pb
        except ValueError:
            return a > b

    def suggest_ffmpeg_update(self) -> str:
        if self._deps.check_ffmpeg().found:
            return "FFmpeg detectado. Actualiza con: winget upgrade ffmpeg"
        return "Instala FFmpeg: winget install ffmpeg"

    def open_releases_page(self, github_repo: str) -> None:
        import webbrowser

        webbrowser.open(f"https://github.com/{github_repo}/releases")

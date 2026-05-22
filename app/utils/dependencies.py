"""Detección automática de ffmpeg y yt-dlp."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DependencyStatus:
    """Estado de una dependencia externa."""

    name: str
    found: bool
    path: Path | None
    version: str | None
    message: str


class DependencyChecker:
    """Localiza ffmpeg y yt-dlp en PATH, WinGet y rutas habituales de Windows."""

    FFMPEG_CANDIDATE_DIRS: tuple[Path, ...] = (
        Path(r"C:\ffmpeg\bin"),
        Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Links",
        Path.home() / "scoop" / "shims",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "ffmpeg" / "bin",
    )

    def __init__(self) -> None:
        self._ffmpeg_dir: Path | None = None
        self._ffmpeg_exe: Path | None = None
        self._yt_dlp_available: bool | None = None

    def check_yt_dlp(self) -> DependencyStatus:
        """Verifica que el módulo yt_dlp esté importable."""
        try:
            import yt_dlp  # noqa: F401

            version = self._get_yt_dlp_version()
            self._yt_dlp_available = True
            return DependencyStatus(
                name="yt-dlp",
                found=True,
                path=Path(sys.executable),
                version=version,
                message=f"yt-dlp {version or 'detectado'}",
            )
        except ImportError:
            self._yt_dlp_available = False
            return DependencyStatus(
                name="yt-dlp",
                found=False,
                path=None,
                version=None,
                message="Instala con: pip install yt-dlp",
            )

    def _get_yt_dlp_version(self) -> str | None:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "yt_dlp", "--version"],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.TimeoutExpired, OSError) as exc:
            logger.debug("No se pudo obtener versión de yt-dlp: %s", exc)
        return None

    def check_ffmpeg(self) -> DependencyStatus:
        """Busca ffmpeg.exe en PATH, modo portable y rutas Windows."""
        from app.utils.paths import get_portable_ffmpeg_dir, is_portable_mode

        if is_portable_mode():
            portable = get_portable_ffmpeg_dir() / "ffmpeg.exe"
            if portable.is_file():
                self._ffmpeg_exe = portable
                self._ffmpeg_dir = portable.parent
                return self._status_ffmpeg(True, portable)

        exe = shutil.which("ffmpeg")
        if exe:
            self._ffmpeg_exe = Path(exe)
            self._ffmpeg_dir = self._ffmpeg_exe.parent
            return self._status_ffmpeg(True, self._ffmpeg_exe)

        for directory in self.FFMPEG_CANDIDATE_DIRS:
            candidate = directory / "ffmpeg.exe"
            if candidate.is_file():
                self._ffmpeg_exe = candidate
                self._ffmpeg_dir = directory
                return self._status_ffmpeg(True, candidate)

        return self._status_ffmpeg(
            False,
            None,
            "FFmpeg no encontrado. Instálalo (winget install ffmpeg) y reinicia.",
        )

    @staticmethod
    def _status_ffmpeg(found: bool, path: Path | None, message: str | None = None) -> DependencyStatus:
        return DependencyStatus(
            name="ffmpeg",
            found=found,
            path=path,
            version=None,
            message=message or (f"FFmpeg: {path}" if path else "FFmpeg no encontrado"),
        )

    @property
    def ffmpeg_location(self) -> str | None:
        """Directorio de ffmpeg para opciones de yt-dlp."""
        if self._ffmpeg_dir is None:
            self.check_ffmpeg()
        return str(self._ffmpeg_dir) if self._ffmpeg_dir else None

    def update_yt_dlp(self, on_line: Callable[[str], None] | None = None) -> bool:
        """
        Actualiza yt-dlp con pip.

        Returns:
            True si la actualización terminó correctamente.
        """
        try:
            proc = subprocess.Popen(
                [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            if proc.stdout:
                for line in proc.stdout:
                    if on_line:
                        on_line(line.rstrip())
            return proc.wait() == 0
        except OSError as exc:
            logger.error("Error actualizando yt-dlp: %s", exc)
            if on_line:
                on_line(f"Error: {exc}")
            return False

    def check_all(self) -> list[DependencyStatus]:
        """Ejecuta todas las comprobaciones."""
        return [self.check_yt_dlp(), self.check_ffmpeg()]

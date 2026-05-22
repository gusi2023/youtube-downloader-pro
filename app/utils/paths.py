"""Rutas: desarrollo, PyInstaller, portable y Windows."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_portable_cache: bool | None = None


def is_portable_mode() -> bool:
    """True si existe portable.flag o se pasó --portable."""
    global _portable_cache
    if _portable_cache is not None:
        return _portable_cache

    if "--portable" in sys.argv:
        _portable_cache = True
        return True

    root = get_executable_dir()
    _portable_cache = (root / "portable.flag").exists() or (root / "portable").is_dir()
    return _portable_cache


def get_executable_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def get_bundle_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return get_executable_dir()


def get_app_data_dir() -> Path:
    """AppData o carpeta local en modo portable."""
    if is_portable_mode():
        data = get_executable_dir() / "data"
    elif sys.platform == "win32":
        data = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "YouTubeDownloader"
    else:
        data = Path.home() / ".local" / "share" / "YouTubeDownloader"

    data.mkdir(parents=True, exist_ok=True)
    return data


def get_settings_path() -> Path:
    return get_app_data_dir() / "settings.json"


def get_database_path() -> Path:
    return get_app_data_dir() / "app.db"


def get_portable_ffmpeg_dir() -> Path:
    return get_executable_dir() / "ffmpeg"


def get_cache_dir() -> Path:
    cache = get_app_data_dir() / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    return cache


def get_thumbnails_dir() -> Path:
    thumbs = get_cache_dir() / "thumbnails"
    thumbs.mkdir(parents=True, exist_ok=True)
    return thumbs


def resource_path(relative: str) -> Path:
    return get_bundle_dir() / relative

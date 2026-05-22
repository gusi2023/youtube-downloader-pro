"""Validación de URLs mediante plugins."""

from __future__ import annotations

from urllib.parse import urlparse, urlunparse

from app.plugins.registry import PluginRegistry

_registry = PluginRegistry()


def is_valid_url(url: str) -> bool:
    url = url.strip()
    if not url:
        return False
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return _registry.is_supported(url)


def is_valid_youtube_url(url: str) -> bool:
    """Compatibilidad con código legado."""
    from app.plugins.youtube import YouTubePlugin

    url = url.strip()
    return YouTubePlugin().matches(url if "://" in url else f"https://{url}")


def normalize_url(url: str) -> str:
    url = url.strip()
    if not url:
        return url
    parsed = urlparse(url if "://" in url else f"https://{url}")
    return urlunparse(parsed)

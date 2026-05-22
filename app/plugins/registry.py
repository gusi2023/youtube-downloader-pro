"""Registro y carga dinámica de plugins."""

from __future__ import annotations

from app.plugins.base import SitePlugin
from app.plugins.soundcloud import SoundCloudPlugin
from app.plugins.tiktok import TikTokPlugin
from app.plugins.youtube import YouTubePlugin

# Plugins adicionales (mismos patrones, yt-dlp soporta extractores nativos)
import re



def _make_plugin(pid: str, name: str, pattern: str) -> SitePlugin:
    class _P(SitePlugin):
        id = pid
        display_name = name
        url_patterns = (re.compile(pattern, re.I),)

        def build_extract_opts(self, single_video: bool = False) -> dict:
            return {"noplaylist": True} if single_video else {}

    return _P()


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: list[SitePlugin] = [
            YouTubePlugin(),
            SoundCloudPlugin(),
            TikTokPlugin(),
            _make_plugin("twitch", "Twitch", r"https?://(?:www\.)?twitch\.tv/"),
            _make_plugin("facebook", "Facebook", r"https?://(?:www\.)?facebook\.com/"),
            _make_plugin("instagram", "Instagram", r"https?://(?:www\.)?instagram\.com/"),
            _make_plugin("twitter", "Twitter/X", r"https?://(?:www\.)?(?:twitter|x)\.com/"),
            _make_plugin("spotify", "Spotify", r"https?://open\.spotify\.com/"),
        ]

    @property
    def all(self) -> list[SitePlugin]:
        return list(self._plugins)

    def resolve(self, url: str) -> SitePlugin | None:
        for plugin in self._plugins:
            if plugin.matches(url):
                return plugin
        return None

    def is_supported(self, url: str) -> bool:
        return self.resolve(url) is not None

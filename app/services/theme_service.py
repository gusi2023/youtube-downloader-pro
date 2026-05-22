"""Temas visuales dinámicos."""

from __future__ import annotations

from app.domain.enums import ThemeId
from app.infrastructure.events import EventBus, EventType

THEMES: dict[str, dict[str, str]] = {
    ThemeId.DARK.value: {
        "bg": "#1a1a2e",
        "surface": "#16213e",
        "accent": "#0f3460",
        "primary": "#e94560",
        "success": "#2ecc71",
        "warning": "#f39c12",
        "error": "#e74c3c",
        "text": "#eaeaea",
        "text_muted": "#95a5a6",
        "console_bg": "#0d1117",
        "console_fg": "#c9d1d9",
        "sidebar": "#12122a",
    },
    ThemeId.LIGHT.value: {
        "bg": "#f0f2f5",
        "surface": "#ffffff",
        "accent": "#d0d7de",
        "primary": "#0969da",
        "success": "#1a7f37",
        "warning": "#bf8700",
        "error": "#cf222e",
        "text": "#1f2328",
        "text_muted": "#656d76",
        "console_bg": "#f6f8fa",
        "console_fg": "#24292f",
        "sidebar": "#e7ecf3",
    },
    ThemeId.CYBERPUNK.value: {
        "bg": "#0a0a12",
        "surface": "#14142a",
        "accent": "#2d1b69",
        "primary": "#ff00ff",
        "success": "#00ff9f",
        "warning": "#ffe600",
        "error": "#ff0055",
        "text": "#e0e0ff",
        "text_muted": "#8888cc",
        "console_bg": "#050510",
        "console_fg": "#00ffcc",
        "sidebar": "#0f0f20",
    },
    ThemeId.ANIME.value: {
        "bg": "#fff5f7",
        "surface": "#ffe4ec",
        "accent": "#ffc2d4",
        "primary": "#ff6b9d",
        "success": "#7bd88f",
        "warning": "#ffb347",
        "error": "#ff4757",
        "text": "#4a1942",
        "text_muted": "#9b5b8c",
        "console_bg": "#fff0f5",
        "console_fg": "#4a1942",
        "sidebar": "#ffd6e0",
    },
    ThemeId.NEON.value: {
        "bg": "#050505",
        "surface": "#111111",
        "accent": "#1a1a1a",
        "primary": "#39ff14",
        "success": "#00ffff",
        "warning": "#ffff00",
        "error": "#ff3131",
        "text": "#eeeeee",
        "text_muted": "#888888",
        "console_bg": "#000000",
        "console_fg": "#39ff14",
        "sidebar": "#0a0a0a",
    },
}


class ThemeService:
    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._current = ThemeId.DARK.value

    @property
    def colors(self) -> dict[str, str]:
        return THEMES.get(self._current, THEMES[ThemeId.DARK.value])

    @property
    def theme_id(self) -> str:
        return self._current

    def apply(self, theme_id: str) -> dict[str, str]:
        if theme_id in THEMES:
            self._current = theme_id
        self._bus.emit(EventType.THEME_CHANGED, theme=theme_id, colors=self.colors)
        return self.colors

    def list_themes(self) -> list[str]:
        return list(THEMES.keys())

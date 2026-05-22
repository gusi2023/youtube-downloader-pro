"""Constantes, tema visual y rutas por defecto."""

from __future__ import annotations

from pathlib import Path

APP_NAME = "YouTube Downloader"
APP_VERSION = "3.0.0"
AUTHOR = "GUS"

# Tema oscuro (CustomTkinter)
THEME_MODE = "dark"
COLOR_THEME = "blue"

# Colores personalizados
COLORS = {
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
}

# Descarga por defecto (misma carpeta que el script original)
DEFAULT_OUTPUT_DIR = Path.home() / "Desktop" / "audio"

# Calidades de video disponibles
VIDEO_QUALITIES: dict[str, str] = {
    "Mejor disponible": "bestvideo+bestaudio/best",
    "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
    "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]",
    "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]",
    "360p": "best[height<=360]",
}

# Calidades de audio
AUDIO_QUALITIES: dict[str, str] = {
    "Mejor audio": "bestaudio/best",
    "192 kbps (aprox.)": "bestaudio[abr<=192]/bestaudio",
    "128 kbps (aprox.)": "bestaudio[abr<=128]/bestaudio",
}

# URLs válidas de YouTube
YOUTUBE_URL_PATTERNS = (
    r"^https?://(?:www\.)?youtube\.com/",
    r"^https?://(?:www\.)?youtu\.be/",
    r"^https?://music\.youtube\.com/",
)

# Separador interno para parseo de playlist (legado)
PLAYLIST_FIELD_SEP = "¡¡¡"

# Historial máximo de entradas
MAX_HISTORY_ENTRIES = 100

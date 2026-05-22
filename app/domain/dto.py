"""DTOs tipados para configuración, cola y preview."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from app.domain.enums import DownloadMode, QueueExecutionMode, QueueStatus, ThemeId

SETTINGS_SCHEMA_VERSION = 3


@dataclass
class AppSettings:
    """Configuración persistente del usuario."""

    schema_version: int = SETTINGS_SCHEMA_VERSION
    output_dir: str = ""
    theme: str = ThemeId.DARK.value
    format_mode: str = "MP3 (audio)"
    quality: str = "Mejor audio"
    playlist_scope: str = "Playlist completa"
    embed_thumbnail: bool = True
    last_url: str = ""
    window_width: int = 1100
    window_height: int = 780
    window_x: int | None = None
    window_y: int | None = None
    compact_mode: bool = False
    queue_parallel: bool = False
    max_parallel_downloads: int = 2
    max_retries: int = 3
    concurrent_fragments: int = 4
    auto_clipboard_url: bool = True
    auto_update_ytdlp: bool = False
    portable_mode: bool = False
    check_app_updates: bool = True
    github_repo: str = "gus/youtube-downloader"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AppSettings:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)


@dataclass
class PreviewInfo:
    """Metadatos de preview antes de descargar."""

    url: str
    title: str = ""
    channel: str = ""
    duration_seconds: int = 0
    view_count: int = 0
    thumbnail_url: str = ""
    thumbnail_path: str = ""
    is_playlist: bool = False
    playlist_count: int = 0
    playlist_title: str = ""
    extractor: str = ""
    available_qualities: list[str] = field(default_factory=list)
    description: str = ""

    @property
    def duration_display(self) -> str:
        if self.duration_seconds <= 0:
            return "—"
        m, s = divmod(self.duration_seconds, 60)
        h, m = divmod(m, 60)
        if h:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"

    @property
    def views_display(self) -> str:
        if self.view_count <= 0:
            return "—"
        if self.view_count >= 1_000_000:
            return f"{self.view_count / 1_000_000:.1f}M"
        if self.view_count >= 1_000:
            return f"{self.view_count / 1_000:.1f}K"
        return str(self.view_count)


@dataclass
class QueueItemDTO:
    """Elemento de la cola de descargas."""

    id: int | None
    url: str
    title: str = ""
    status: QueueStatus = QueueStatus.WAITING
    priority: int = 0
    progress: float = 0.0
    mode: DownloadMode = DownloadMode.AUDIO_MP3
    quality: str = "Mejor audio"
    output_dir: str = ""
    single_video: bool = False
    embed_thumbnail: bool = True
    retry_count: int = 0
    error_message: str = ""
    extractor: str = "youtube"

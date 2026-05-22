"""Enumeraciones del dominio."""

from __future__ import annotations

from enum import Enum


class DownloadMode(str, Enum):
    AUDIO_MP3 = "audio_mp3"
    VIDEO_MP4 = "video_mp4"


class QueueStatus(str, Enum):
    WAITING = "waiting"
    DOWNLOADING = "downloading"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELED = "canceled"


class ThemeId(str, Enum):
    DARK = "dark"
    LIGHT = "light"
    CYBERPUNK = "cyberpunk"
    ANIME = "anime"
    NEON = "neon"


class QueueExecutionMode(str, Enum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"

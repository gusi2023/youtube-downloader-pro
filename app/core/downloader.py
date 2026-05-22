"""Motor de descarga optimizado con API yt-dlp."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from app.config import AUDIO_QUALITIES, VIDEO_QUALITIES
from app.domain.enums import DownloadMode
from app.plugins.registry import PluginRegistry
from app.utils.dependencies import DependencyChecker

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float, str], None]
LogCallback = Callable[[str, bool], None]


@dataclass
class DownloadOptions:
    url: str
    output_dir: Path
    mode: DownloadMode = DownloadMode.AUDIO_MP3
    quality_label: str = "Mejor audio"
    embed_thumbnail: bool = True
    single_video: bool = False
    ffmpeg_location: str | None = None
    concurrent_fragments: int = 4
    plugin_id: str = "youtube"


@dataclass
class DownloadResult:
    success: bool
    downloaded_count: int
    total_count: int
    output_dir: Path
    message: str = ""


class DownloadController:
    def __init__(
        self,
        deps: DependencyChecker | None = None,
        on_progress: ProgressCallback | None = None,
        on_log: LogCallback | None = None,
        plugins: PluginRegistry | None = None,
    ) -> None:
        self._deps = deps or DependencyChecker()
        self._plugins = plugins or PluginRegistry()
        self._on_progress = on_progress
        self._on_log = on_log
        self._cancel = threading.Event()
        self._pause = threading.Event()
        self._worker: threading.Thread | None = None
        self._lock = threading.Lock()
        self._downloaded = 0
        self._total = 0

    @property
    def is_running(self) -> bool:
        return self._worker is not None and self._worker.is_alive()

    @property
    def is_paused(self) -> bool:
        return self._pause.is_set()

    def request_cancel(self) -> None:
        self._cancel.set()
        self._log("Cancelación solicitada…")

    def pause(self) -> None:
        self._pause.set()
        self._log("Pausa activada (entre pistas).")

    def resume(self) -> None:
        self._pause.clear()
        self._log("Reanudando descarga…")

    def start(
        self,
        options: DownloadOptions,
        on_complete: Callable[[DownloadResult], None],
    ) -> None:
        with self._lock:
            if self.is_running:
                self._log("Ya hay una descarga en curso.", error=True)
                return
            self._cancel.clear()
            self._pause.clear()
            self._downloaded = 0
            self._total = 0
            self._worker = threading.Thread(
                target=self._run_download,
                args=(options, on_complete),
                daemon=True,
                name="DownloadWorker",
            )
            self._worker.start()

    def _run_download(
        self,
        options: DownloadOptions,
        on_complete: Callable[[DownloadResult], None],
    ) -> None:
        result = DownloadResult(False, 0, 0, options.output_dir)
        try:
            result = self._execute(options)
        except Exception as exc:
            logger.exception("Error en descarga")
            self._log(f"Error inesperado: {exc}", error=True)
            result.message = str(exc)
        finally:
            on_complete(result)

    def _execute(self, options: DownloadOptions) -> DownloadResult:
        import yt_dlp
        from yt_dlp.utils import DownloadCancelled

        if not self._deps.check_yt_dlp().found:
            raise RuntimeError("yt-dlp no instalado.")

        if options.mode == DownloadMode.AUDIO_MP3 and not self._deps.check_ffmpeg().found:
            raise RuntimeError("FFmpeg es obligatorio para MP3.")

        options.output_dir.mkdir(parents=True, exist_ok=True)

        from app.core.playlist import PlaylistService

        entries = PlaylistService.fetch_entries(options.url, single_video=options.single_video)
        self._total = max(len(entries), 1)
        self._downloaded = 0
        self._log(f"Analizando… {self._total} elemento(s).")
        self._write_manifest_headers(options.output_dir, self._total)

        ydl_opts = self._build_ydl_opts(options)

        def progress_hook(data: dict[str, Any]) -> None:
            if self._cancel.is_set():
                raise DownloadCancelled("Cancelada por el usuario")
            status = data.get("status")
            if status == "downloading":
                total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
                downloaded = data.get("downloaded_bytes") or 0
                if total:
                    pct = (downloaded / total) * 100
                    title = data.get("info_dict", {}).get("title", "")
                    self._emit_progress(pct, f"Descargando: {title[:60]}")
            elif status == "finished":
                self._downloaded += 1
                filename = data.get("filename", "")
                title = Path(filename).stem if filename else "archivo"
                overall = (self._downloaded / self._total) * 100
                self._emit_progress(overall, f"OK {self._downloaded}/{self._total}: {title}")
                self._append_success_log(options.output_dir, self._downloaded, title)
                self._wait_if_paused()

        ydl_opts["progress_hooks"] = [progress_hook]

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([options.url])
        except DownloadCancelled:
            self._log("Descarga cancelada.", error=True)
            return DownloadResult(False, self._downloaded, self._total, options.output_dir, "Cancelada por el usuario")
        except yt_dlp.utils.DownloadError as exc:
            self._log(f"Error: {exc}", error=True)
            self._append_error_log(options.output_dir, str(exc))
            return DownloadResult(self._downloaded > 0, self._downloaded, self._total, options.output_dir, str(exc))

        self._log("Proceso finalizado.")
        self._emit_progress(100.0, "Completado")
        return DownloadResult(True, self._downloaded or self._total, self._total, options.output_dir, "OK")

    def _build_ydl_opts(self, options: DownloadOptions) -> dict[str, Any]:
        plugin = self._plugins.resolve(options.url)
        plugin_opts = plugin.build_extract_opts(options.single_video) if plugin else {}

        opts: dict[str, Any] = {
            "outtmpl": str(options.output_dir / "%(title)s.%(ext)s"),
            "ignoreerrors": True,
            "quiet": True,
            "noprogress": True,
            "windows_filenames": True,
            "restrict_filenames": True,
            "concurrent_fragment_downloads": max(1, options.concurrent_fragments),
            "socket_timeout": 30,
            "retries": 3,
            "fragment_retries": 3,
            "continuedl": True,
            **plugin_opts,
        }

        ffmpeg_loc = options.ffmpeg_location or self._deps.ffmpeg_location
        if ffmpeg_loc:
            opts["ffmpeg_location"] = ffmpeg_loc

        if options.mode == DownloadMode.AUDIO_MP3:
            format_sel = AUDIO_QUALITIES.get(options.quality_label, AUDIO_QUALITIES["Mejor audio"])
            postprocessors: list[dict[str, Any]] = [
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"},
            ]
            if options.embed_thumbnail:
                postprocessors.append({"key": "EmbedThumbnail"})
                opts["writethumbnail"] = True
            opts["format"] = format_sel
            opts["postprocessors"] = postprocessors
        else:
            opts["format"] = VIDEO_QUALITIES.get(options.quality_label, VIDEO_QUALITIES["Mejor disponible"])
            opts["merge_output_format"] = "mp4"

        return opts

    def _wait_if_paused(self) -> None:
        while self._pause.is_set() and not self._cancel.is_set():
            threading.Event().wait(0.3)

    def _write_manifest_headers(self, output_dir: Path, total: int) -> None:
        header = f"Total de elementos: {total}\n\n"
        (output_dir / "canciones_descargadas.txt").write_text(header, encoding="utf-8")
        (output_dir / "canciones_no_descargadas.txt").write_text(header, encoding="utf-8")

    def _append_success_log(self, output_dir: Path, index: int, title: str) -> None:
        with (output_dir / "canciones_descargadas.txt").open("a", encoding="utf-8") as f:
            f.write(f"{index}. {title}\n")

    def _append_error_log(self, output_dir: Path, message: str) -> None:
        with (output_dir / "canciones_no_descargadas.txt").open("a", encoding="utf-8") as f:
            f.write(f"{message}\n")

    def _emit_progress(self, value: float, message: str) -> None:
        if self._on_progress:
            self._on_progress(min(value, 100.0), message)

    def _log(self, message: str, error: bool = False) -> None:
        logger.log(logging.ERROR if error else logging.INFO, message)
        if self._on_log:
            self._on_log(message, error)

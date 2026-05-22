"""Gestor de cola profesional con reintentos y modo paralelo."""

from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor, Future
from pathlib import Path
from typing import Callable

from app.core.downloader import DownloadController, DownloadOptions, DownloadResult
from app.domain.dto import AppSettings, QueueItemDTO
from app.domain.enums import DownloadMode, QueueStatus
from app.infrastructure.events import EventBus, EventType
from app.infrastructure.repositories.history_repository import HistoryRepository
from app.infrastructure.repositories.queue_repository import QueueRepository
from app.infrastructure.repositories.stats_repository import StatsRepository
from app.plugins.registry import PluginRegistry
from app.utils.dependencies import DependencyChecker

logger = logging.getLogger(__name__)


class QueueManager:
    """Orquesta la cola persistente y las descargas."""

    def __init__(
        self,
        queue_repo: QueueRepository,
        history_repo: HistoryRepository,
        stats_repo: StatsRepository,
        bus: EventBus,
        deps: DependencyChecker,
        plugins: PluginRegistry,
        get_settings: Callable[[], AppSettings],
    ) -> None:
        self._queue = queue_repo
        self._history = history_repo
        self._stats = stats_repo
        self._bus = bus
        self._deps = deps
        self._plugins = plugins
        self._get_settings = get_settings
        self._lock = threading.Lock()
        self._worker: threading.Thread | None = None
        self._stop = threading.Event()
        self._pause_all = threading.Event()
        self._active_controllers: dict[int, DownloadController] = {}
        self._executor: ThreadPoolExecutor | None = None

    @property
    def items(self) -> list[QueueItemDTO]:
        return self._queue.list_all()

    def enqueue(self, item: QueueItemDTO) -> int:
        plugin = self._plugins.resolve(item.url)
        if plugin:
            item.extractor = plugin.id
        item_id = self._queue.add(item)
        self._notify_queue()
        self._ensure_worker()
        return item_id

    def enqueue_url(
        self,
        url: str,
        *,
        title: str = "",
        output_dir: str | None = None,
        mode: DownloadMode = DownloadMode.AUDIO_MP3,
        quality: str = "Mejor audio",
        single_video: bool = False,
        embed_thumbnail: bool = True,
        priority: int = 0,
    ) -> int:
        settings = self._get_settings()
        item = QueueItemDTO(
            id=None,
            url=url,
            title=title,
            output_dir=output_dir or settings.output_dir,
            mode=mode,
            quality=quality,
            single_video=single_video,
            embed_thumbnail=embed_thumbnail,
            priority=priority,
        )
        return self.enqueue(item)

    def remove(self, item_id: int) -> None:
        ctrl = self._active_controllers.get(item_id)
        if ctrl:
            ctrl.request_cancel()
        self._queue.delete(item_id)
        self._notify_queue()

    def reorder(self, item_id: int, direction: int) -> None:
        """direction: -1 subir, +1 bajar prioridad."""
        items = self._queue.list_all()
        ids = [i.id for i in items if i.id is not None]
        if item_id not in ids:
            return
        idx = ids.index(item_id)
        swap_idx = idx + direction
        if swap_idx < 0 or swap_idx >= len(ids):
            return
        a = self._queue.get(item_id)
        b = self._queue.get(ids[swap_idx])
        if a and b:
            a.priority, b.priority = b.priority, a.priority
            self._queue.update(a)
            self._queue.update(b)
            self._notify_queue()

    def pause_all(self) -> None:
        self._pause_all.set()
        for ctrl in self._active_controllers.values():
            ctrl.pause()

    def resume_all(self) -> None:
        self._pause_all.clear()
        for ctrl in self._active_controllers.values():
            ctrl.resume()

    def cancel_all(self) -> None:
        self._stop.set()
        for ctrl in self._active_controllers.values():
            ctrl.request_cancel()

    def clear_finished(self) -> None:
        self._queue.clear_completed()
        self._notify_queue()

    def _ensure_worker(self) -> None:
        with self._lock:
            if self._worker and self._worker.is_alive():
                return
            self._stop.clear()
            self._worker = threading.Thread(target=self._process_loop, daemon=True, name="QueueProcessor")
            self._worker.start()

    def _process_loop(self) -> None:
        settings = self._get_settings()
        max_parallel = settings.max_parallel_downloads if settings.queue_parallel else 1

        while not self._stop.is_set():
            if self._pause_all.is_set():
                time.sleep(0.4)
                continue

            pending = [
                i for i in self._queue.list_all()
                if i.status == QueueStatus.WAITING and i.id is not None
            ]
            if not pending:
                time.sleep(0.5)
                continue

            if max_parallel > 1:
                with ThreadPoolExecutor(max_workers=max_parallel) as pool:
                    futures: list[Future] = []
                    for item in pending[:max_parallel]:
                        futures.append(pool.submit(self._process_item, item))
                    for f in futures:
                        try:
                            f.result()
                        except Exception:
                            logger.exception("Error en cola paralela")
            else:
                self._process_item(pending[0])

    def _process_item(self, item: QueueItemDTO) -> None:
        if item.id is None:
            return

        settings = self._get_settings()
        item.status = QueueStatus.DOWNLOADING
        self._queue.update(item)
        self._notify_queue()

        def on_progress(pct: float, msg: str) -> None:
            item.progress = pct
            self._queue.update(item)
            self._bus.emit(
                EventType.QUEUE_PROGRESS,
                item_id=item.id,
                progress=pct,
                message=msg,
            )

        def on_log(msg: str, error: bool = False) -> None:
            self._bus.emit(EventType.DOWNLOAD_LOG, message=msg, error=error)

        controller = DownloadController(self._deps, on_progress, on_log, self._plugins)
        self._active_controllers[item.id] = controller

        options = DownloadOptions(
            url=item.url,
            output_dir=Path(item.output_dir),
            mode=item.mode,
            quality_label=item.quality,
            embed_thumbnail=item.embed_thumbnail,
            single_video=item.single_video,
            ffmpeg_location=self._deps.ffmpeg_location,
            concurrent_fragments=settings.concurrent_fragments,
            plugin_id=item.extractor,
        )

        done = threading.Event()
        result_holder: list[DownloadResult] = []

        def on_complete(result: DownloadResult) -> None:
            result_holder.append(result)
            done.set()

        controller.start(options, on_complete)
        done.wait()
        self._active_controllers.pop(item.id, None)

        result = result_holder[0] if result_holder else DownloadResult(False, 0, 0, Path(item.output_dir))

        if result.message == "Cancelada por el usuario":
            item.status = QueueStatus.CANCELED
        elif result.success:
            item.status = QueueStatus.COMPLETED
            item.progress = 100.0
            self._history.add(
                item.url,
                item.output_dir,
                item.mode.value,
                title=item.title,
                items_count=result.downloaded_count,
                success=True,
                extractor=item.extractor,
            )
            self._stats.record_download(item.mode.value, media_duration_sec=0)
        else:
            if item.retry_count < settings.max_retries:
                item.retry_count += 1
                item.status = QueueStatus.WAITING
                item.error_message = result.message
                self._bus.emit(EventType.TOAST, message=f"Reintento {item.retry_count}/{settings.max_retries}")
            else:
                item.status = QueueStatus.ERROR
                item.error_message = result.message

        self._queue.update(item)
        self._notify_queue()
        self._bus.emit(
            EventType.TOAST,
            message=f"{'✓' if item.status == QueueStatus.COMPLETED else '✗'} {item.title or item.url[:40]}",
            error=item.status == QueueStatus.ERROR,
        )

    def _notify_queue(self) -> None:
        self._bus.emit(EventType.QUEUE_UPDATED, items=self._queue.list_all())

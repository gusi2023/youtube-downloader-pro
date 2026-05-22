"""Contenedor DI ligero — ensambla todos los servicios."""

from __future__ import annotations

from dataclasses import dataclass

from app.infrastructure.database import Database
from app.infrastructure.events import EventBus
from app.infrastructure.repositories import (
    FavoritesRepository,
    HistoryRepository,
    QueueRepository,
    StatsRepository,
)
from app.plugins.registry import PluginRegistry
from app.services.preview_service import PreviewService
from app.services.queue_manager import QueueManager
from app.services.settings_service import SettingsService
from app.services.theme_service import ThemeService
from app.services.updater_service import UpdaterService
from app.utils.dependencies import DependencyChecker
from app.utils.paths import get_database_path


@dataclass
class AppContainer:
    """Dependencias compartidas de la aplicación."""

    bus: EventBus
    db: Database
    settings: SettingsService
    themes: ThemeService
    plugins: PluginRegistry
    deps: DependencyChecker
    preview: PreviewService
    updater: UpdaterService
    queue: QueueManager
    history: HistoryRepository
    favorites: FavoritesRepository
    stats: StatsRepository

    @classmethod
    def create(cls) -> AppContainer:
        bus = EventBus()
        db = Database(get_database_path())
        settings = SettingsService(bus)
        themes = ThemeService(bus)
        plugins = PluginRegistry()
        deps = DependencyChecker()
        preview = PreviewService(plugins)
        updater = UpdaterService(deps)
        history = HistoryRepository(db)
        favorites = FavoritesRepository(db)
        stats = StatsRepository(db)
        queue_repo = QueueRepository(db)

        history.migrate_from_json()

        queue = QueueManager(
            queue_repo,
            history,
            stats,
            bus,
            deps,
            plugins,
            lambda: settings.settings,
        )

        return cls(
            bus=bus,
            db=db,
            settings=settings,
            themes=themes,
            plugins=plugins,
            deps=deps,
            preview=preview,
            updater=updater,
            queue=queue,
            history=history,
            favorites=favorites,
            stats=stats,
        )

    def shutdown(self) -> None:
        self.queue.cancel_all()
        self.db.close()

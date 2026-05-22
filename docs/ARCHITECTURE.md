# Arquitectura v3 — YouTube Downloader Pro

## Capas (SOLID)

```
UI (CustomTkinter)
    ↓ eventos / comandos
Services (QueueManager, Settings, Preview, Updater, Theme)
    ↓
Core (DownloadController, PlaylistService)
    ↓
Plugins (SitePlugin por dominio)
    ↓
Infrastructure (SQLite repos, EventBus)
    ↓
Domain (DTOs, Enums)
```

## Patrones aplicados

| Patrón | Uso |
|--------|-----|
| **Repository** | `QueueRepository`, `HistoryRepository`, `StatsRepository` |
| **DTO** | `AppSettings`, `QueueItemDTO`, `PreviewInfo` |
| **Event Bus** | Desacopla UI de descargas (`EventType.*`) |
| **DI ligera** | `AppContainer.create()` ensambla dependencias |
| **Plugin** | `SitePlugin` + `PluginRegistry` por sitio |
| **Strategy** | Cada plugin define `build_extract_opts()` |

## Persistencia

- **settings.json** — preferencias UI (migración por `schema_version`)
- **app.db** — cola, historial, favoritos, estadísticas, eventos analíticos
- Modo **portable**: carpeta `data/` junto al `.exe` + `portable.flag`

## Cola de descargas

Estados: `waiting → downloading → completed | error | canceled`  
Reintentos configurables. Modo secuencial (default) o paralelo (`ThreadPoolExecutor`).

## ¿Migrar a PyQt6?

**Recomendación: no migrar ahora.** CustomTkinter cubre el MVP comercial; PyQt6 aporta:

- Drag & drop nativo superior
- Model/View para colas grandes
- Estilos QSS industriales
- Mejor integración systray

**Plan si migras más adelante:**

1. Mantener `core/`, `services/`, `infrastructure/`, `plugins/` sin cambios.
2. Sustituir solo `app/ui/` por `app/ui_qt/`.
3. Usar señales Qt ↔ adaptador sobre `EventBus`.
4. Migrar primero: cola + preview; después ajustes.

Coste estimado: 2–3 semanas para paridad UI. ROI bajo hasta tener >500 ítems en cola o requisitos OEM.

## Empaquetado

- `pyinstaller youtube_downloader.spec` → `dist/YouTubeDownloader.exe`
- `installer/setup.iss` → instalador Inno Setup
- Portable: copiar `ffmpeg/` + `portable.flag` junto al exe

## Testing (preparado)

Estructura sugerida:

```
tests/
  test_validators.py
  test_settings_migration.py
  test_queue_repository.py
```

Usar `pytest` + BD en memoria (`:memory:`).

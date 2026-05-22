# YouTube Downloader Pro v3.0

Aplicación de escritorio profesional para descargar audio/video de múltiples plataformas.

## Novedades v3

- **Cola de descargas** con estados, reintentos y modo paralelo
- **Preview** (thumbnail, título, canal, duración, playlist) antes de descargar
- **SQLite** para historial, cola, favoritos y estadísticas locales
- **settings.json** persistente con migración de esquema
- **5 temas** (dark, light, cyberpunk, anime, neon)
- **Plugins** extensibles (YouTube, SoundCloud, TikTok, Twitch, etc.)
- **Modo portable** (`portable.flag` o `--portable`)
- **Event bus** y arquitectura en capas (SOLID)

## Instalación

```powershell
cd c:\Users\gorti\Pictures\youtube_downloader
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Modo portable

```
YouTubeDownloader.exe
portable.flag
ffmpeg\ffmpeg.exe
data\          # se crea automáticamente
```

```powershell
python main.py --portable
```

## Empaquetado

```powershell
pyinstaller youtube_downloader.spec
# Instalador Inno Setup (opcional):
# iscc installer\setup.iss
```

## Documentación

Ver [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) para capas, patrones y evaluación PyQt6.

## Datos locales

| Recurso | Ruta |
|---------|------|
| Settings | `%LOCALAPPDATA%\YouTubeDownloader\settings.json` |
| Base de datos | `%LOCALAPPDATA%\YouTubeDownloader\app.db` |
| Logs | `%LOCALAPPDATA%\YouTubeDownloader\logs\` |

## Atajos

- `Ctrl+V` — pegar URL
- `Ctrl+D` — añadir/descargar
- `Ctrl+L` — foco URL
- `Ctrl+Q` — salir

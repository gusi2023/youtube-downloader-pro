#!/usr/bin/env python3
"""
YouTube Downloader — punto de entrada.

Ejecutar:
    python main.py

Empaquetado (PyInstaller):
    pyinstaller youtube_downloader.spec
"""

from __future__ import annotations

import sys
from pathlib import Path

# Asegurar que el paquete `app` sea importable en desarrollo y en .exe
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def main() -> None:
    """Inicia la aplicación gráfica (--portable para modo portable)."""
    if "--portable" in sys.argv:
        from app.utils.paths import _portable_cache  # noqa: PLC2701
        import app.utils.paths as paths_mod
        paths_mod._portable_cache = True
    try:
        import customtkinter  # noqa: F401
    except ImportError:
        print("Falta customtkinter. Instala dependencias:")
        print("  pip install -r requirements.txt")
        sys.exit(1)

    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        print("Falta yt-dlp. Instala dependencias:")
        print("  pip install -r requirements.txt")
        sys.exit(1)

    from app.ui.app_window import run_app

    run_app()


if __name__ == "__main__":
    main()

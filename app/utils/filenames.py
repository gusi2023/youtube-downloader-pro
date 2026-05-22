"""Sanitización segura de nombres de archivo en Windows."""

from __future__ import annotations

import re
import unicodedata

# Caracteres prohibidos en Windows
_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def sanitize_filename(name: str, max_length: int = 200) -> str:
    """
    Elimina caracteres inválidos y nombres reservados de Windows.

    Args:
        name: Título o nombre sugerido.
        max_length: Longitud máxima del nombre (sin extensión).

    Returns:
        Nombre seguro para usar en el sistema de archivos.
    """
    name = unicodedata.normalize("NFKC", name).strip()
    name = _INVALID_CHARS.sub("_", name)
    name = name.rstrip(". ")
    if not name:
        name = "sin_titulo"
    if name.upper() in _RESERVED_NAMES:
        name = f"_{name}"
    if len(name) > max_length:
        name = name[:max_length].rstrip(". ")
    return name

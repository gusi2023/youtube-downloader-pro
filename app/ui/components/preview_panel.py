"""Panel de preview multimedia."""

from __future__ import annotations

from pathlib import Path

import customtkinter as ctk
from PIL import Image

from app.domain.dto import PreviewInfo


class PreviewPanel(ctk.CTkFrame):
    def __init__(self, master, colors: dict[str, str], **kwargs) -> None:
        super().__init__(master, fg_color=colors["surface"], corner_radius=12, **kwargs)
        self._colors = colors
        self._image_label = ctk.CTkLabel(self, text="", width=200, height=112)
        self._image_label.grid(row=0, column=0, rowspan=4, padx=16, pady=16, sticky="n")

        self._title = ctk.CTkLabel(self, text="Pega una URL para ver preview", font=ctk.CTkFont(size=15, weight="bold"), anchor="w")
        self._title.grid(row=0, column=1, padx=8, pady=(16, 4), sticky="ew")

        self._meta = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=12), text_color=colors["text_muted"], anchor="w")
        self._meta.grid(row=1, column=1, padx=8, sticky="ew")

        self._playlist = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=11), anchor="w")
        self._playlist.grid(row=2, column=1, padx=8, sticky="ew")

        self._qualities = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=11), text_color=colors["text_muted"], anchor="w")
        self._qualities.grid(row=3, column=1, padx=8, pady=(0, 16), sticky="ew")

        self.grid_columnconfigure(1, weight=1)
        self._ctk_image = None

    def set_loading(self) -> None:
        self._title.configure(text="Cargando preview…")
        self._meta.configure(text="")
        self._playlist.configure(text="")
        self._qualities.configure(text="")

    def set_error(self, msg: str) -> None:
        self._title.configure(text="Error de preview")
        self._meta.configure(text=msg[:200])

    def show_preview(self, info: PreviewInfo) -> None:
        self._title.configure(text=info.title[:80] or "Sin título")
        self._meta.configure(
            text=f"{info.channel}  ·  {info.duration_display}  ·  {info.views_display} vistas  ·  {info.extractor}"
        )
        if info.is_playlist:
            self._playlist.configure(
                text=f"📋 Playlist: {info.playlist_title or info.title} — {info.playlist_count} vídeos"
            )
        else:
            self._playlist.configure(text="Vídeo individual")
        q = ", ".join(info.available_qualities[:6]) if info.available_qualities else "—"
        self._qualities.configure(text=f"Calidades: {q}")
        self._load_thumb(info.thumbnail_path)

    def _load_thumb(self, path: str) -> None:
        if not path or not Path(path).is_file():
            self._image_label.configure(text="🎬", font=ctk.CTkFont(size=48))
            return
        try:
            img = Image.open(path).resize((200, 112))
            self._ctk_image = ctk.CTkImage(img, size=(200, 112))
            self._image_label.configure(image=self._ctk_image, text="")
        except Exception:
            self._image_label.configure(text="🎬")

    def apply_colors(self, colors: dict[str, str]) -> None:
        self._colors = colors
        self.configure(fg_color=colors["surface"])

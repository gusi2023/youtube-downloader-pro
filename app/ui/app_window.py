"""Aplicación principal v3 — UI comercial con sidebar y cola."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.config import APP_NAME, APP_VERSION, AUDIO_QUALITIES, AUTHOR, VIDEO_QUALITIES
from app.domain.dto import PreviewInfo
from app.domain.enums import DownloadMode, ThemeId
from app.infrastructure.events import Event, EventType
from app.services.container import AppContainer
from app.services.logging_setup import setup_logging
from app.ui.components.preview_panel import PreviewPanel
from app.ui.components.queue_panel import QueuePanel
from app.ui.components.toast import ToastManager
from app.utils.validators import is_valid_url, normalize_url

logger = logging.getLogger(__name__)


class App(ctk.CTk):
    def __init__(self, container: AppContainer | None = None) -> None:
        setup_logging()
        self._ctr = container or AppContainer.create()
        s = self._ctr.settings.settings

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        super().__init__()
        self._colors = self._ctr.themes.apply(s.theme)
        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry(f"{s.window_width}x{s.window_height}")
        self.minsize(900, 640)
        self.configure(fg_color=self._colors["bg"])

        self._toast = ToastManager(self, self._colors)
        self._current_view = "download"
        self._preview_debounce: str | None = None
        self._build_chrome()
        self._bind_events()
        self._bind_shortcuts()
        self._load_settings_to_ui()
        self._check_deps()
        if s.auto_clipboard_url:
            self.after(400, self._paste_clipboard_if_url)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_chrome(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self._sidebar = ctk.CTkFrame(self, width=200, fg_color=self._colors["sidebar"], corner_radius=0)
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        self._sidebar.grid_propagate(False)

        ctk.CTkLabel(
            self._sidebar,
            text="YT Pro",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self._colors["primary"],
        ).pack(pady=(24, 16))

        nav_items = [
            ("download", "⬇ Descargar"),
            ("queue", "📋 Cola"),
            ("history", "🕐 Historial"),
            ("stats", "📊 Estadísticas"),
            ("settings", "⚙ Ajustes"),
        ]
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        for key, label in nav_items:
            btn = ctk.CTkButton(
                self._sidebar,
                text=label,
                anchor="w",
                fg_color="transparent",
                hover_color=self._colors["accent"],
                command=lambda k=key: self._show_view(k),
            )
            btn.pack(fill="x", padx=12, pady=4)
            self._nav_buttons[key] = btn

        ctk.CTkLabel(
            self._sidebar,
            text=f"v{APP_VERSION}\n{AUTHOR}",
            text_color=self._colors["text_muted"],
            font=ctk.CTkFont(size=10),
        ).pack(side="bottom", pady=16)

        # Content
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.grid(row=0, column=1, sticky="nsew", padx=16, pady=16)
        self._content.grid_columnconfigure(0, weight=1)
        self._content.grid_rowconfigure(0, weight=1)

        self._views: dict[str, ctk.CTkFrame] = {}
        self._build_download_view()
        self._build_queue_view()
        self._build_history_view()
        self._build_stats_view()
        self._build_settings_view()
        self._show_view("download")

    def _build_download_view(self) -> None:
        v = ctk.CTkFrame(self._content, fg_color="transparent")
        self._views["download"] = v
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(v, text="Nueva descarga", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        url_row = ctk.CTkFrame(v, fg_color="transparent")
        url_row.grid(row=1, column=0, sticky="ew", pady=4)
        url_row.grid_columnconfigure(0, weight=1)

        self._url_var = tk.StringVar()
        self._url_entry = ctk.CTkEntry(
            url_row,
            textvariable=self._url_var,
            height=42,
            placeholder_text="URL (YouTube, SoundCloud, TikTok, Twitch…)",
        )
        self._url_entry.grid(row=0, column=0, sticky="ew")
        self._url_var.trace_add("write", self._on_url_changed)

        ctk.CTkButton(url_row, text="📋", width=42, command=self._paste_clipboard).grid(row=0, column=1, padx=4)
        ctk.CTkButton(url_row, text="⭐", width=42, command=self._add_favorite).grid(row=0, column=2)

        self._preview = PreviewPanel(v, self._colors)
        self._preview.grid(row=2, column=0, sticky="ew", pady=8)

        opts = ctk.CTkFrame(v, fg_color=self._colors["surface"], corner_radius=12)
        opts.grid(row=3, column=0, sticky="ew", pady=8)
        for i in range(5):
            opts.grid_columnconfigure(i, weight=1)

        self._mode_var = tk.StringVar(value="MP3 (audio)")
        self._quality_var = tk.StringVar(value="Mejor audio")
        self._scope_var = tk.StringVar(value="Playlist completa")
        self._thumb_var = tk.BooleanVar(value=True)
        self._out_var = tk.StringVar()

        ctk.CTkOptionMenu(opts, values=["MP3 (audio)", "MP4 (vídeo)"], variable=self._mode_var, command=self._on_mode_change).grid(
            row=0, column=0, padx=8, pady=12, sticky="ew"
        )
        self._quality_menu = ctk.CTkOptionMenu(opts, values=list(AUDIO_QUALITIES.keys()), variable=self._quality_var)
        self._quality_menu.grid(row=0, column=1, padx=8, pady=12, sticky="ew")
        ctk.CTkOptionMenu(opts, values=["Playlist completa", "Solo este vídeo"], variable=self._scope_var).grid(
            row=0, column=2, padx=8, pady=12, sticky="ew"
        )
        ctk.CTkCheckBox(opts, text="Carátulas", variable=self._thumb_var).grid(row=0, column=3, padx=8)
        ctk.CTkButton(opts, text="📁", width=40, command=self._pick_folder).grid(row=0, column=4, padx=8)

        self._out_entry = ctk.CTkEntry(opts, textvariable=self._out_var, placeholder_text="Carpeta destino")
        self._out_entry.grid(row=1, column=0, columnspan=5, padx=12, pady=(0, 12), sticky="ew")

        actions = ctk.CTkFrame(v, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew")
        actions.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkButton(
            actions,
            text="➕ Añadir a cola",
            height=44,
            fg_color=self._colors["accent"],
            command=self._add_to_queue,
        ).grid(row=0, column=0, padx=4, sticky="ew")
        ctk.CTkButton(
            actions,
            text="▶ Descargar ahora",
            height=44,
            fg_color=self._colors["primary"],
            command=self._download_now,
        ).grid(row=0, column=1, padx=4, sticky="ew")
        ctk.CTkButton(
            actions,
            text="📂 Abrir carpeta",
            height=44,
            fg_color=self._colors["accent"],
            command=self._open_output_folder,
        ).grid(row=0, column=2, padx=4, sticky="ew")

        self._global_progress = ctk.CTkProgressBar(v, height=12)
        self._global_progress.grid(row=5, column=0, sticky="ew", pady=8)
        self._global_progress.set(0)

        self._console = tk.Text(
            v,
            height=8,
            bg=self._colors["console_bg"],
            fg=self._colors["console_fg"],
            font=("Consolas", 10),
            relief="flat",
        )
        self._console.grid(row=6, column=0, sticky="nsew", pady=4)
        v.grid_rowconfigure(6, weight=1)

    def _build_queue_view(self) -> None:
        v = ctk.CTkFrame(self._content, fg_color="transparent")
        self._views["queue"] = v
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(v, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(top, text="Cola de descargas", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="Pausar todo", command=self._ctr.queue.pause_all).pack(side="right", padx=4)
        ctk.CTkButton(top, text="Reanudar", command=self._ctr.queue.resume_all).pack(side="right", padx=4)
        ctk.CTkButton(top, text="Cancelar todo", fg_color=self._colors["error"], command=self._ctr.queue.cancel_all).pack(side="right", padx=4)
        ctk.CTkButton(top, text="Limpiar", command=self._ctr.queue.clear_finished).pack(side="right", padx=4)

        self._queue_panel = QueuePanel(
            v,
            self._colors,
            on_remove=self._ctr.queue.remove,
            on_move=self._ctr.queue.reorder,
        )
        self._queue_panel.grid(row=1, column=0, sticky="nsew", pady=8)

    def _build_history_view(self) -> None:
        v = ctk.CTkFrame(self._content, fg_color="transparent")
        self._views["history"] = v
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(v, text="Historial", font=ctk.CTkFont(size=20, weight="bold")).grid(row=0, sticky="w")
        self._hist_search = ctk.CTkEntry(v, placeholder_text="Buscar URL o título…")
        self._hist_search.grid(row=1, sticky="ew", pady=8)
        ctk.CTkButton(v, text="Buscar", command=self._search_history).grid(row=1, sticky="e")

        self._hist_box = ctk.CTkTextbox(v, font=ctk.CTkFont(family="Consolas", size=11))
        self._hist_box.grid(row=2, sticky="nsew")
        self._refresh_history()

    def _build_stats_view(self) -> None:
        v = ctk.CTkFrame(self._content, fg_color="transparent")
        self._views["stats"] = v
        self._stats_label = ctk.CTkLabel(v, text="", justify="left", font=ctk.CTkFont(size=14))
        self._stats_label.pack(anchor="nw", padx=8, pady=8)
        self._refresh_stats()

    def _build_settings_view(self) -> None:
        v = ctk.CTkScrollableFrame(self._content, fg_color="transparent")
        self._views["settings"] = v
        s = self._ctr.settings.settings

        ctk.CTkLabel(v, text="Ajustes", font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w", pady=8)

        ctk.CTkLabel(v, text="Tema").pack(anchor="w")
        self._theme_var = tk.StringVar(value=s.theme)
        ctk.CTkOptionMenu(v, values=self._ctr.themes.list_themes(), variable=self._theme_var, command=self._change_theme).pack(
            fill="x", pady=4
        )

        self._parallel_var = tk.BooleanVar(value=s.queue_parallel)
        ctk.CTkCheckBox(v, text="Descargas paralelas", variable=self._parallel_var, command=self._save_settings).pack(anchor="w", pady=4)

        self._clipboard_var = tk.BooleanVar(value=s.auto_clipboard_url)
        ctk.CTkCheckBox(v, text="Detectar URL del portapapeles", variable=self._clipboard_var, command=self._save_settings).pack(anchor="w", pady=4)

        self._auto_ytdlp_var = tk.BooleanVar(value=s.auto_update_ytdlp)
        ctk.CTkCheckBox(v, text="Auto-actualizar yt-dlp al iniciar", variable=self._auto_ytdlp_var, command=self._save_settings).pack(anchor="w", pady=4)

        ctk.CTkButton(v, text="Actualizar yt-dlp", command=self._update_ytdlp).pack(fill="x", pady=8)
        ctk.CTkButton(v, text="Comprobar actualización de la app", command=self._check_app_update).pack(fill="x", pady=4)
        ctk.CTkLabel(v, text=self._ctr.updater.suggest_ffmpeg_update(), text_color=self._colors["text_muted"]).pack(anchor="w", pady=8)

    def _bind_events(self) -> None:
        bus = self._ctr.bus
        bus.subscribe(EventType.QUEUE_UPDATED, self._on_queue_updated)
        bus.subscribe(EventType.QUEUE_PROGRESS, self._on_queue_progress)
        bus.subscribe(EventType.TOAST, self._on_toast)
        bus.subscribe(EventType.DOWNLOAD_LOG, self._on_log)
        bus.subscribe(EventType.THEME_CHANGED, self._on_theme_changed)
        bus.subscribe(EventType.PREVIEW_READY, self._on_preview_ready)
        bus.subscribe(EventType.PREVIEW_ERROR, self._on_preview_error)

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-v>", lambda e: self._paste_clipboard())
        self.bind("<Control-d>", lambda e: self._download_now())
        self.bind("<Control-q>", lambda e: self._on_close())
        self.bind("<Control-l>", lambda e: self._url_entry.focus())

    def _show_view(self, name: str) -> None:
        self._current_view = name
        for k, frame in self._views.items():
            frame.grid_remove()
        self._views[name].grid(row=0, column=0, sticky="nsew")
        for k, btn in self._nav_buttons.items():
            btn.configure(fg_color=self._colors["primary"] if k == name else "transparent")
        if name == "history":
            self._refresh_history()
        if name == "stats":
            self._refresh_stats()
        if name == "queue":
            self._queue_panel.refresh(self._ctr.queue.items)

    def _load_settings_to_ui(self) -> None:
        s = self._ctr.settings.settings
        self._url_var.set(s.last_url)
        self._out_var.set(s.output_dir)
        self._mode_var.set(s.format_mode)
        self._quality_var.set(s.quality)
        self._scope_var.set(s.playlist_scope)
        self._thumb_var.set(s.embed_thumbnail)
        self._on_mode_change(s.format_mode)

    def _save_settings(self) -> None:
        self._ctr.settings.update(
            output_dir=self._out_var.get(),
            last_url=self._url_var.get(),
            format_mode=self._mode_var.get(),
            quality=self._quality_var.get(),
            playlist_scope=self._scope_var.get(),
            embed_thumbnail=self._thumb_var.get(),
            theme=self._theme_var.get() if hasattr(self, "_theme_var") else self._ctr.settings.settings.theme,
            queue_parallel=self._parallel_var.get() if hasattr(self, "_parallel_var") else False,
            auto_clipboard_url=self._clipboard_var.get() if hasattr(self, "_clipboard_var") else True,
            auto_update_ytdlp=self._auto_ytdlp_var.get() if hasattr(self, "_auto_ytdlp_var") else False,
            window_width=self.winfo_width(),
            window_height=self.winfo_height(),
        )

    def _on_url_changed(self, *_args) -> None:
        url = self._url_var.get().strip()
        if self._preview_debounce:
            self.after_cancel(self._preview_debounce)
        if len(url) < 12:
            return
        self._preview_debounce = self.after(700, lambda: self._fetch_preview(url))

    def _fetch_preview(self, url: str) -> None:
        if not is_valid_url(url):
            return
        url = normalize_url(url)
        self._preview.set_loading()
        self._ctr.bus.emit(EventType.PREVIEW_LOADING)
        single = self._scope_var.get() == "Solo este vídeo"

        def ready(info: PreviewInfo) -> None:
            self._ctr.bus.emit(EventType.PREVIEW_READY, preview=info)

        def err(msg: str) -> None:
            self._ctr.bus.emit(EventType.PREVIEW_ERROR, message=msg)

        self._ctr.preview.fetch_async(url, single_video=single, on_ready=ready, on_error=err)

    def _on_preview_ready(self, event: Event) -> None:
        info: PreviewInfo = event.payload["preview"]
        self.after(0, lambda: self._preview.show_preview(info))

    def _on_preview_error(self, event: Event) -> None:
        self.after(0, lambda: self._preview.set_error(event.payload.get("message", "Error")))

    def _build_queue_options(self):
        mode = DownloadMode.AUDIO_MP3 if "MP3" in self._mode_var.get() else DownloadMode.VIDEO_MP4
        return mode, self._quality_var.get(), self._scope_var.get() == "Solo este vídeo", self._thumb_var.get()

    def _add_to_queue(self) -> None:
        url = normalize_url(self._url_var.get())
        if not is_valid_url(url):
            self._toast.show("URL no válida", error=True)
            return
        mode, quality, single, thumb = self._build_queue_options()
        title = self._preview._title.cget("text") if hasattr(self._preview, "_title") else ""
        self._ctr.queue.enqueue_url(
            url,
            title=title if title != "Pega una URL para ver preview" else "",
            output_dir=self._out_var.get(),
            mode=mode,
            quality=quality,
            single_video=single,
            embed_thumbnail=thumb,
        )
        self._save_settings()
        self._toast.show("Añadido a la cola")
        self._show_view("queue")

    def _download_now(self) -> None:
        self._add_to_queue()

    def _on_queue_updated(self, event: Event) -> None:
        items = event.payload.get("items", [])
        self.after(0, lambda: self._queue_panel.refresh(items))

    def _on_queue_progress(self, event: Event) -> None:
        p = event.payload.get("progress", 0) / 100.0
        self.after(0, lambda: self._global_progress.set(p))

    def _on_toast(self, event: Event) -> None:
        self.after(
            0,
            lambda: self._toast.show(
                event.payload.get("message", ""),
                error=event.payload.get("error", False),
            ),
        )

    def _on_log(self, event: Event) -> None:
        msg = event.payload.get("message", "")
        err = event.payload.get("error", False)
        self.after(0, lambda: self._log_console(msg, err))

    def _log_console(self, msg: str, error: bool = False) -> None:
        prefix = "⚠ " if error else ""
        self._console.insert("end", f"{prefix}{msg}\n")
        self._console.see("end")

    def _on_theme_changed(self, event: Event) -> None:
        self._colors = event.payload["colors"]
        self.configure(fg_color=self._colors["bg"])
        self._toast.update_colors(self._colors)

    def _change_theme(self, theme: str) -> None:
        self._ctr.themes.apply(theme)
        self._ctr.settings.update(theme=theme)
        self._toast.show(f"Tema: {theme}")

    def _on_mode_change(self, choice: str) -> None:
        if "MP3" in choice:
            vals = list(AUDIO_QUALITIES.keys())
        else:
            vals = list(VIDEO_QUALITIES.keys())
        self._quality_menu.configure(values=vals)
        self._quality_var.set(vals[0])

    def _pick_folder(self) -> None:
        p = filedialog.askdirectory()
        if p:
            self._out_var.set(p)
            self._save_settings()

    def _open_output_folder(self) -> None:
        path = Path(self._out_var.get())
        path.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.run(["xdg-open", str(path)], check=False)

    def _paste_clipboard(self) -> None:
        try:
            text = self.clipboard_get().strip()
            if text:
                self._url_var.set(text)
        except tk.TclError:
            pass

    def _paste_clipboard_if_url(self) -> None:
        try:
            text = self.clipboard_get().strip()
            if is_valid_url(text):
                self._url_var.set(text)
        except tk.TclError:
            pass

    def _add_favorite(self) -> None:
        url = normalize_url(self._url_var.get())
        if is_valid_url(url):
            self._ctr.favorites.add(url, title=self._preview._title.cget("text"))
            self._toast.show("Añadido a favoritos")

    def _search_history(self) -> None:
        q = self._hist_search.get()
        records = self._ctr.history.search(q) if q else self._ctr.history.recent()
        self._hist_box.delete("1.0", "end")
        for r in records:
            self._hist_box.insert("end", f"{r.created_at[:16]} | {r.mode} | {r.url}\n")

    def _refresh_history(self) -> None:
        if hasattr(self, "_hist_box"):
            self._search_history()

    def _refresh_stats(self) -> None:
        st = self._ctr.stats.get()
        hours = st.total_seconds_saved // 3600
        text = (
            f"Descargas totales: {st.total_downloads}\n"
            f"MP3: {st.mp3_count}  ·  MP4: {st.mp4_count}\n"
            f"Bytes descargados: {st.total_bytes / (1024*1024):.1f} MB\n"
            f"Duración media guardada: ~{hours}h acumuladas\n"
            f"Última descarga: {st.last_download_at or '—'}"
        )
        self._stats_label.configure(text=text)

    def _check_deps(self) -> None:
        def w():
            statuses = self._ctr.deps.check_all()
            self._ctr.bus.emit(EventType.DEPS_CHECKED, statuses=statuses)
            s = self._ctr.settings.settings
            if s.auto_update_ytdlp:
                self._ctr.updater.update_yt_dlp()
        threading.Thread(target=w, daemon=True).start()

    def _update_ytdlp(self) -> None:
        def w():
            ok = self._ctr.updater.update_yt_dlp(
                on_line=lambda l: self._ctr.bus.emit(EventType.DOWNLOAD_LOG, message=l)
            )
            self._ctr.bus.emit(EventType.TOAST, message="yt-dlp OK" if ok else "Error yt-dlp", error=not ok)
        threading.Thread(target=w, daemon=True).start()

    def _check_app_update(self) -> None:
        info = self._ctr.updater.check_app_update(self._ctr.settings.settings.github_repo)
        if info.update_available:
            messagebox.showinfo("Actualización", f"Nueva versión: {info.latest}\n\n{info.notes[:300]}")
            self._ctr.updater.open_releases_page(self._ctr.settings.settings.github_repo)
        else:
            messagebox.showinfo("Actualización", f"Estás en la versión {info.current}")

    def _on_close(self) -> None:
        self._save_settings()
        self._ctr.shutdown()
        self.destroy()

    def run(self) -> None:
        self.mainloop()


def run_app() -> None:
    App().run()

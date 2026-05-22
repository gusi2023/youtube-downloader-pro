"""Panel de cola de descargas."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from app.domain.dto import QueueItemDTO
from app.domain.enums import QueueStatus


STATUS_COLORS = {
    QueueStatus.WAITING: "#6c757d",
    QueueStatus.DOWNLOADING: "#3498db",
    QueueStatus.PAUSED: "#f39c12",
    QueueStatus.COMPLETED: "#2ecc71",
    QueueStatus.ERROR: "#e74c3c",
    QueueStatus.CANCELED: "#95a5a6",
}


class QueuePanel(ctk.CTkScrollableFrame):
    def __init__(
        self,
        master,
        colors: dict[str, str],
        on_remove: Callable[[int], None],
        on_move: Callable[[int, int], None],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color=colors["surface"], corner_radius=12, **kwargs)
        self._colors = colors
        self._on_remove = on_remove
        self._on_move = on_move
        self._rows: dict[int, ctk.CTkFrame] = {}

    def refresh(self, items: list[QueueItemDTO]) -> None:
        for w in self.winfo_children():
            w.destroy()
        self._rows.clear()

        if not items:
            ctk.CTkLabel(
                self,
                text="Cola vacía — añade URLs desde Descargar",
                text_color=self._colors["text_muted"],
            ).pack(pady=40)
            return

        for item in items:
            if item.id is None:
                continue
            self._add_row(item)

    def _add_row(self, item: QueueItemDTO) -> None:
        row = ctk.CTkFrame(self, fg_color=self._colors["accent"], corner_radius=8)
        row.pack(fill="x", padx=8, pady=4)
        row.grid_columnconfigure(1, weight=1)

        status_color = STATUS_COLORS.get(item.status, "#888")
        ctk.CTkLabel(row, text="●", text_color=status_color, width=20).grid(row=0, column=0, padx=8, pady=8)

        title = item.title or item.url[:50]
        ctk.CTkLabel(row, text=title, anchor="w", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=1, sticky="ew", padx=4
        )
        ctk.CTkLabel(
            row,
            text=f"{item.status.value} · {item.progress:.0f}% · {item.mode.value}",
            text_color=self._colors["text_muted"],
            font=ctk.CTkFont(size=10),
        ).grid(row=1, column=1, sticky="w", padx=4)

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.grid(row=0, column=2, rowspan=2, padx=8)
        ctk.CTkButton(btns, text="↑", width=28, command=lambda: self._on_move(item.id, -1)).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="↓", width=28, command=lambda: self._on_move(item.id, 1)).pack(side="left", padx=2)
        ctk.CTkButton(btns, text="✕", width=28, fg_color=self._colors["error"], command=lambda: self._on_remove(item.id)).pack(side="left", padx=2)

        bar = ctk.CTkProgressBar(row, height=6)
        bar.grid(row=2, column=0, columnspan=3, sticky="ew", padx=12, pady=(0, 8))
        bar.set(item.progress / 100.0)

        self._rows[item.id] = row

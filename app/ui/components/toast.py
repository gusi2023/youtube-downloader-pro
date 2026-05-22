"""Notificaciones toast flotantes."""

from __future__ import annotations

import customtkinter as ctk


class ToastManager:
    def __init__(self, root: ctk.CTk, colors: dict[str, str]) -> None:
        self._root = root
        self._colors = colors
        self._toasts: list[ctk.CTkFrame] = []

    def update_colors(self, colors: dict[str, str]) -> None:
        self._colors = colors

    def show(self, message: str, *, error: bool = False, duration_ms: int = 3500) -> None:
        fg = self._colors["error"] if error else self._colors["success"]
        toast = ctk.CTkFrame(
            self._root,
            fg_color=fg,
            corner_radius=10,
            border_width=0,
        )
        ctk.CTkLabel(
            toast,
            text=message[:120],
            text_color="#ffffff",
            font=ctk.CTkFont(size=12, weight="bold"),
            wraplength=320,
        ).pack(padx=16, pady=10)

        toast.place(relx=0.98, rely=0.92, anchor="se")
        self._toasts.append(toast)
        self._root.after(duration_ms, lambda: self._dismiss(toast))

    def _dismiss(self, toast: ctk.CTkFrame) -> None:
        try:
            toast.destroy()
        except Exception:
            pass
        if toast in self._toasts:
            self._toasts.remove(toast)

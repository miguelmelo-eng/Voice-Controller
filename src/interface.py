"""Interface mínima Tkinter para controlar o Voice Controller."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable


class VoiceControllerInterface:
    """Janela discreta, sem prévia da webcam, com botão circular liga/desliga."""

    def __init__(self, on_toggle: Callable[[bool], None], on_close: Callable[[], None]) -> None:
        self._on_toggle = on_toggle
        self._on_close = on_close
        self._enabled = False
        self.root = tk.Tk()
        self.root.title("Voice Controller")
        self.root.resizable(False, False)
        self.root.geometry("250x210")
        self.root.configure(bg="#1e1e1e")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        tk.Label(self.root, text="Voice Controller", fg="white", bg="#1e1e1e", font=("Segoe UI", 14, "bold")).pack(pady=(20, 12))
        self.button = tk.Canvas(self.root, width=82, height=82, bg="#1e1e1e", highlightthickness=0, cursor="hand2")
        self.circle = self.button.create_oval(7, 7, 75, 75, fill="#9e9e9e", outline="")
        self.button.bind("<Button-1>", lambda _event: self.toggle())
        self.button.pack()
        self.status = tk.Label(self.root, text="Microfone desligado", fg="#c7c7c7", bg="#1e1e1e", font=("Segoe UI", 11))
        self.status.pack(pady=(12, 0))

    def toggle(self) -> None:
        self._enabled = not self._enabled
        self._render_state()
        self._on_toggle(self._enabled)

    def _render_state(self) -> None:
        if self._enabled:
            self.button.itemconfigure(self.circle, fill="#3ddc84")
            self.status.configure(text="Microfone e câmera ON")
        else:
            self.button.itemconfigure(self.circle, fill="#9e9e9e")
            self.status.configure(text="Microfone desligado")

    def set_status(self, text: str) -> None:
        """Pode ser chamado pela thread de áudio."""
        try:
            self.root.after(0, lambda: self.status.configure(text=text))
        except tk.TclError:
            pass

    def close(self) -> None:
        self._enabled = False
        self._on_close()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()

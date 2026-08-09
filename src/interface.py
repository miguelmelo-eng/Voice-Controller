"""Interface Tkinter V2.3: controles, medidor de áudio e resultados."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from queue import Empty, Queue
import tkinter as tk

from .config import AUDIO_METER_HISTORY


class VoiceControllerInterface:
    """Widgets atualizados apenas pela thread principal via fila de eventos."""

    def __init__(self, on_start: Callable[[], None], on_stop: Callable[[], None], on_close: Callable[[], None]) -> None:
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_close = on_close
        self._closed = False
        self._events: Queue[tuple[str, dict[str, object]]] = Queue()
        self._levels: deque[float] = deque([0.0] * AUDIO_METER_HISTORY, maxlen=AUDIO_METER_HISTORY)
        self._history: deque[str] = deque(maxlen=5)

        self.root = tk.Tk()
        self.root.title("Voice Controller")
        self.root.resizable(False, False)
        self.root.geometry("540x590")
        self.root.configure(bg="#181b20")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        tk.Label(self.root, text="VOICE CONTROLLER", fg="#f2f4f8", bg="#181b20", font=("Segoe UI", 16, "bold")).pack(pady=(18, 8))
        indicators = tk.Frame(self.root, bg="#181b20")
        indicators.pack(fill="x", padx=34)
        self.mic_label = tk.Label(indicators, text="MIC ● desligado", fg="#8b949e", bg="#181b20", font=("Segoe UI", 10, "bold"))
        self.mic_label.pack(side="left")
        self.cam_label = tk.Label(indicators, text="CAM ● desligada", fg="#8b949e", bg="#181b20", font=("Segoe UI", 10, "bold"))
        self.cam_label.pack(side="right")
        self.status_label = tk.Label(self.root, text="STATUS: Sistema parado", fg="#c9d1d9", bg="#181b20", font=("Segoe UI", 11))
        self.status_label.pack(anchor="w", padx=34, pady=(18, 5))

        tk.Label(self.root, text="NÍVEL DO ÁUDIO", fg="#c9d1d9", bg="#181b20", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=34)
        self.meter = tk.Canvas(self.root, width=470, height=92, bg="#22272e", highlightthickness=0)
        self.meter.pack(padx=34, pady=(5, 3))
        self.peak_label = tk.Label(self.root, text="RMS: 0%     Pico: 0%", fg="#8b949e", bg="#181b20", font=("Segoe UI", 10))
        self.peak_label.pack(anchor="e", padx=36)

        controls = tk.Frame(self.root, bg="#181b20")
        controls.pack(pady=16)
        self.start_button = tk.Button(controls, text="INICIAR", command=self.start, width=15, bg="#238636", fg="white", activebackground="#2ea043", relief="flat", font=("Segoe UI", 10, "bold"))
        self.start_button.pack(side="left", padx=8)
        self.stop_button = tk.Button(controls, text="PARAR", command=self.stop, width=15, state="disabled", bg="#30363d", fg="white", activebackground="#484f58", relief="flat", font=("Segoe UI", 10, "bold"))
        self.stop_button.pack(side="left", padx=8)

        tk.Label(self.root, text="TRANSCRIÇÃO", fg="#c9d1d9", bg="#181b20", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=34)
        self.transcription = tk.Label(self.root, text="—", justify="left", anchor="w", wraplength=460, height=2, fg="#f2f4f8", bg="#22272e", padx=12, pady=8, font=("Segoe UI", 11))
        self.transcription.pack(fill="x", padx=34, pady=(5, 8))
        self.history_label = tk.Label(self.root, text="", justify="left", anchor="w", fg="#8b949e", bg="#181b20", font=("Segoe UI", 9))
        self.history_label.pack(fill="x", padx=36)

        self.scores_label = tk.Label(self.root, text="Áudio: —     Visual: —     Texto: —     Final: —", fg="#c9d1d9", bg="#181b20", font=("Segoe UI", 10))
        self.scores_label.pack(anchor="w", padx=34, pady=(12, 3))
        self.command_label = tk.Label(self.root, text="Melhor comando: —", justify="left", anchor="w", fg="#58a6ff", bg="#181b20", font=("Segoe UI", 10, "bold"))
        self.command_label.pack(fill="x", padx=34)
        self.root.after(40, self._poll_events)

    def post_event(self, event_type: str, **data: object) -> None:
        """Entrada thread-safe: workers nunca acessam widgets diretamente."""
        self._events.put((event_type, data))

    def start(self) -> None:
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._on_start()

    def stop(self) -> None:
        self.stop_button.configure(state="disabled")
        self._on_stop()

    def _poll_events(self) -> None:
        if self._closed:
            return
        try:
            while True:
                event_type, data = self._events.get_nowait()
                self._handle_event(event_type, data)
        except Empty:
            pass
        self._draw_meter()
        self.root.after(40, self._poll_events)

    def _handle_event(self, event_type: str, data: dict[str, object]) -> None:
        if event_type == "status":
            self.status_label.configure(text=f"STATUS: {data['text']}")
        elif event_type == "mic":
            self._set_indicator(self.mic_label, "MIC", str(data['state']))
        elif event_type == "camera":
            self._set_indicator(self.cam_label, "CAM", str(data['state']))
        elif event_type == "audio_level":
            rms, peak = float(data['rms']), float(data['peak'])
            self._levels.append(min(1.0, rms * 8.0))
            self.peak_label.configure(text=f"RMS: {rms * 100:.0f}%     Pico: {peak * 100:.0f}%")
        elif event_type == "transcription":
            text = str(data['text'])
            self.transcription.configure(text=text)
            self._history.appendleft(text)
            self.history_label.configure(text="\n".join(self._history))
        elif event_type == "scores":
            self.scores_label.configure(
                text=(f"Áudio: {float(data['audio']) * 100:.0f}%     "
                      f"Visual: {float(data['visual']) * 100:.0f}%     "
                      f"Texto: {float(data['text']) * 100:.0f}%     "
                      f"Final: {float(data['final']) * 100:.0f}%")
            )
        elif event_type == "command":
            self.command_label.configure(text=f"Melhor comando: {data['command']}")
        elif event_type == "stopped":
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")

    def _set_indicator(self, label: tk.Label, name: str, state: str) -> None:
        colors = {"ativo": "#3fb950", "falando": "#f2cc60", "erro": "#f85149", "indisponível": "#f85149", "desligado": "#8b949e"}
        label.configure(text=f"{name} ● {state}", fg=colors.get(state, "#c9d1d9"))

    def _draw_meter(self) -> None:
        self.meter.delete("wave")
        width, height = 470, 92
        points: list[float] = []
        for index, level in enumerate(self._levels):
            x = index * width / max(len(self._levels) - 1, 1)
            y = height - 8 - level * (height - 16)
            points.extend((x, y))
        if len(points) >= 4:
            self.meter.create_line(*points, fill="#58a6ff", width=2, tags="wave")

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._on_close()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()

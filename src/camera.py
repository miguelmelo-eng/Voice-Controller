"""Captura discreta da webcam em segundo plano, sem janela do OpenCV."""

from __future__ import annotations

import platform
import threading
import time

import numpy as np


class CameraError(RuntimeError):
    """Erro ao acessar a webcam."""


class BackgroundCamera:
    """Mantém somente o frame mais recente em baixa resolução."""

    def __init__(self, index: int = 0, width: int = 320, height: int = 240, fps: int = 12) -> None:
        self.index = index
        self.width = width
        self.height = height
        self.fps = fps
        self._capture = None
        self._frame: np.ndarray | None = None
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        try:
            import cv2
        except ImportError as error:
            raise CameraError("OpenCV não está instalado. Execute: pip install -r requirements.txt") from error

        backend = cv2.CAP_DSHOW if platform.system() == "Windows" else cv2.CAP_ANY
        capture = cv2.VideoCapture(self.index, backend)
        if not capture.isOpened():
            capture.release()
            raise CameraError("Não foi possível abrir a webcam.")
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        capture.set(cv2.CAP_PROP_FPS, self.fps)
        self._capture = capture
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._capture_loop, name="camera-capture", daemon=True)
        self._thread.start()

    def _capture_loop(self) -> None:
        interval = 1 / self.fps
        while not self._stop_event.is_set():
            capture = self._capture
            if capture is None:
                break
            started = time.monotonic()
            ok, frame = capture.read()
            if ok:
                with self._lock:
                    self._frame = frame
            remaining = interval - (time.monotonic() - started)
            if remaining > 0:
                self._stop_event.wait(remaining)

    def latest_frame(self) -> np.ndarray | None:
        """Retorna uma cópia do frame atual para processamento externo."""
        with self._lock:
            return None if self._frame is None else self._frame.copy()

    def close(self) -> None:
        self._stop_event.set()
        # Em Windows, liberar o VideoCapture primeiro ajuda a destravar um read().
        capture = self._capture
        self._capture = None
        if capture is not None:
            capture.release()
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(timeout=1.5)
        self._thread = None
        with self._lock:
            self._frame = None

"""Captura de áudio do microfone em blocos pequenos."""

from __future__ import annotations

from queue import Empty, Full, Queue
from typing import Iterator

import numpy as np


class MicrophoneError(RuntimeError):
    """Erro ao abrir ou ler o microfone."""


class MicrophoneCapture:
    """Fornece blocos mono de áudio PCM normalizado entre -1 e 1."""

    def __init__(
        self,
        sample_rate: int = 16_000,
        block_size: int = 512,
        device: int | str | None = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.device = device
        self._queue: Queue[np.ndarray] = Queue(maxsize=64)
        self._stream = None

    def __enter__(self) -> "MicrophoneCapture":
        try:
            import sounddevice as sd
        except ImportError as error:
            raise MicrophoneError(
                "Dependência de áudio ausente. Execute: pip install -r requirements.txt"
            ) from error

        def callback(indata: np.ndarray, frames: int, time: object, status: object) -> None:
            if status:
                # Não interrompe a escuta por uma perda pontual de amostras.
                print(f"[AVISO] Microfone: {status}")
            block = indata[:, 0].copy()
            try:
                self._queue.put_nowait(block)
            except Full:
                # Se o processamento atrasar, descarta o bloco mais antigo para
                # preservar baixa latência e impedir crescimento de memória.
                try:
                    self._queue.get_nowait()
                    self._queue.put_nowait(block)
                except Empty:
                    pass

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                blocksize=self.block_size,
                device=self.device,
                channels=1,
                dtype="float32",
                callback=callback,
            )
            self._stream.start()
        except Exception as error:
            self.close()
            raise MicrophoneError(f"Não foi possível acessar o microfone: {error}") from error
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def blocks(self) -> Iterator[np.ndarray]:
        """Produz blocos enquanto a captura estiver ativa."""
        while self._stream is not None:
            try:
                yield self._queue.get(timeout=0.5)
            except Empty:
                continue

    def close(self) -> None:
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None

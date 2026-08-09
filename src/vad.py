"""Detecção de início e fim de fala com Silero VAD."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


class VADError(RuntimeError):
    """Erro ao carregar ou executar o detector de voz."""


@dataclass(frozen=True)
class VADResult:
    started: bool = False
    finished: bool = False


class VoiceActivityDetector:
    """Detector de fala de baixa latência para áudio mono a 16 kHz."""

    def __init__(
        self,
        sample_rate: int = 16_000,
        threshold: float = 0.5,
        min_silence_ms: int = 700,
        speech_pad_ms: int = 250,
    ) -> None:
        if sample_rate != 16_000:
            raise ValueError("A V1 usa 16 kHz para compatibilidade com Silero VAD.")
        try:
            from silero_vad import VADIterator, load_silero_vad

            model = load_silero_vad()
            self._iterator = VADIterator(
                model,
                threshold=threshold,
                sampling_rate=sample_rate,
                min_silence_duration_ms=min_silence_ms,
                speech_pad_ms=speech_pad_ms,
            )
        except Exception as error:
            raise VADError(f"Não foi possível carregar o Silero VAD: {error}") from error
        self.sample_rate = sample_rate

    def process(self, block: np.ndarray) -> VADResult:
        """Analisa um bloco de 512 amostras e informa transições de fala."""
        if len(block) != 512:
            raise ValueError("O Silero VAD requer blocos de 512 amostras a 16 kHz.")
        try:
            import torch

            event = self._iterator(torch.from_numpy(block), return_seconds=False)
        except Exception as error:
            raise VADError(f"Falha ao analisar áudio no VAD: {error}") from error
        if not event:
            return VADResult()
        return VADResult(started="start" in event, finished="end" in event)

    def reset(self) -> None:
        self._iterator.reset_states()

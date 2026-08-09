"""Detecção de início e fim de fala com Silero VAD."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import MIN_SILENCE_MS, MIN_SPEECH_MS, SPEECH_PAD_MS, VAD_THRESHOLD


class VADError(RuntimeError):
    """Erro ao carregar ou executar o detector de voz."""


@dataclass(frozen=True)
class VADResult:
    started: bool = False
    finished: bool = False


@dataclass(frozen=True)
class VADConfig:
    """Parâmetros centralizados do Silero VAD para comandos curtos."""

    threshold: float = VAD_THRESHOLD
    min_speech_duration_ms: int = MIN_SPEECH_MS
    min_silence_duration_ms: int = MIN_SILENCE_MS
    speech_pad_ms: int = SPEECH_PAD_MS


VAD_SETTINGS = VADConfig()


class VoiceActivityDetector:
    """Detector de fala de baixa latência para áudio mono a 16 kHz."""

    def __init__(
        self,
        sample_rate: int = 16_000,
        config: VADConfig = VAD_SETTINGS,
    ) -> None:
        if sample_rate != 16_000:
            raise ValueError("A V1 usa 16 kHz para compatibilidade com Silero VAD.")
        try:
            from silero_vad import VADIterator, load_silero_vad

            model = load_silero_vad()
            self._iterator = VADIterator(
                model,
                threshold=config.threshold,
                sampling_rate=sample_rate,
                min_silence_duration_ms=config.min_silence_duration_ms,
                speech_pad_ms=config.speech_pad_ms,
            )
        except Exception as error:
            raise VADError(f"Não foi possível carregar o Silero VAD: {error}") from error
        self.sample_rate = sample_rate
        self.config = config
        self._pending_speech_samples = 0
        self._speech_active = False

    def process(self, block: np.ndarray) -> VADResult:
        """Analisa um bloco de 512 amostras e informa transições de fala."""
        if len(block) != 512:
            raise ValueError("O Silero VAD requer blocos de 512 amostras a 16 kHz.")
        try:
            import torch

            event = self._iterator(torch.from_numpy(block), return_seconds=False)
        except Exception as error:
            raise VADError(f"Falha ao analisar áudio no VAD: {error}") from error
        started = bool(event and "start" in event)
        finished = bool(event and "end" in event)

        if started:
            self._pending_speech_samples = len(block)
        elif self._pending_speech_samples:
            self._pending_speech_samples += len(block)

        minimum_samples = (self.config.min_speech_duration_ms * self.sample_rate) // 1_000
        if self._pending_speech_samples and self._pending_speech_samples >= minimum_samples:
            self._pending_speech_samples = 0
            self._speech_active = True
            return VADResult(started=True)
        if finished:
            # Ruído muito curto: não abre uma gravação nem produz uma transcrição.
            self._pending_speech_samples = 0
            if self._speech_active:
                self._speech_active = False
                return VADResult(finished=True)
            return VADResult()
        return VADResult()

    def reset(self) -> None:
        self._iterator.reset_states()
        self._pending_speech_samples = 0
        self._speech_active = False

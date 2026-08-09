"""Transcrição local por faster-whisper."""

from __future__ import annotations

import numpy as np

from .config import WHISPER_INITIAL_PROMPT


class TranscriptionError(RuntimeError):
    """Erro ao carregar o modelo ou transcrever áudio."""


class Transcriber:
    def __init__(self, model_size: str = "small") -> None:
        try:
            from faster_whisper import WhisperModel

            # int8 reduz significativamente RAM e CPU em máquinas Windows comuns.
            self._model = WhisperModel(model_size, device="cpu", compute_type="int8")
        except Exception as error:
            raise TranscriptionError(f"Não foi possível carregar o faster-whisper: {error}") from error

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16_000) -> str:
        if sample_rate != 16_000:
            raise TranscriptionError("O faster-whisper desta V1 recebe áudio a 16 kHz.")

        # faster-whisper espera uma sequência mono, contígua, normalizada e float32.
        whisper_audio = np.ascontiguousarray(audio, dtype=np.float32).reshape(-1)
        if whisper_audio.size == 0:
            return ""
        try:
            segments, _ = self._model.transcribe(
                whisper_audio,
                language="pt",
                task="transcribe",
                beam_size=5,
                vad_filter=False,
                condition_on_previous_text=False,
                initial_prompt=WHISPER_INITIAL_PROMPT,
            )
            return " ".join(segment.text.strip() for segment in segments).strip()
        except Exception as error:
            raise TranscriptionError(f"Falha na transcrição: {error}") from error

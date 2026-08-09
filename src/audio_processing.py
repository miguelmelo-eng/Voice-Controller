"""Métricas e normalização leve do trecho que será enviado ao Whisper."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import (
    CLIPPING_RATIO_WARNING,
    CLIPPING_SAMPLE_THRESHOLD,
    LIGHT_NORMALIZATION_MAX_GAIN,
    LIGHT_NORMALIZATION_TARGET_RMS,
)


@dataclass(frozen=True)
class AudioFeatures:
    rms: float
    peak: float
    clipping_ratio: float
    applied_gain: float

    @property
    def clipping(self) -> bool:
        return self.clipping_ratio >= CLIPPING_RATIO_WARNING


def measure_audio(audio: np.ndarray) -> AudioFeatures:
    if audio.size == 0:
        return AudioFeatures(0.0, 0.0, 0.0, 1.0)
    samples = np.asarray(audio, dtype=np.float32)
    rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))
    peak = float(np.max(np.abs(samples)))
    clipping_ratio = float(np.mean(np.abs(samples) >= CLIPPING_SAMPLE_THRESHOLD))
    return AudioFeatures(rms, peak, clipping_ratio, 1.0)


def lightly_normalize(audio: np.ndarray) -> tuple[np.ndarray, AudioFeatures]:
    """Eleva somente trechos baixos e sem clipping, preservando a fala original."""
    samples = np.ascontiguousarray(audio, dtype=np.float32)
    features = measure_audio(samples)
    if features.rms <= 1e-5 or features.clipping or features.rms >= LIGHT_NORMALIZATION_TARGET_RMS:
        return samples, features
    gain = min(LIGHT_NORMALIZATION_TARGET_RMS / features.rms, LIGHT_NORMALIZATION_MAX_GAIN)
    normalized = np.clip(samples * gain, -1.0, 1.0).astype(np.float32)
    updated = measure_audio(normalized)
    return normalized, AudioFeatures(updated.rms, updated.peak, updated.clipping_ratio, gain)

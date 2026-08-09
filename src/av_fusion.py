"""Fusão local de evidências de áudio e movimento labial."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import (
    AUDIO_WEIGHT,
    COMMAND_THRESHOLD_HIGH_VISUAL,
    COMMAND_THRESHOLD_LOW_VISUAL,
    TEXT_WEIGHT,
    VISUAL_SCORE_HIGH,
    VISUAL_SCORE_LOW,
    VISUAL_WEIGHT,
)


@dataclass(frozen=True)
class AVFusionResult:
    audio_score: float
    visual_score: float
    text_score: float
    final_score: float
    command_threshold: float
    message: str


def audio_score(audio: np.ndarray) -> float:
    """Gera evidência de áudio moderada a partir da energia de fala já validada pelo VAD."""
    if audio.size == 0:
        return 0.0
    rms = float(np.sqrt(np.mean(np.square(audio, dtype=np.float64))))
    return float(np.clip(0.65 + 0.30 * min(rms / 0.05, 1.0), 0.0, 1.0))


def adaptive_command_threshold(visual_score: float) -> float:
    """Exige mais similaridade sem evidência visual e menos quando ela é forte."""
    normalized = float(np.clip(visual_score, 0.0, 1.0))
    return COMMAND_THRESHOLD_LOW_VISUAL - (
        COMMAND_THRESHOLD_LOW_VISUAL - COMMAND_THRESHOLD_HIGH_VISUAL
    ) * normalized


def fuse(audio: float, visual: float, text: float = 0.0) -> AVFusionResult:
    audio = float(np.clip(audio, 0.0, 1.0))
    visual = float(np.clip(visual, 0.0, 1.0))
    text = float(np.clip(text, 0.0, 1.0))
    final = audio * AUDIO_WEIGHT + visual * VISUAL_WEIGHT + text * TEXT_WEIGHT
    if visual >= VISUAL_SCORE_HIGH:
        message = "[AV] fala fortemente confirmada"
    elif visual <= VISUAL_SCORE_LOW:
        message = "[AV] provável voz externa"
    else:
        message = "[AV] fala com confirmação visual parcial"
    return AVFusionResult(audio, visual, text, final, adaptive_command_threshold(visual), message)

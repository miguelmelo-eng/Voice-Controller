"""Redução de ruído local e leve para áudio de fala."""

from __future__ import annotations

import numpy as np


def reduce_noise(audio: np.ndarray, sample_rate: int = 16_000) -> np.ndarray:
    """Aplica uma porta espectral simples, sem serviços ou dependências extras.

    A estimativa de ruído é obtida no começo do trecho capturado (o VAD mantém uma
    pequena margem de silêncio). É propositalmente conservadora para não degradar
    a fala e usa apenas NumPy, mantendo a V1 leve e estável no Windows.
    """
    if audio.size == 0:
        return audio.astype(np.float32, copy=False)
    signal = audio.astype(np.float32, copy=False)
    signal = signal - np.mean(signal)  # remove offset DC comum em microfones
    frame_size, hop = 512, 256
    if len(signal) < frame_size:
        return signal

    window = np.hanning(frame_size).astype(np.float32)
    padded = np.pad(signal, (0, (-len(signal)) % hop))
    starts = range(0, len(padded) - frame_size + 1, hop)
    frames = np.stack([padded[start : start + frame_size] * window for start in starts])
    spectrum = np.fft.rfft(frames, axis=1)
    profile_frames = max(1, min(len(spectrum), int(0.25 * sample_rate / hop)))
    noise = np.median(np.abs(spectrum[:profile_frames]), axis=0)
    magnitude = np.abs(spectrum)
    # Atenua somente componentes próximas ao ruído estimado; mantém voz audível.
    gain = np.clip(1.0 - (1.5 * noise / (magnitude + 1e-8)), 0.15, 1.0)
    filtered = np.fft.irfft(spectrum * gain, n=frame_size, axis=1).astype(np.float32)

    output = np.zeros(len(padded), dtype=np.float32)
    weights = np.zeros(len(padded), dtype=np.float32)
    for index, start in enumerate(range(0, len(padded) - frame_size + 1, hop)):
        output[start : start + frame_size] += filtered[index] * window
        weights[start : start + frame_size] += window * window
    return (output / np.maximum(weights, 1e-8))[: len(signal)]

"""Análise temporal local de movimento labial por MediaPipe Face Landmarker."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
import time

import numpy as np

from .config import (
    VISUAL_ANALYSIS_INTERVAL_SECONDS,
    VISUAL_EMA_ALPHA,
    VISUAL_HISTORY_SECONDS,
    VISUAL_MOTION_THRESHOLD,
    VISUAL_VELOCITY_REFERENCE,
)


class LipDetectionError(RuntimeError):
    """Erro ao carregar ou executar o detector facial."""


@dataclass(frozen=True)
class VisualMetrics:
    timestamp: float
    mouth_open: float
    mouth_width: float
    motion: float
    velocity: float
    persistence: float
    visual_score: float


class LipMovementDetector:
    """Calcula evidência temporal de articulação, sem tentar ler palavras."""

    def __init__(
        self,
        analysis_interval: float = VISUAL_ANALYSIS_INTERVAL_SECONDS,
        history_seconds: float = VISUAL_HISTORY_SECONDS,
        ema_alpha: float = VISUAL_EMA_ALPHA,
        movement_threshold: float = VISUAL_MOTION_THRESHOLD,
    ) -> None:
        try:
            import mediapipe as mp
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision

            self._cv2 = __import__("cv2")
            model_path = Path(__file__).resolve().parent / "models" / "face_landmarker.task"
            if not model_path.is_file():
                raise FileNotFoundError(f"Modelo facial não encontrado: {model_path}")
            options = vision.FaceLandmarkerOptions(
                base_options=python.BaseOptions(model_asset_path=str(model_path)),
                running_mode=vision.RunningMode.VIDEO,
                num_faces=1,
                min_face_detection_confidence=0.5,
                min_face_presence_confidence=0.5,
                min_tracking_confidence=0.5,
            )
            self._mp = mp
            self._face_landmarker = vision.FaceLandmarker.create_from_options(options)
        except Exception as error:
            raise LipDetectionError(f"Não foi possível carregar MediaPipe: {error}") from error
        self.analysis_interval = analysis_interval
        self.history_seconds = history_seconds
        self.ema_alpha = ema_alpha
        self.movement_threshold = movement_threshold
        self._last_analysis = 0.0
        self._last_timestamp_ms = 0
        self._smoothed_open: float | None = None
        self._smoothed_width: float | None = None
        self._last_measurement_time: float | None = None
        self._smoothed_score = 0.0
        self._history: deque[VisualMetrics] = deque()

    def update(self, frame: np.ndarray) -> VisualMetrics | None:
        """Atualiza métricas no máximo na frequência configurada; ``None`` sem rosto."""
        now = time.monotonic()
        if now - self._last_analysis < self.analysis_interval:
            return self.latest_metrics()
        self._last_analysis = now
        try:
            rgb = self._cv2.cvtColor(frame, self._cv2.COLOR_BGR2RGB)
            timestamp_ms = max(int(now * 1_000), self._last_timestamp_ms + 1)
            self._last_timestamp_ms = timestamp_ms
            image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
            result = self._face_landmarker.detect_for_video(image, timestamp_ms)
        except Exception as error:
            raise LipDetectionError(f"Falha ao analisar movimento labial: {error}") from error
        if not result.face_landmarks:
            self._clear_stale_history(now)
            return None

        landmarks = result.face_landmarks[0]
        upper, lower = landmarks[13], landmarks[14]
        left, right = landmarks[61], landmarks[291]
        eye_left, eye_right = landmarks[33], landmarks[263]
        mouth_width_raw = max(float(np.hypot(right.x - left.x, right.y - left.y)), 1e-6)
        face_width = max(float(np.hypot(eye_right.x - eye_left.x, eye_right.y - eye_left.y)), 1e-6)
        mouth_open = float(np.hypot(upper.x - lower.x, upper.y - lower.y)) / mouth_width_raw
        mouth_width = mouth_width_raw / face_width

        previous_open, previous_width = self._smoothed_open, self._smoothed_width
        self._smoothed_open = self._ema(self._smoothed_open, mouth_open)
        self._smoothed_width = self._ema(self._smoothed_width, mouth_width)
        elapsed = max(now - (self._last_measurement_time or now), 1e-3)
        self._last_measurement_time = now
        delta_open = abs(self._smoothed_open - previous_open) if previous_open is not None else 0.0
        delta_width = abs(self._smoothed_width - previous_width) if previous_width is not None else 0.0
        motion = float(
            np.clip(
                0.65 * delta_open / self.movement_threshold
                + 0.35 * delta_width / self.movement_threshold,
                0.0,
                1.0,
            )
        )
        velocity = float(np.clip(np.hypot(delta_open, delta_width) / elapsed / VISUAL_VELOCITY_REFERENCE, 0.0, 1.0))

        self._clear_stale_history(now)
        recent_motion = sum(item.motion >= 0.35 for item in self._history)
        persistence = (recent_motion + (motion >= 0.35)) / max(len(self._history) + 1, 1)
        openness = float(np.clip(self._smoothed_open / 0.35, 0.0, 1.0))
        instantaneous_score = 0.10 * openness + 0.45 * motion + 0.30 * velocity + 0.15 * persistence
        self._smoothed_score = self._ema(self._smoothed_score, instantaneous_score)
        metrics = VisualMetrics(
            timestamp=now,
            mouth_open=self._smoothed_open,
            mouth_width=self._smoothed_width,
            motion=motion,
            velocity=velocity,
            persistence=float(persistence),
            visual_score=float(np.clip(self._smoothed_score, 0.0, 1.0)),
        )
        self._history.append(metrics)
        return metrics

    def latest_metrics(self) -> VisualMetrics | None:
        return self._history[-1] if self._history else None

    def score_for_interval(self, start: float, end: float, tolerance: float) -> float:
        """Média temporal das métricas próximas ao período indicado pelo VAD."""
        samples = [
            item.visual_score
            for item in self._history
            if start - tolerance <= item.timestamp <= end + tolerance
        ]
        return float(np.mean(samples)) if samples else 0.0

    def _clear_stale_history(self, now: float) -> None:
        while self._history and now - self._history[0].timestamp > self.history_seconds:
            self._history.popleft()

    def _ema(self, previous: float | None, current: float) -> float:
        return current if previous is None else self.ema_alpha * current + (1.0 - self.ema_alpha) * previous

    def close(self) -> None:
        self._face_landmarker.close()

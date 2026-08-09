"""Detecção local de movimento labial por landmarks faciais."""

from __future__ import annotations

from pathlib import Path
import time

import numpy as np


class LipDetectionError(RuntimeError):
    """Erro ao carregar ou executar o detector facial."""


class LipMovementDetector:
    """Mede a mudança da abertura da boca; não interpreta palavras."""

    def __init__(self, analysis_interval: float = 0.12, movement_threshold: float = 0.012) -> None:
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
        self.movement_threshold = movement_threshold
        self._last_analysis = 0.0
        self._last_opening: float | None = None
        self._last_movement = 0.0
        self._moving = False
        self._last_timestamp_ms = 0

    def update(self, frame: np.ndarray) -> bool:
        """Atualiza o estado, no máximo uma vez por ``analysis_interval``."""
        now = time.monotonic()
        if now - self._last_analysis < self.analysis_interval:
            return self.is_moving()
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
            self._last_opening = None
            self._moving = False
            return False

        landmarks = result.face_landmarks[0]
        # 13/14 são centro superior/inferior; 61/291 normalizam pela largura da boca.
        upper, lower = landmarks[13], landmarks[14]
        left, right = landmarks[61], landmarks[291]
        width = max(float(np.hypot(right.x - left.x, right.y - left.y)), 1e-6)
        opening = float(np.hypot(upper.x - lower.x, upper.y - lower.y)) / width
        moved = self._last_opening is not None and abs(opening - self._last_opening) >= self.movement_threshold
        self._last_opening = opening
        if moved:
            self._last_movement = now
        self._moving = moved
        return self.is_moving()

    def is_moving(self) -> bool:
        """Conserva a confirmação por um curto intervalo entre análises."""
        return self._moving or (time.monotonic() - self._last_movement) <= 0.8

    def close(self) -> None:
        self._face_landmarker.close()

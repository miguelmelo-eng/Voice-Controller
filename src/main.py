"""Integra áudio, webcam e interface da V2 do Voice Controller."""

from __future__ import annotations

from collections import deque
from datetime import datetime
from pathlib import Path
import threading
import time
from collections.abc import Callable
import wave

import numpy as np

from .audio_capture import MicrophoneCapture, MicrophoneError
from .audio_processing import lightly_normalize, measure_audio
from .av_fusion import audio_score, fuse
from .camera import BackgroundCamera, CameraError
from .command_matching import match_command
from .config import (
    AV_SYNC_TOLERANCE_SECONDS,
    AUDIO_METER_UPDATE_SECONDS,
    BLOCK_SIZE,
    DEBUG_AUDIO,
    DEBUG_AV,
    MAX_SPEECH_SECONDS,
    NOISE_REDUCTION,
    POST_BUFFER_MS,
    PRE_BUFFER_MS,
    SAMPLE_RATE,
)
from .interface import VoiceControllerInterface
from .lip_detection import LipDetectionError, LipMovementDetector, VisualMetrics
from .noise_reduction import reduce_noise
from .transcription import Transcriber, TranscriptionError
from .vad import VAD_SETTINGS, VADError, VoiceActivityDetector

TRANSCRIPTION_FILE = Path(__file__).resolve().parent.parent / "transcricao.txt"
RECORDINGS_DIR = Path(__file__).resolve().parent.parent / "recordings"


def append_transcription(text: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    with TRANSCRIPTION_FILE.open("a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {text}\n")


def save_debug_wav(audio: np.ndarray, filename: str) -> None:
    """Salva localmente áudio de diagnóstico, sem imagens ou vídeo."""
    RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
    pcm16 = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(RECORDINGS_DIR / filename), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(pcm16.tobytes())


class VoiceController:
    """Controla recursos em uma thread, deixando o Tkinter responsivo."""

    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._lock = threading.Lock()
        self._event_sink: Callable[..., None] | None = None
        self._active_camera: BackgroundCamera | None = None
        self._active_microphone: MicrophoneCapture | None = None

    def attach_interface(self, ui: VoiceControllerInterface) -> None:
        self._event_sink = ui.post_event

    def _publish(self, event_type: str, **data: object) -> None:
        if self._event_sink is not None:
            self._event_sink(event_type, **data)

    def _status(self, text: str) -> None:
        print(text)
        self._publish("status", text=text.replace("[STATUS] ", ""))

    def start(self) -> None:
        with self._lock:
            if self._worker is not None and self._worker.is_alive():
                return
            self._stop_event.clear()
            self._status("[STATUS] Iniciando...")
            self._worker = threading.Thread(target=self._run, name="voice-controller", daemon=True)
            self._worker.start()

    def stop(self) -> None:
        """Solicita parada; a thread libera microfone e webcam em seguida."""
        self._stop_event.set()
        with self._lock:
            microphone, camera = self._active_microphone, self._active_camera
        if microphone is not None:
            microphone.close()
        if camera is not None:
            camera.close()
        self._status("[STATUS] Parando...")

    def _start_visual(self) -> tuple[BackgroundCamera | None, LipMovementDetector | None]:
        camera: BackgroundCamera | None = None
        detector: LipMovementDetector | None = None
        try:
            detector = LipMovementDetector()
            camera = BackgroundCamera()
            camera.start()
            print("[CAMERA] Webcam iniciada")
            self._publish("camera", state="ativo")
            return camera, detector
        except (CameraError, LipDetectionError) as error:
            print(f"[CAMERA] Indisponível: {error}")
            self._publish("camera", state="indisponível")
            if camera is not None:
                camera.close()
            if detector is not None:
                detector.close()
            return None, None

    def _run(self) -> None:
        camera: BackgroundCamera | None = None
        detector: LipMovementDetector | None = None
        try:
            self._status("[STATUS] Carregando modelos...")
            vad = VoiceActivityDetector(sample_rate=SAMPLE_RATE, config=VAD_SETTINGS)
            transcriber = Transcriber(model_size="small")
            if self._stop_event.is_set():
                return
            camera, detector = self._start_visual()
            with self._lock:
                self._active_camera = camera
            if self._stop_event.is_set():
                return
            self._status("[STATUS] Sistema ligado" if camera is not None else "[STATUS] Operando somente com áudio")
            self._listen(vad, transcriber, camera, detector)
        except (VADError, TranscriptionError) as error:
            self._status(f"[ERRO] {error}")
        finally:
            if detector is not None:
                detector.close()
            if camera is not None:
                camera.close()
            with self._lock:
                self._active_camera = None
                self._active_microphone = None
            self._publish("mic", state="desligado")
            self._publish("camera", state="desligado")
            self._status("[STATUS] Sistema parado")
            self._publish("stopped")

    def _listen(
        self,
        vad: VoiceActivityDetector,
        transcriber: Transcriber,
        camera: BackgroundCamera | None,
        detector: LipMovementDetector | None,
    ) -> None:
        pre_blocks = max(1, -(-PRE_BUFFER_MS * SAMPLE_RATE // (1_000 * BLOCK_SIZE)))
        post_blocks = max(1, -(-POST_BUFFER_MS * SAMPLE_RATE // (1_000 * BLOCK_SIZE)))
        max_blocks = (MAX_SPEECH_SECONDS * SAMPLE_RATE) // BLOCK_SIZE + pre_blocks + post_blocks
        pre_roll: deque[np.ndarray] = deque(maxlen=pre_blocks)
        speech_blocks: list[np.ndarray] = []
        listening = False
        post_remaining: int | None = None
        segment_visual_metrics: list[VisualMetrics] = []
        last_visual_timestamp = 0.0
        vad_started_at = 0.0
        vad_finished_at = 0.0
        last_meter_update = 0.0
        self._status("[STATUS] Aguardando voz...")

        try:
            with MicrophoneCapture(sample_rate=SAMPLE_RATE, block_size=BLOCK_SIZE) as microphone:
                with self._lock:
                    self._active_microphone = microphone
                self._publish("mic", state="ativo")
                for block in microphone.blocks():
                    if self._stop_event.is_set():
                        break

                    now = time.monotonic()
                    if now - last_meter_update >= AUDIO_METER_UPDATE_SECONDS:
                        level = measure_audio(block)
                        self._publish("audio_level", rms=level.rms, peak=level.peak)
                        last_meter_update = now

                    if camera is not None and detector is not None:
                        frame = camera.latest_frame()
                        if frame is not None:
                            try:
                                metrics = detector.update(frame)
                                if metrics is not None and metrics.timestamp > last_visual_timestamp:
                                    last_visual_timestamp = metrics.timestamp
                                    if listening:
                                        segment_visual_metrics.append(metrics)
                                    self._publish("camera", state="falando" if metrics.motion >= 0.35 else "ativo")
                                    if DEBUG_AV:
                                        print(
                                            "[VISUAL] "
                                            f"mouth_open: {metrics.mouth_open:.2f} "
                                            f"mouth_width: {metrics.mouth_width:.2f} "
                                            f"motion: {metrics.motion:.2f} "
                                            f"velocity: {metrics.velocity:.2f} "
                                            f"visual_score: {metrics.visual_score:.2f}"
                                        )
                            except LipDetectionError as error:
                                print(f"[CAMERA] Análise interrompida: {error}")
                                self._publish("camera", state="indisponível")
                                detector.close()
                                detector = None
                                camera.close()
                                camera = None

                    result = vad.process(block)
                    started_new_segment = False
                    pre_roll.append(block)
                    if result.started and not listening:
                        started_new_segment = True
                        listening = True
                        vad_started_at = time.monotonic()
                        segment_visual_metrics = []
                        latest_metrics = detector.latest_metrics() if detector is not None else None
                        if latest_metrics is not None:
                            segment_visual_metrics.append(latest_metrics)
                        speech_blocks = list(pre_roll)
                        post_remaining = None
                        print("[OUVINDO]")
                        print("[VAD] fala detectada")
                        self._status("[STATUS] Ouvindo")
                        self._publish("mic", state="falando")
                    if not listening:
                        continue
                    if not started_new_segment:
                        speech_blocks.append(block)

                    if result.started and post_remaining is not None:
                        post_remaining = None
                        print("[VAD] fala retomada")
                    elif result.finished and post_remaining is None:
                        post_remaining = post_blocks
                        vad_finished_at = time.monotonic()
                        print("[VAD] fala encerrada")
                    elif post_remaining is not None:
                        post_remaining -= 1

                    if post_remaining is None and len(speech_blocks) < max_blocks:
                        continue

                    audio = np.concatenate(speech_blocks)
                    listening = False
                    speech_blocks = []
                    post_remaining = None
                    vad.reset()
                    if not vad_finished_at:
                        vad_finished_at = time.monotonic()
                    min_speech_samples = (VAD_SETTINGS.min_speech_duration_ms * SAMPLE_RATE) // 1_000
                    if len(audio) < min_speech_samples or self._stop_event.is_set():
                        continue

                    self._status("[STATUS] Processando...")
                    print("[PROCESSANDO]")
                    try:
                        raw_audio = np.ascontiguousarray(audio, dtype=np.float32)
                        if DEBUG_AUDIO:
                            save_debug_wav(raw_audio, "debug_raw.wav")
                            print("[RAW] arquivo salvo")
                        whisper_audio, features = lightly_normalize(raw_audio)
                        if features.clipping:
                            print("[AUDIO] possível clipping; normalização não aplicada")
                        elif features.applied_gain > 1.0 and DEBUG_AUDIO:
                            print(f"[AUDIO] normalização leve: x{features.applied_gain:.2f}")
                        whisper_audio = reduce_noise(whisper_audio, SAMPLE_RATE) if NOISE_REDUCTION else whisper_audio
                        if NOISE_REDUCTION and DEBUG_AUDIO:
                            save_debug_wav(whisper_audio, "debug_filtered.wav")
                            print("[FILTERED] arquivo salvo")
                        print(f"[DURAÇÃO] {len(whisper_audio) / SAMPLE_RATE:.2f}s")
                        synchronized_scores = [
                            metric.visual_score
                            for metric in segment_visual_metrics
                            if vad_started_at - AV_SYNC_TOLERANCE_SECONDS
                            <= metric.timestamp
                            <= vad_finished_at + AV_SYNC_TOLERANCE_SECONDS
                        ]
                        visual_score = float(np.mean(synchronized_scores)) if synchronized_scores else 0.0
                        av_fusion = fuse(audio_score(whisper_audio), visual_score)
                        print(av_fusion.message)
                        if DEBUG_AV:
                            print(f"[AUDIO SCORE] {av_fusion.audio_score:.2f}")
                            print(f"[VISUAL SCORE] {av_fusion.visual_score:.2f}")
                            print(f"[AV SCORE] {av_fusion.final_score:.2f}")
                        text = transcriber.transcribe(whisper_audio, SAMPLE_RATE)
                    except (OSError, RuntimeError, TranscriptionError) as error:
                        print(f"[ERRO] {error}")
                    else:
                        print(f"[TRANSCRIÇÃO] {text or '(vazia)'}")
                        if text:
                            append_transcription(text)
                            command_match = match_command(text, threshold=av_fusion.command_threshold)
                            fusion = fuse(av_fusion.audio_score, av_fusion.visual_score, command_match.similarity)
                            candidate = command_match.command or "nenhum candidato"
                            confidence = round(command_match.similarity * 100)
                            suffix = "" if command_match.is_confident else " - abaixo do limiar"
                            print(f"[MATCH] {candidate} ({confidence}%){suffix}")
                            self._publish("transcription", text=text)
                            self._publish(
                                "scores",
                                audio=fusion.audio_score,
                                visual=fusion.visual_score,
                                text=fusion.text_score,
                                final=fusion.final_score,
                            )
                            self._publish("command", command=f"{candidate} ({confidence}%)")
                            self._status("[STATUS] Transcrição concluída")
                    self._publish("mic", state="ativo")
                    self._status("[STATUS] Aguardando voz...")
        except MicrophoneError as error:
            self._publish("mic", state="erro")
            self._status(f"[ERRO] {error}")
        except VADError as error:
            self._status(f"[ERRO] {error}")
        finally:
            with self._lock:
                self._active_microphone = None


def main() -> int:
    controller = VoiceController()
    try:
        ui = VoiceControllerInterface(controller.start, controller.stop, controller.stop)
    except Exception as error:
        print(f"[ERRO] Não foi possível iniciar a interface: {error}")
        return 1
    controller.attach_interface(ui)
    ui.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Integra áudio, webcam e interface da V2 do Voice Controller."""

from __future__ import annotations

from collections import deque
from datetime import datetime
from pathlib import Path
import threading
import wave

import numpy as np

from .audio_capture import MicrophoneCapture, MicrophoneError
from .camera import BackgroundCamera, CameraError
from .interface import VoiceControllerInterface
from .lip_detection import LipDetectionError, LipMovementDetector
from .transcription import Transcriber, TranscriptionError
from .vad import VADError, VoiceActivityDetector

SAMPLE_RATE = 16_000
BLOCK_SIZE = 512
MAX_SPEECH_SECONDS = 20
MIN_SPEECH_SECONDS = 0.35
PRE_ROLL_MS = 320
POST_ROLL_MS = 640
TRANSCRIPTION_FILE = Path(__file__).resolve().parent.parent / "transcricao.txt"
DEBUG_RECORDING_FILE = Path(__file__).resolve().parent.parent / "recordings" / "debug.wav"


def append_transcription(text: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    with TRANSCRIPTION_FILE.open("a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {text}\n")


def save_debug_wav(audio: np.ndarray) -> None:
    """Salva localmente o áudio mono enviado ao Whisper para diagnóstico."""
    DEBUG_RECORDING_FILE.parent.mkdir(parents=True, exist_ok=True)
    pcm16 = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(DEBUG_RECORDING_FILE), "wb") as wav_file:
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
        self._ui: VoiceControllerInterface | None = None

    def attach_interface(self, ui: VoiceControllerInterface) -> None:
        self._ui = ui

    def _status(self, text: str) -> None:
        print(text)
        if self._ui is not None:
            self._ui.set_status(text.replace("[STATUS] ", ""))

    def toggle(self, enabled: bool) -> None:
        if enabled:
            with self._lock:
                if self._worker is not None and self._worker.is_alive():
                    return
                self._stop_event.clear()
                self._worker = threading.Thread(target=self._run, name="voice-controller", daemon=True)
                self._worker.start()
        else:
            self.stop()

    def stop(self) -> None:
        """Solicita parada; a thread libera microfone e webcam em seguida."""
        self._stop_event.set()
        worker = self._worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=2.0)
        self._status("[STATUS] Sistema desligado")

    def _start_visual(self) -> tuple[BackgroundCamera | None, LipMovementDetector | None]:
        camera: BackgroundCamera | None = None
        detector: LipMovementDetector | None = None
        try:
            detector = LipMovementDetector()
            camera = BackgroundCamera()
            camera.start()
            print("[CAMERA] Webcam iniciada")
            return camera, detector
        except (CameraError, LipDetectionError) as error:
            print(f"[CAMERA] Indisponível: {error}")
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
            vad = VoiceActivityDetector(sample_rate=SAMPLE_RATE)
            transcriber = Transcriber(model_size="small")
            if self._stop_event.is_set():
                return
            camera, detector = self._start_visual()
            self._status("[STATUS] Sistema ligado")
            self._listen(vad, transcriber, camera, detector)
        except (VADError, TranscriptionError) as error:
            self._status(f"[ERRO] {error}")
        finally:
            if detector is not None:
                detector.close()
            if camera is not None:
                camera.close()

    def _listen(
        self,
        vad: VoiceActivityDetector,
        transcriber: Transcriber,
        camera: BackgroundCamera | None,
        detector: LipMovementDetector | None,
    ) -> None:
        pre_blocks = max(1, -(-PRE_ROLL_MS * SAMPLE_RATE // (1_000 * BLOCK_SIZE)))
        post_blocks = max(1, -(-POST_ROLL_MS * SAMPLE_RATE // (1_000 * BLOCK_SIZE)))
        max_blocks = (MAX_SPEECH_SECONDS * SAMPLE_RATE) // BLOCK_SIZE + pre_blocks + post_blocks
        pre_roll: deque[np.ndarray] = deque(maxlen=pre_blocks)
        speech_blocks: list[np.ndarray] = []
        listening = False
        post_remaining: int | None = None
        visual_confirmed = False
        previous_lip_state = False
        self._status("[STATUS] Aguardando voz...")

        try:
            with MicrophoneCapture(sample_rate=SAMPLE_RATE, block_size=BLOCK_SIZE) as microphone:
                for block in microphone.blocks():
                    if self._stop_event.is_set():
                        break

                    if camera is not None and detector is not None:
                        frame = camera.latest_frame()
                        if frame is not None:
                            try:
                                lips_moving = detector.update(frame)
                                if lips_moving and not previous_lip_state:
                                    print("[CAMERA] Movimento labial detectado")
                                previous_lip_state = lips_moving
                                if listening:
                                    visual_confirmed = visual_confirmed or lips_moving
                            except LipDetectionError as error:
                                print(f"[CAMERA] Análise interrompida: {error}")
                                detector.close()
                                detector = None
                                camera.close()
                                camera = None

                    result = vad.process(block)
                    pre_roll.append(block)
                    if result.started and not listening:
                        listening = True
                        visual_confirmed = False
                        speech_blocks = list(pre_roll)
                        post_remaining = None
                        print("[OUVINDO]")
                    if not listening:
                        continue
                    if not result.started:
                        speech_blocks.append(block)

                    if result.finished and post_remaining is None:
                        post_remaining = post_blocks
                    elif post_remaining is not None:
                        post_remaining -= 1

                    if post_remaining is None and len(speech_blocks) < max_blocks:
                        continue

                    audio = np.concatenate(speech_blocks)
                    listening = False
                    speech_blocks = []
                    post_remaining = None
                    vad.reset()
                    if len(audio) < int(MIN_SPEECH_SECONDS * SAMPLE_RATE) or self._stop_event.is_set():
                        continue

                    if visual_confirmed:
                        print("[AV] Fala confirmada visualmente")
                    else:
                        print("[AV] Voz detectada sem confirmação visual")
                    print("[PROCESSANDO]")
                    try:
                        whisper_audio = np.ascontiguousarray(audio, dtype=np.float32)
                        save_debug_wav(whisper_audio)
                        print(f"[ÁUDIO] Duração capturada: {len(whisper_audio) / SAMPLE_RATE:.2f} s")
                        text = transcriber.transcribe(whisper_audio, SAMPLE_RATE)
                    except (OSError, RuntimeError, TranscriptionError) as error:
                        print(f"[ERRO] {error}")
                    else:
                        print(f"[TRANSCRIÇÃO] {text or '(vazia)'}")
                        if text:
                            append_transcription(text)
                    self._status("[STATUS] Aguardando voz...")
        except MicrophoneError as error:
            self._status(f"[ERRO] {error}")
        except VADError as error:
            self._status(f"[ERRO] {error}")


def main() -> int:
    controller = VoiceController()
    try:
        ui = VoiceControllerInterface(controller.toggle, controller.stop)
    except Exception as error:
        print(f"[ERRO] Não foi possível iniciar a interface: {error}")
        return 1
    controller.attach_interface(ui)
    ui.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Ponto de entrada do Voice Controller V1."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np

from .audio_capture import MicrophoneCapture, MicrophoneError
from .noise_reduction import reduce_noise
from .transcription import Transcriber, TranscriptionError
from .vad import VADError, VoiceActivityDetector

SAMPLE_RATE = 16_000
MAX_SPEECH_SECONDS = 20
MIN_SPEECH_SECONDS = 0.35
TRANSCRIPTION_FILE = Path(__file__).resolve().parent.parent / "transcricao.txt"


def append_transcription(text: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    with TRANSCRIPTION_FILE.open("a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {text}\n")


def main() -> int:
    try:
        vad = VoiceActivityDetector(sample_rate=SAMPLE_RATE)
        transcriber = Transcriber()
    except (VADError, TranscriptionError) as error:
        print(f"[ERRO] {error}")
        return 1

    print("[STATUS] Sistema iniciado")
    print("[STATUS] Aguardando voz...")
    speech_blocks: list[np.ndarray] = []
    listening = False
    max_blocks = (MAX_SPEECH_SECONDS * SAMPLE_RATE) // 512

    try:
        with MicrophoneCapture(sample_rate=SAMPLE_RATE, block_size=512) as microphone:
            for block in microphone.blocks():
                result = vad.process(block)
                if result.started and not listening:
                    listening = True
                    speech_blocks = [block]
                    print("[OUVINDO] ...")
                    continue
                if not listening:
                    continue

                speech_blocks.append(block)
                if not result.finished and len(speech_blocks) < max_blocks:
                    continue

                audio = np.concatenate(speech_blocks)
                listening = False
                speech_blocks = []
                vad.reset()
                if len(audio) < int(MIN_SPEECH_SECONDS * SAMPLE_RATE):
                    print("[STATUS] Aguardando voz...")
                    continue

                print("[PROCESSANDO] ...")
                try:
                    text = transcriber.transcribe(reduce_noise(audio, SAMPLE_RATE), SAMPLE_RATE)
                except (RuntimeError, TranscriptionError) as error:
                    print(f"[ERRO] {error}")
                else:
                    if text:
                        append_transcription(text)
                        print(f"[TRANSCRIÇÃO] {text}")
                    else:
                        print("[STATUS] Nenhuma fala reconhecida.")
                print("[STATUS] Aguardando voz...")
    except MicrophoneError as error:
        print(f"[ERRO] {error}")
        return 1
    except VADError as error:
        print(f"[ERRO] {error}")
        return 1
    except KeyboardInterrupt:
        print("\n[STATUS] Sistema encerrado")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

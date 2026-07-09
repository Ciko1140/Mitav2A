import wave
from pathlib import Path

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

from config import MIC_DEVICE_ID, RECORD_SECONDS, SAMPLE_RATE, WHISPER_MODEL_SIZE


TEMP_AUDIO_PATH = Path("voice/temp_input.wav")

_whisper_model = None


def get_whisper_model():
    global _whisper_model

    if _whisper_model is None:
        print("[STT] Loading Whisper model...")
        _whisper_model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device="cpu",
            compute_type="int8"
        )
        print("[STT] Whisper model siap.")

    return _whisper_model


def record_audio():
    print(f"[STT] Mita mendengar selama {RECORD_SECONDS} detik... bicara sekarang.")

    audio = sd.rec(
        int(RECORD_SECONDS * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=MIC_DEVICE_ID
    )

    sd.wait()

    audio = np.squeeze(audio)
    audio_int16 = np.int16(audio * 32767)

    TEMP_AUDIO_PATH.parent.mkdir(parents=True, exist_ok=True)

    with wave.open(str(TEMP_AUDIO_PATH), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(audio_int16.tobytes())

    print("[STT] Rekaman selesai.")
    return TEMP_AUDIO_PATH


def transcribe_audio(audio_path):
    model = get_whisper_model()

    segments, info = model.transcribe(
        str(audio_path),
        language="id",
        beam_size=5,
        vad_filter=False
    )

    texts = []

    for segment in segments:
        text = segment.text.strip()
        if text:
            texts.append(text)

    return " ".join(texts).strip()


def listen_and_transcribe():
    audio_path = record_audio()
    text = transcribe_audio(audio_path)
    return text.strip()
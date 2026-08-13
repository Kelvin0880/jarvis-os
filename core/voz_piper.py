"""
Backend de voz: Piper.
Autor: Kelvin Gomez

Motor de respaldo — rápido y liviano, corre bien en CPU. Se usa si
XTTSv2 (core/voz_xtts.py) no está disponible o resulta demasiado
lento en esta máquina (ver decisión en README, Fase C).
"""

import numpy as np
from piper.voice import PiperVoice

import config

_voice: PiperVoice | None = None


def _model_path():
    onnx = config.TTS_VOICES_DIR / f"{config.TTS_VOICE}.onnx"
    if not onnx.exists():
        raise FileNotFoundError(
            f"No se encontró la voz '{config.TTS_VOICE}' en {config.TTS_VOICES_DIR}.\n"
            f"Descárgala con: python -m piper.download_voices {config.TTS_VOICE} "
            f"--download-dir {config.TTS_VOICES_DIR}"
        )
    return onnx


def _get_voice() -> PiperVoice:
    global _voice
    if _voice is None:
        print(f"[voz_piper] cargando voz '{config.TTS_VOICE}'...")
        _voice = PiperVoice.load(_model_path())
        print("[voz_piper] voz lista.")
    return _voice


def preload() -> None:
    """Carga el modelo en memoria de antemano (lo llama el HUD al arrancar)."""
    _get_voice()


def synthesize(text: str) -> tuple[np.ndarray, int]:
    """Sintetiza texto y devuelve (audio float32 mono, sample_rate). No reproduce."""
    voice = _get_voice()
    chunks = list(voice.synthesize(text))
    if not chunks:
        return np.zeros(0, dtype=np.float32), voice.config.sample_rate
    audio = np.concatenate([c.audio_float_array for c in chunks])
    return audio.astype(np.float32), chunks[0].sample_rate


def synthesize_stream(text: str):
    """
    Generador: entrega (audio_chunk float32, sample_rate) a medida que
    Piper los va produciendo (internamente, uno por frase), en vez de
    esperar a tener el parrafo completo. Lo usa voice_output.speak()
    para que Jarvis empiece a hablar apenas la primera frase esta
    lista, no cuando termina de sintetizar todo el texto.
    """
    voice = _get_voice()
    for chunk in voice.synthesize(text):
        yield chunk.audio_float_array.astype(np.float32), chunk.sample_rate

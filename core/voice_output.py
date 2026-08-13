"""
Boca de JARVIS OS — TTS local.
Autor: Kelvin Gomez

Despachador: el motor real (XTTSv2 neuronal o Piper) se elige con
config.TTS_ENGINE. El resto del proyecto llama a speak()/synthesize()
sin saber cuál está activo — cambiar de motor es cambiar una línea
en config.py, no tocar código.
"""

import numpy as np
import sounddevice as sd

import config

if config.TTS_ENGINE == "xtts":
    from core import voz_xtts as _motor
else:
    from core import voz_piper as _motor


def preload() -> None:
    """Carga el modelo en memoria de antemano. Lo llama el HUD al arrancar,
    para que la primera frase que digas no pague el costo de cargar
    el modelo desde disco."""
    _motor.preload()


def synthesize(text: str) -> tuple[np.ndarray, int]:
    """Sintetiza texto y devuelve (audio float32 mono, sample_rate). No reproduce."""
    return _motor.synthesize(text)


def speak(text: str) -> None:
    """
    Sintetiza texto y lo reproduce por el altavoz por defecto.

    Si el motor activo ofrece synthesize_stream(), se reproduce por
    partes a medida que se van generando (Jarvis empieza a hablar
    apenas la primera frase está lista, sin esperar el párrafo
    completo). Si no, se sintetiza todo de una vez (comportamiento
    de XTTS, que no ofrece streaming).
    """
    if not text.strip():
        return
    if hasattr(_motor, "synthesize_stream"):
        _speak_streaming(text)
        return
    audio, sample_rate = synthesize(text)
    if audio.size == 0:
        return
    sd.play(audio, samplerate=sample_rate)
    sd.wait()


def _speak_streaming(text: str) -> None:
    """Reproduce cada trozo de audio apenas llega, en un stream continuo."""
    stream: sd.OutputStream | None = None
    try:
        for audio_chunk, sample_rate in _motor.synthesize_stream(text):
            if audio_chunk.size == 0:
                continue
            if stream is None:
                stream = sd.OutputStream(samplerate=sample_rate, channels=1, dtype="float32")
                stream.start()
            stream.write(audio_chunk)
    finally:
        if stream is not None:
            stream.stop()
            stream.close()


def play_ack() -> None:
    """
    Beep corto e inmediato: confirma que Jarvis escuchó y ya está
    procesando, mientras el enrutador decide qué skill correr. No usa
    síntesis de voz — sería justo la latencia que esto busca evitar.
    No bloquea: se reproduce en paralelo mientras el llamador sigue.
    Igual para los dos motores: no depende de cuál esté activo.
    """
    sr = 22050
    duracion = 0.08
    frecuencia = 880
    t = np.linspace(0, duracion, int(sr * duracion), endpoint=False)
    onda = 0.2 * np.sin(2 * np.pi * frecuencia * t)

    # fade breve en los bordes para evitar un "click" audible
    borde = int(sr * 0.01)
    if borde > 0:
        onda[:borde] *= np.linspace(0, 1, borde)
        onda[-borde:] *= np.linspace(1, 0, borde)

    sd.play(onda.astype(np.float32), samplerate=sr)

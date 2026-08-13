"""
Backend de voz: XTTSv2 (Coqui TTS), neuronal, con clonación de voz.
Autor: Kelvin Gomez

Motor principal si la latencia medida en esta máquina resulta
aceptable (ver decisión en README, Fase C — si no, el respaldo es
Piper, ver core/voz_piper.py).

Clonación de voz: dejá un .wav de ~5 segundos, voz clara, sin ruido
de fondo, en vault/voces/. Se usa el primero que encuentre (orden
alfabético). Sin ningún .wav ahí, usa un locutor de referencia que
ya trae el modelo.
"""

import numpy as np

import config

_tts = None


def _buscar_wav_referencia() -> str | None:
    if not config.XTTS_VOCES_DIR.exists():
        return None
    wavs = sorted(config.XTTS_VOCES_DIR.glob("*.wav"))
    return str(wavs[0]) if wavs else None


def _get_tts():
    global _tts
    if _tts is None:
        import torch
        from TTS.api import TTS

        usar_gpu = config.XTTS_USE_GPU and torch.cuda.is_available()
        print(f"[voz_xtts] cargando {config.XTTS_MODEL} ({'GPU' if usar_gpu else 'CPU'})...")
        _tts = TTS(model_name=config.XTTS_MODEL, progress_bar=False, gpu=usar_gpu)
        print("[voz_xtts] modelo listo.")
    return _tts


def preload() -> None:
    """Carga el modelo en memoria de antemano (lo llama el HUD al arrancar)."""
    _get_tts()


def synthesize(text: str) -> tuple[np.ndarray, int]:
    """Sintetiza texto y devuelve (audio float32 mono, sample_rate). No reproduce."""
    tts = _get_tts()
    wav_referencia = _buscar_wav_referencia()

    kwargs = {"text": text, "language": config.XTTS_LANGUAGE}
    if wav_referencia:
        kwargs["speaker_wav"] = wav_referencia
    else:
        hablantes = getattr(tts, "speakers", None)
        if hablantes:
            kwargs["speaker"] = hablantes[0]

    audio = tts.tts(**kwargs)
    audio_np = np.asarray(audio, dtype=np.float32)
    sample_rate = tts.synthesizer.output_sample_rate
    return audio_np, sample_rate

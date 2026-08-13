"""
Prueba automática del streaming de voz (Fase C).

Dos partes:
1. voz_piper.synthesize_stream() realmente entrega más de un trozo
   para un texto multi-frase, y concatenados dan el mismo audio que
   synthesize() (no streaming).
2. voice_output._speak_streaming() abre/escribe/cierra el stream de
   salida correctamente — se verifica con un OutputStream falso, sin
   tocar el hardware de audio real.
"""

import numpy as np

import config
from core import voice_output, voz_piper


def probar_generador_de_chunks():
    texto = "Hola Kelvin. Este es un mensaje con varias frases. Cada una debería llegar por separado."

    trozos = list(voz_piper.synthesize_stream(texto))
    audio_no_streaming, sr_no_streaming = voz_piper.synthesize(texto)

    print(f"  trozos entregados: {len(trozos)}")
    assert len(trozos) >= 2, "se esperaban varios trozos para un texto multi-frase"

    audio_streaming = np.concatenate([a for a, _sr in trozos])
    for _a, sr in trozos:
        assert sr == sr_no_streaming, "sample rate inconsistente entre trozos"

    diff = abs(len(audio_streaming) - len(audio_no_streaming))
    print(f"  muestras streaming: {len(audio_streaming)}, no-streaming: {len(audio_no_streaming)}, diff: {diff}")
    assert diff < sr_no_streaming, "el audio concatenado por streaming difiere demasiado del no-streaming"
    print("  OK: generador de chunks entrega audio equivalente, por partes.")


def probar_speak_streaming_con_stream_falso(monkeypatch):
    llamadas = {"start": 0, "write": 0, "stop": 0, "close": 0}

    class FalsoOutputStream:
        def __init__(self, samplerate, channels, dtype):
            self.samplerate = samplerate
            self.channels = channels
            self.dtype = dtype

        def start(self):
            llamadas["start"] += 1

        def write(self, chunk):
            assert isinstance(chunk, np.ndarray)
            llamadas["write"] += 1

        def stop(self):
            llamadas["stop"] += 1

        def close(self):
            llamadas["close"] += 1

    monkeypatch.setattr(voice_output.sd, "OutputStream", FalsoOutputStream)

    voice_output.speak("Hola. Probando el stream falso.")

    print(f"  llamadas al stream falso: {llamadas}")
    assert llamadas["start"] == 1, "el stream debe abrirse una sola vez"
    assert llamadas["write"] >= 2, "se esperaban varias escrituras (una por frase)"
    assert llamadas["stop"] == 1 and llamadas["close"] == 1, "el stream debe cerrarse siempre"
    print("  OK: _speak_streaming abre una vez, escribe por partes, cierra siempre.")


class _MonkeyPatchManual:
    """Monkeypatch mínimo sin pytest, para correr este archivo como script suelto."""

    def __init__(self):
        self._original = None
        self._objeto = None
        self._atributo = None

    def setattr(self, objeto, atributo, valor):
        self._objeto = objeto
        self._atributo = atributo
        self._original = getattr(objeto, atributo)
        setattr(objeto, atributo, valor)

    def deshacer(self):
        if self._objeto is not None:
            setattr(self._objeto, self._atributo, self._original)


def main():
    print(f"Motor de voz activo: {config.TTS_ENGINE}")
    if config.TTS_ENGINE != "piper":
        print("Esta prueba está pensada para el motor Piper (el activo). Se omite.")
        return

    print("\n[1/2] Generador de chunks (voz_piper.synthesize_stream)")
    probar_generador_de_chunks()

    print("\n[2/2] voice_output._speak_streaming con stream falso")
    mp = _MonkeyPatchManual()
    try:
        probar_speak_streaming_con_stream_falso(mp)
    finally:
        mp.deshacer()

    print("\nTODO OK.")


if __name__ == "__main__":
    main()

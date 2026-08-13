"""
Prueba automática del pipeline de voz (Paso 2), sin micrófono humano.

Genera audio con Piper (boca), lo remuestrea a 16kHz y se lo pasa
a faster-whisper (oídos) para verificar que el circuito completo
funciona antes de depender de una persona hablándole al micrófono.
"""

import numpy as np

import config
from core import voice_input, voice_output


def _resample(audio: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    duration = len(audio) / sr_in
    n_out = int(duration * sr_out)
    x_old = np.linspace(0, duration, num=len(audio), endpoint=False)
    x_new = np.linspace(0, duration, num=n_out, endpoint=False)
    return np.interp(x_new, x_old, audio).astype(np.float32)


def main():
    frases = [
        "Hola Jarvis, activa el modo de prueba.",
        "Dame el resumen de la mañana.",
        "Cuál es mi plan de hoy.",
    ]

    ok = 0
    for texto_in in frases:
        audio, sr = voice_output.synthesize(texto_in)
        audio_16k = _resample(audio, sr, config.SAMPLE_RATE)
        texto_out = voice_input.transcribe_array(audio_16k)

        print(f"  dije:      {texto_in}")
        print(f"  entendido: {texto_out}")
        match = texto_in.strip(".,?¿").lower() in texto_out.strip(".,?¿").lower() \
            or texto_out.strip(".,?¿").lower() in texto_in.strip(".,?¿").lower()
        print(f"  match aproximado: {'SI' if match else 'revisar manualmente'}")
        print("-" * 60)
        if texto_out.strip():
            ok += 1

    print(f"\n{ok}/{len(frases)} frases transcritas con contenido no vacío.")


if __name__ == "__main__":
    main()

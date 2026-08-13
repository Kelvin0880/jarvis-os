"""
Prueba de PushToTalkRecorder contra el micrófono REAL de la máquina,
disparando start/stop directamente (sin simular la tecla a nivel de
sistema operativo, para no interferir con la ventana enfocada).

Graba ~3 segundos de audio ambiente real y lo transcribe. El objetivo
no es el contenido (puede ser silencio), sino confirmar que:
  - sounddevice abre el stream del micrófono sin error
  - el buffer se arma y concatena bien
  - faster-whisper recibe el array y no explota
"""

import time

import config
from core.voice_input import PushToTalkRecorder, has_microphone


def main():
    print(f"micrófono detectado: {has_microphone()}")

    resultado = {}

    def on_transcript(texto):
        resultado["texto"] = texto

    rec = PushToTalkRecorder(on_transcript)

    print("iniciando grabación real de 3s (audio ambiente)...")
    rec._start_recording()
    time.sleep(3)
    rec._stop_recording()

    print(f"frames capturados: {'texto' in resultado}")
    print(f'transcripción: "{resultado.get("texto", "")}"')
    print("OK: el pipeline de captura + transcripción no se rompió.")


if __name__ == "__main__":
    main()

"""
Demo interactivo de la Pieza 3 (voz local) — Paso 2.
Autor: Kelvin Gomez

Mantén presionada la BARRA ESPACIADORA, habla, suéltala.
Jarvis transcribe lo que dijiste y te lo repite en voz alta
para que confirmes que te escucha bien. ESC para salir.

Esta es la única parte del Paso 2 que no pude probar yo mismo:
necesita tu voz real y tu mano en el teclado. Todo lo demás
(micrófono, captura de audio, whisper, piper, altavoz) ya
quedó validado por separado antes de este script.
"""

from core.voice_input import PushToTalkRecorder, has_microphone
from core.voice_output import speak


def on_transcript(texto: str) -> None:
    if not texto.strip():
        print("(no se entendió nada, prueba de nuevo)")
        speak("No se escuchó nada.")
        return
    speak(f"Se escuchó: {texto}")


def main() -> None:
    if not has_microphone():
        print("No se detectó ningún micrófono. Revisa la conexión y vuelve a intentar.")
        return

    print("=" * 60)
    print("JARVIS OS — prueba de voz (Paso 2)")
    print("Mantén presionada la BARRA ESPACIADORA y habla.")
    print("Suéltala para que transcriba y te conteste.")
    print("ESC para salir.")
    print("=" * 60)

    recorder = PushToTalkRecorder(on_transcript)
    recorder.run_forever()


if __name__ == "__main__":
    main()

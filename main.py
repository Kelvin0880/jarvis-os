"""
JARVIS OS — punto de entrada
Autor: Kelvin Gomez

Arranca las 3 piezas ya conectadas: voz (oídos/boca), el
enrutador (cerebro) y la memoria (vault, dentro de skills/vault.py).
El HUD (la cara) se abre por separado con hud/dashboard.py.

Mantén presionada la BARRA ESPACIADORA para hablar. Suéltala para
que Jarvis entienda, actúe sobre el vault y te conteste en voz alta.
ESC para salir.
"""

import config
from core.router import enrutar
from core.voice_input import PushToTalkRecorder, has_microphone
from core.voice_output import speak


def on_transcript(texto: str) -> None:
    print(f'[tú]     {texto}')
    respuesta = enrutar(texto)
    print(f'[jarvis] {respuesta}')
    speak(respuesta)


def main() -> None:
    if not has_microphone():
        print("No se detectó ningún micrófono. Revisa la conexión y vuelve a intentar.")
        return

    print("=" * 60)
    print("JARVIS OS")
    print(f"Vault en: {config.VAULT_DIR}")
    print("Mantén presionada la BARRA ESPACIADORA y habla.")
    print("Suéltala para que Jarvis entienda, actúe y te conteste.")
    print("ESC para salir.")
    print("=" * 60)

    recorder = PushToTalkRecorder(on_transcript)
    recorder.run_forever()


if __name__ == "__main__":
    main()

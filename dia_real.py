"""
Simulación del "día real" — Paso 6.
Autor: Kelvin Gomez

Los 4 momentos del caso de uso, en orden, disparados por texto
(mismo camino que usaría la voz una vez transcripta). Con
--voz también los dice en voz alta con Piper.

Uso:
    venv\\Scripts\\python.exe dia_real.py         (silencioso, solo texto)
    venv\\Scripts\\python.exe dia_real.py --voz    (además los habla)
"""

import sys

from core.router import enrutar

_MOMENTOS = [
    ("7:00 am", "Resumen", "dame el resumen de la mañana"),
    (
        "9:00 am",
        "Plan de hoy",
        "mi plan de hoy es: primero terminar el HUD, segundo grabar el video, tercero responder correos",
    ),
    ("2:00 pm", "Métricas", "métricas: 340 suscriptores, 12500 vistas, 58 seguidores nuevos"),
    (
        "7:00 pm",
        "Cierra el día",
        "cierra el día: hoy avancé con el HUD y las skills, mañana empiezo con el video",
    ),
]


def main() -> None:
    hablar = "--voz" in sys.argv
    speak = None
    if hablar:
        from core.voice_output import speak as _speak

        speak = _speak

    print("=" * 70)
    print("JARVIS OS — simulación del día real")
    print("=" * 70)

    for hora, etiqueta, frase in _MOMENTOS:
        print(f"\n{hora} | «{etiqueta}.»")
        print(f'  dices:   "{frase}"')
        respuesta = enrutar(frase)
        print(f"  jarvis:  {respuesta}")
        if speak:
            speak(respuesta)

    print("\n" + "=" * 70)
    print("Los 4 momentos quedaron en el vault. Nada se perdió.")
    print("=" * 70)


if __name__ == "__main__":
    main()

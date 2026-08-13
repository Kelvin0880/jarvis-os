"""
Skill: workspace
Autor: Kelvin Gomez

Propósito único: abrir programas de tu entorno de trabajo. Usa
subprocess para lanzar procesos locales — nunca ejecuta nada que no
esté explícitamente en config.PROGRAMAS, así una transcripción mal
entendida no puede terminar corriendo algo arbitrario.

"godot" y "servidor" vienen como plantillas sin ruta real en
config.py — completalas cuando los tengas instalados.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import config

# En Windows, .cmd/.bat (como el lanzador de VS Code) no se pueden
# ejecutar directamente vía CreateProcess (shell=False): hace falta
# pasar por el intérprete de comandos. El comando sale de
# config.PROGRAMAS (fijo, nuestro), nunca de texto de voz sin
# validar, así que shell=True acá no abre una puerta de inyección.
_USAR_SHELL = sys.platform == "win32"


def _abrir(nombre_programa: str, comando: list[str]) -> str:
    ejecutable = comando[0]
    existe = shutil.which(ejecutable) is not None or Path(ejecutable).exists()
    if not existe:
        return (
            f'No encontré "{ejecutable}" para abrir {nombre_programa}. '
            f"Revisá la ruta en config.PROGRAMAS['{nombre_programa}']."
        )
    try:
        subprocess.Popen(comando, shell=_USAR_SHELL)
        return f"Abriendo {nombre_programa}."
    except Exception as e:
        return f"No pude abrir {nombre_programa}: {type(e).__name__}: {e}"


def run(texto: str) -> str:
    texto_low = texto.lower()
    for nombre, datos in config.PROGRAMAS.items():
        if any(alias in texto_low for alias in datos["alias"]):
            return _abrir(nombre, datos["comando"])

    disponibles = ", ".join(config.PROGRAMAS.keys())
    return f"No reconocí qué programa abrir. Los configurados son: {disponibles}."

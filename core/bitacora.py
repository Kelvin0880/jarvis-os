"""
Bitácora de interacciones.
Autor: Kelvin Gomez

Cada pedido que pasa por el enrutador queda registrado acá, un
archivo por día en vault/crudo/. Es lo que la skill `reflexion` lee
al "cerrar el día" para encontrar correcciones que convertir en
reglas nuevas (ver core/instrucciones.py). Sin esta bitácora, no
habría nada que analizar al final del día.
"""

from datetime import date, datetime
from pathlib import Path

import config


def _ruta_de_hoy() -> Path:
    config.VAULT_CRUDO.mkdir(parents=True, exist_ok=True)
    return config.VAULT_CRUDO / f"bitacora_{date.today().isoformat()}.md"


def registrar(texto_usuario: str, nombre_skill: str, respuesta: str) -> None:
    ruta = _ruta_de_hoy()
    if not ruta.exists():
        ruta.write_text(f"# Bitácora del {date.today().isoformat()}\n\n", encoding="utf-8")

    hora = datetime.now().strftime("%H:%M:%S")
    texto_plano = texto_usuario.replace('"', "'")
    respuesta_plana = respuesta.replace("\n", " ")
    linea = f'- {hora} | [{nombre_skill}] "{texto_plano}" -> {respuesta_plana}\n'
    with open(ruta, "a", encoding="utf-8") as f:
        f.write(linea)


def leer_hoy() -> list[str]:
    """Líneas de interacción del día de hoy, tal cual quedaron registradas."""
    ruta = _ruta_de_hoy()
    if not ruta.exists():
        return []
    return [l for l in ruta.read_text(encoding="utf-8").splitlines() if l.startswith("- ")]

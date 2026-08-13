"""
Registro de errores — protocolo anti-crash.
Autor: Kelvin Gomez

Whisper puede transcribir mal por ruido de fondo, una skill puede
tirar una excepción por cualquier motivo: nada de eso debe tumbar el
proceso. El enrutador (core/router.py) atrapa todo y usa este módulo
para dejar constancia en vault/salidas/errores.md en vez de fallar
en silencio o romper la sesión de voz.
"""

from datetime import datetime

import config

RUTA = config.ERRORES_PATH


def registrar(contexto: str, error: Exception) -> None:
    config.VAULT_SALIDAS.mkdir(parents=True, exist_ok=True)
    if not RUTA.exists():
        RUTA.write_text("# Registro de errores\n\n", encoding="utf-8")

    marca = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(RUTA, "a", encoding="utf-8") as f:
        f.write(f"- **{marca}** — {contexto}\n  `{type(error).__name__}: {error}`\n")

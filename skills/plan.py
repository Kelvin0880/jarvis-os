"""
Skill: plan
Autor: Kelvin Gomez

Propósito único: escribir el top 3 de prioridades del día y
guardarlo en vault/salidas/.
"""

import re
from datetime import date

from skills import vault


# "es" y ":" pueden aparecer juntos ("plan de hoy es: ...") o por
# separado ("plan de hoy: ...", "plan es ..."): se consumen los dos,
# cada uno opcional por su cuenta, no como alternativa única.
_ENCABEZADO = re.compile(r"^(mi\s+)?plan(\s+de\s+hoy)?\s*(?:es)?\s*:?\s*", re.IGNORECASE)
_ORDINALES = re.compile(r"\b(?:primero|segundo|tercero)\b[,:]?\s*", re.IGNORECASE)
_BORDES = " ,.:;"  # puntuación suelta que puede quedar pegada a un ítem


def _extraer_items(texto: str, max_items: int = 3) -> list[str]:
    t = _ENCABEZADO.sub("", texto.strip()).strip()

    # intento 1: separado por ordinales ("primero X, segundo Y, tercero Z")
    partes = [p.strip(_BORDES) for p in _ORDINALES.split(t)]
    partes = [p for p in partes if p]
    if len(partes) >= 2:
        return partes[:max_items]

    # intento 2: separado por comas o " y "
    partes = [p.strip(_BORDES) for p in re.split(r",| y ", t)]
    partes = [p for p in partes if p]
    if partes:
        return partes[:max_items]

    return [t] if t else []


def run(texto: str) -> str:
    items = _extraer_items(texto)
    if not items:
        return "No se entendió ninguna prioridad. Di algo como: primero X, segundo Y, tercero Z."

    lineas = "\n".join(f"{i}. {item[0].upper()}{item[1:]}" for i, item in enumerate(items, start=1))
    contenido = f"# Plan del {date.today().isoformat()}\n\n{lineas}\n"

    ruta = vault.write_note(
        "salidas",
        titulo=f"Plan del {date.today().isoformat()}",
        contenido=contenido,
        metadata={"tipo": "plan_diario", "items": items},
    )
    resumen = "; ".join(items)
    return f"Plan guardado en {ruta.name}: {resumen}."

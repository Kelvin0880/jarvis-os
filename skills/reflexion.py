"""
Skill: reflexion
Autor: Kelvin Gomez

Propósito único: cerrar el día. Guarda tu reflexión, analiza la
bitácora de hoy en busca de correcciones que le hiciste a Jarvis, y
actualiza vault/medio/core_instructions.md con lo aprendido — así
mañana el sistema arranca un poco más ajustado a como te gusta que
le hablen.

Sin una IA conectada (decisión del 2026-08-13: 100% local), la
detección de correcciones es heurística: busca frases que empiezan
como una corrección y, cuando reconoce la categoría (por ahora,
cierto tipo de correos en el resumen matutino), genera una regla
estructurada. Lo que no logra estructurar, igual lo guarda como nota
libre en core_instructions.md — nunca se pierde, pero no se aplica
solo. Ver core/instrucciones.py para el formato de regla.
"""

import re
from datetime import date

from core import bitacora, instrucciones
from skills import vault

_DISPARADORES_CORRECCION = (
    "no, jarvis", "no jarvis", "no me leas", "no me muestres", "no me digas",
    "no incluyas", "nunca me", "dejá de", "deja de", "mejor no", "no quiero que",
)

_CATEGORIAS_INBOX = ("promocion", "promoción", "spam", "publicidad", "newsletter", "boletin", "boletín")


def _es_correccion(texto_usuario: str) -> bool:
    t = texto_usuario.lower()
    return any(d in t for d in _DISPARADORES_CORRECCION)


def _extraer_categoria_inbox(texto_usuario: str) -> str | None:
    t = texto_usuario.lower()
    menciona_correo = any(p in t for p in ("correo", "correos", "mail", "resumen", "inbox"))
    if not menciona_correo:
        return None
    for categoria in _CATEGORIAS_INBOX:
        if categoria in t:
            return categoria
    return None


def _analizar_bitacora_de_hoy() -> tuple[list[str], list[str]]:
    """Devuelve (reglas_agregadas, notas_libres_agregadas)."""
    reglas_agregadas: list[str] = []
    notas_agregadas: list[str] = []

    for linea in bitacora.leer_hoy():
        m = re.search(r'"(.+?)"\s*->', linea)
        if not m:
            continue
        texto_usuario = m.group(1)

        if not _es_correccion(texto_usuario):
            continue

        categoria = _extraer_categoria_inbox(texto_usuario)
        if categoria:
            _linea, es_nueva = instrucciones.agregar_regla("inbox", "excluir", categoria)
            if es_nueva:
                reglas_agregadas.append(categoria)
        else:
            _linea, es_nueva = instrucciones.agregar_nota_libre(texto_usuario)
            if es_nueva:
                notas_agregadas.append(texto_usuario)

    return reglas_agregadas, notas_agregadas


def run(texto: str) -> str:
    ruta = vault.write_note(
        "salidas",
        titulo=f"Cierre del {date.today().isoformat()}",
        contenido=texto,
        metadata={"tipo": "cierre_dia"},
    )

    reglas, notas = _analizar_bitacora_de_hoy()

    partes = [f"Día cerrado. Reflexión guardada en {ruta.name}."]
    if reglas:
        partes.append(f"Aprendí {len(reglas)} regla nueva{'s' if len(reglas) != 1 else ''} hoy: {', '.join(reglas)}.")
    if notas:
        partes.append(f"Guardé {len(notas)} corrección(es) que no supe convertir en regla automática.")
    if not reglas and not notas:
        partes.append("Sin correcciones nuevas hoy.")
    partes.append("Mañana ya comienza con esto en el vault.")

    return " ".join(partes)

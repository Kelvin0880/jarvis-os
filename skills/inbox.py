"""
Skill: inbox
Autor: Kelvin Gomez

Propósito único: armar el resumen matutino. MVP: lo arma con lo
que ya existe en el vault (pedidos pendientes, último plan
guardado). No inventa correos ni agenda — conectar Gmail y Google
Calendar de verdad es una extensión futura que necesita que me
des las credenciales (OAuth) de esas APIs.

Aprendizaje continuo: antes de armar la lista, filtra cualquier
pedido que coincida con una regla `[inbox] excluir: <palabra>`
aprendida por la skill `reflexion` a partir de tus correcciones
(ver core/instrucciones.py).
"""

from datetime import date

from core import instrucciones
from skills import vault


def _excluidos_por_reglas(pedidos: list) -> tuple[list, list[str]]:
    palabras = [r["valor"].lower() for r in instrucciones.reglas_por_alcance("inbox") if r["accion"] == "excluir"]
    if not palabras:
        return pedidos, []

    filtrados = []
    excluidos = []
    for p in pedidos:
        texto_p = f"{p.get('titulo', '')} {p.content}".lower()
        if any(palabra in texto_p for palabra in palabras):
            excluidos.append(p.get("titulo", "sin título"))
        else:
            filtrados.append(p)
    return filtrados, excluidos


def run(texto: str) -> str:
    partes = []

    pedidos = vault.read_notes("pedidos", limite=10)
    pedidos, excluidos = _excluidos_por_reglas(pedidos)
    pedidos = pedidos[:5]

    if pedidos:
        titulos = ", ".join(p.get("titulo", "sin título") for p in pedidos)
        partes.append(f"Tienes {len(pedidos)} pedidos guardados: {titulos}.")
    if excluidos:
        partes.append(f"(Omití {len(excluidos)} por una regla que aprendí de ti.)")

    planes = vault.read_notes("salidas", limite=5)
    plan_reciente = next((p for p in planes if p.get("tipo") == "plan_diario"), None)
    if plan_reciente:
        partes.append(f"Tu último plan guardado: {plan_reciente.content.strip()}")

    if not partes:
        partes.append(
            "Todavía no hay nada guardado en el vault para resumir. "
            "Para correo y agenda reales falta conectar Gmail y Google Calendar "
            "(necesito que me des las credenciales de esas APIs)."
        )

    resumen = " ".join(partes)
    vault.write_note(
        "salidas",
        titulo=f"Resumen {date.today().isoformat()}",
        contenido=resumen,
        metadata={"tipo": "resumen_matutino"},
    )
    return resumen

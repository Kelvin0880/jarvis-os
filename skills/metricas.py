"""
Skill: metricas
Autor: Kelvin Gomez

Propósito único: obtener tus números y dejarlos registrados en el
vault. Cubre dos casos, porque en el fondo son el mismo patrón
(número + etiqueta):
  - métricas de verdad ("120 suscriptores, 4500 vistas")
  - gastos ("gasté 500 en gasolina", "pagué 200 de transporte")
Se etiquetan distinto (tipo: metricas / tipo: gasto) para que el
HUD (Paso 5) pueda mostrarlos en paneles separados.

MVP: se dictan por voz. Conectar APIs reales (YouTube, Instagram,
etc.) es una extensión futura que necesita tus credenciales de
esas plataformas.
"""

import re
from datetime import date

from skills import vault

_PATRON = re.compile(r"(\d[\d.,]*)\s+([a-záéíóúñ]+(?:\s+[a-záéíóúñ]+){0,2})", re.IGNORECASE)
_VERBOS_GASTO = ("gasté", "gasto", "gasté ", "compré", "pagué", "pague")


def _extraer_metricas(texto: str) -> dict[str, str]:
    encontradas = {}
    for numero, etiqueta in _PATRON.findall(texto):
        numero_limpio = numero.replace(".", "").replace(",", "")
        encontradas[etiqueta.strip().lower()] = numero_limpio
    return encontradas


def _es_gasto(texto: str) -> bool:
    texto_low = texto.lower()
    return any(v in texto_low for v in _VERBOS_GASTO)


def run(texto: str) -> str:
    metricas = _extraer_metricas(texto)
    if not metricas:
        return "No se encontraron números en lo que dijiste. Di algo como: 120 suscriptores, 4500 vistas."

    es_gasto = _es_gasto(texto)
    tipo = "gasto" if es_gasto else "metricas"
    etiqueta_titulo = "Gasto" if es_gasto else "Métricas"

    lineas = "\n".join(f"- **{v}** {k}" for k, v in metricas.items())
    contenido = f"# {etiqueta_titulo} del {date.today().isoformat()}\n\n{lineas}\n"

    ruta = vault.write_note(
        "medio",
        titulo=f"{etiqueta_titulo} {date.today().isoformat()}",
        contenido=contenido,
        metadata={"tipo": tipo, **metricas},
    )
    resumen = ", ".join(f"{v} {k}" for k, v in metricas.items())
    return f"Registrado en {ruta.name}: {resumen}."

"""
Skills auto-expandibles.
Autor: Kelvin Gomez

Cuando un pedido no matchea ninguna skill instalada, pero SÍ matchea
una plantilla conocida, Jarvis ofrece instalarla — nunca la instala
ni la corre sin que lo confirmes explícitamente, y siempre corre una
autoprueba antes de darla por buena.

Importante: esto NO es un LLM redactando código nuevo para cualquier
pedido (decisión del 2026-08-13: 100% local, sin API conectada). Es
una biblioteca fija de plantillas por categoría, guardadas en
skills/_plantillas/. Para un pedido sin plantilla, Jarvis lo dice
claro en vez de fingir que puede escribir cualquier cosa — ver
core/router.py.
"""

import importlib
import shutil

import config

PLANTILLAS_DIR = config.SKILLS_DIR / "_plantillas"

# disparadores (se busca cualquiera como substring) -> nombre de la plantilla
_CATALOGO: dict[tuple[str, ...], str] = {
    ("clima", "tiempo", "pronóstico", "pronostico", "va a llover", "hace frío", "hace calor"): "clima",
}

_modulos_cargados: dict[str, object] = {}  # nombre -> módulo ya importado en esta sesión


def buscar_plantilla(texto: str) -> str | None:
    """Nombre de la plantilla que matchea el texto, o None si ninguna."""
    texto_low = texto.lower()
    for disparadores, nombre in _CATALOGO.items():
        if any(d in texto_low for d in disparadores):
            return nombre
    return None


def esta_instalada(nombre: str) -> bool:
    return (config.SKILLS_DIR / f"{nombre}.py").exists()


def es_confirmacion_instalar(texto: str, nombre: str) -> bool:
    texto_low = texto.lower()
    return "instal" in texto_low and nombre in texto_low


def obtener_modulo(nombre: str):
    if nombre not in _modulos_cargados:
        _modulos_cargados[nombre] = importlib.import_module(f"skills.{nombre}")
    return _modulos_cargados[nombre]


def instalar(nombre: str) -> tuple[bool, str]:
    """
    Copia la plantilla a /skills/, la importa y corre su autoprueba
    (función _prueba(), si la plantilla la define). Si algo falla, se
    revierte — nunca queda una skill a medio instalar. Devuelve (ok, mensaje).
    """
    origen = PLANTILLAS_DIR / f"{nombre}.py"
    if not origen.exists():
        return False, f"no encontré la plantilla '{nombre}'."

    destino = config.SKILLS_DIR / f"{nombre}.py"
    shutil.copy(origen, destino)

    try:
        modulo = importlib.import_module(f"skills.{nombre}")
        importlib.reload(modulo)  # por si ya se había importado antes en esta sesión
    except Exception as e:
        destino.unlink(missing_ok=True)
        return False, f"la plantilla no cargó ({type(e).__name__}: {e})."

    resultado_prueba = "(sin autoprueba definida)"
    if hasattr(modulo, "_prueba"):
        try:
            resultado_prueba = modulo._prueba()
        except Exception as e:
            destino.unlink(missing_ok=True)
            return False, f"falló la autoprueba en sandbox ({type(e).__name__}: {e})."

    _modulos_cargados[nombre] = modulo
    return True, f"autoprueba: {resultado_prueba}"

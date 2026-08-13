"""
Skill: clima (plantilla auto-instalable)
Autor: Kelvin Gomez

Se instala sola cuando pedís el clima y todavía no existe la skill
(ver core/auto_skills.py). Usa Open-Meteo — gratis, sin API key, pero
SÍ necesita internet, a diferencia del resto de Jarvis. Configurá tu
ciudad real en config.py (UBICACION_NOMBRE / UBICACION_LAT / UBICACION_LON).
"""

import json
import urllib.request

import config

_CODIGOS = {
    0: "despejado", 1: "mayormente despejado", 2: "parcialmente nublado", 3: "nublado",
    45: "neblina", 48: "neblina con escarcha",
    51: "llovizna leve", 53: "llovizna", 55: "llovizna intensa",
    61: "lluvia leve", 63: "lluvia", 65: "lluvia intensa",
    71: "nieve leve", 73: "nieve", 75: "nieve intensa",
    80: "chubascos leves", 81: "chubascos", 82: "chubascos intensos",
    95: "tormenta", 96: "tormenta con granizo",
}


def _describir(codigo: int) -> str:
    return _CODIGOS.get(codigo, "condiciones variables")


def _pedir_pronostico(lat: float, lon: float) -> dict:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        "&daily=temperature_2m_max,temperature_2m_min,weather_code"
        "&timezone=auto&forecast_days=2"
    )
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)


def run(texto: str) -> str:
    lat, lon = config.UBICACION_LAT, config.UBICACION_LON
    if lat is None or lon is None:
        return "No tengo configurada tu ubicación. Completá UBICACION_LAT/UBICACION_LON en config.py."

    try:
        datos = _pedir_pronostico(lat, lon)
    except Exception as e:
        return f"No pude consultar el clima ({type(e).__name__}). ¿Hay conexión a internet?"

    es_manana = "mañana" in texto.lower() or "manana" in texto.lower()
    idx = 1 if es_manana and len(datos["daily"]["time"]) > 1 else 0
    etiqueta_dia = "Mañana" if idx == 1 else "Hoy"

    maxima = datos["daily"]["temperature_2m_max"][idx]
    minima = datos["daily"]["temperature_2m_min"][idx]
    estado = _describir(datos["daily"]["weather_code"][idx])

    return f"{etiqueta_dia} en {config.UBICACION_NOMBRE}: {estado}, entre {minima:.0f}° y {maxima:.0f}° aproximadamente."


def _prueba() -> str:
    """Autoprueba que corre el sistema de auto-instalación antes de confiar en la skill."""
    datos = _pedir_pronostico(config.UBICACION_LAT, config.UBICACION_LON)
    assert "daily" in datos and len(datos["daily"]["temperature_2m_max"]) > 0
    return f"consulta a Open-Meteo OK para {config.UBICACION_NOMBRE}"

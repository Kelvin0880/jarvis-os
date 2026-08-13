"""
Instrucciones núcleo — el "ADN" de Jarvis.
Autor: Kelvin Gomez

vault/medio/core_instructions.md es la memoria de reglas que Jarvis
aprendió de tus correcciones (ver skills/reflexion.py). El enrutador
la lee antes de cada respuesta; las skills que la necesitan (hoy,
inbox.py) la consultan para ajustar su comportamiento.

Sin una IA conectada (decisión del 2026-08-13: 100% local, sin API),
solo se aplica automáticamente un formato de regla reconocido:

    - [FECHA] [alcance] acción: valor

Hoy el único alcance/acción soportados son "[inbox] excluir: palabra".
Cualquier otra corrección se guarda igual, como nota libre — nunca se
pierde, pero no se aplica sola. Es una limitación real, no un secreto:
mejora si algún día se conecta una IA de verdad.
"""

import re
from datetime import date

import config

RUTA = config.CORE_INSTRUCTIONS_PATH

_PATRON_REGLA = re.compile(r"^-\s*\[(\d{4}-\d{2}-\d{2})\]\s*\[(\w+)\]\s*(\w+):\s*(.+?)\s*$")

_PLANTILLA = """# Instrucciones núcleo de Jarvis

Reglas que Jarvis aprendió de tus correcciones (skill `reflexion`, se
dispara con "cierra el día"). Se leen antes de cada respuesta. Podés
editar este archivo a mano — Jarvis también lo hace.

Formato reconocido para reglas automáticas (lo demás se guarda pero
no se aplica solo): `- [FECHA] [alcance] acción: valor`. Hoy solo se
aplica `[inbox] excluir: palabra`.

## Reglas activas

## Notas sin regla automática
(correcciones que Jarvis guardó pero no supo convertir en una regla)
"""


def _asegurar_archivo() -> None:
    if not RUTA.exists():
        RUTA.parent.mkdir(parents=True, exist_ok=True)
        RUTA.write_text(_PLANTILLA, encoding="utf-8")


def leer_texto() -> str:
    """Lee el contenido completo del archivo (lo crea si todavía no existe)."""
    _asegurar_archivo()
    return RUTA.read_text(encoding="utf-8")


def reglas_por_alcance(alcance: str) -> list[dict]:
    """Reglas estructuradas y activas de un alcance dado (ej. "inbox")."""
    reglas = []
    for linea in leer_texto().splitlines():
        m = _PATRON_REGLA.match(linea.strip())
        if m and m.group(2) == alcance:
            reglas.append({"fecha": m.group(1), "accion": m.group(3), "valor": m.group(4)})
    return reglas


def contar_reglas() -> int:
    return sum(1 for linea in leer_texto().splitlines() if _PATRON_REGLA.match(linea.strip()))


def _insertar_bajo_encabezado(encabezado: str, linea: str) -> None:
    texto = leer_texto()
    lineas = texto.splitlines()
    objetivo = f"## {encabezado}"
    for i, l in enumerate(lineas):
        if l.strip() == objetivo:
            lineas.insert(i + 1, linea)
            break
    else:
        lineas += ["", objetivo, linea]
    RUTA.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def agregar_regla(alcance: str, accion: str, valor: str) -> tuple[str, bool]:
    """
    Agrega una regla estructurada si no existe ya una idéntica.
    Devuelve (línea, es_nueva) — es_nueva=False si ya existía, para
    que quien llama (reflexion.py) no reporte "aprendí" algo que en
    realidad ya sabía (ej. al cerrar el día dos veces en el mismo día).
    """
    for r in reglas_por_alcance(alcance):
        if r["accion"] == accion and r["valor"].lower() == valor.lower():
            return f"- [{r['fecha']}] [{alcance}] {accion}: {r['valor']}", False

    hoy = date.today().isoformat()
    linea = f"- [{hoy}] [{alcance}] {accion}: {valor}"
    _insertar_bajo_encabezado("Reglas activas", linea)
    return linea, True


def agregar_nota_libre(texto_correccion: str) -> tuple[str, bool]:
    """
    Guarda una corrección que no se pudo convertir en regla automática.
    Devuelve (línea, es_nueva) — mismo motivo que en agregar_regla: no
    duplicar si la bitácora del día se vuelve a analizar (ej. cerrar
    el día más de una vez).
    """
    texto_normalizado = texto_correccion.strip().lower()
    for linea_existente in leer_texto().splitlines():
        m = re.match(r"^-\s*\[\d{4}-\d{2}-\d{2}\]\s*(.+?)\s*$", linea_existente.strip())
        if m and m.group(1).strip().lower() == texto_normalizado:
            return linea_existente.strip(), False

    hoy = date.today().isoformat()
    linea = f"- [{hoy}] {texto_correccion}"
    _insertar_bajo_encabezado("Notas sin regla automática", linea)
    return linea, True
    return linea

"""
Skill: vault
Autor: Kelvin Gomez

Propósito único: leer y escribir en la memoria (vault/). Es la
ÚNICA skill que toca disco directamente — el resto (metricas,
inbox, plan) importan estas funciones para persistir, en vez de
reimplementar lectura/escritura cada una por su lado.
"""

import re
import unicodedata
from datetime import datetime
from pathlib import Path

import frontmatter

import config

_SUBCARPETAS = {
    "crudo": config.VAULT_CRUDO,
    "medio": config.VAULT_MEDIO,
    "pedidos": config.VAULT_PEDIDOS,
    "salidas": config.VAULT_SALIDAS,
}


def _slug(texto: str, maxlen: int = 40) -> str:
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    s = re.sub(r"[^a-z0-9]+", "-", sin_acentos.lower()).strip("-")
    return s[:maxlen] or "nota"


def write_note(subcarpeta: str, titulo: str, contenido: str, metadata: dict | None = None) -> Path:
    """Escribe una nota .md con frontmatter YAML en vault/<subcarpeta>/."""
    if subcarpeta not in _SUBCARPETAS:
        raise ValueError(f"subcarpeta inválida: '{subcarpeta}' (opciones: {list(_SUBCARPETAS)})")

    carpeta = _SUBCARPETAS[subcarpeta]
    carpeta.mkdir(parents=True, exist_ok=True)

    ahora = datetime.now()
    # milisegundos en el nombre: dos notas del mismo tipo escritas
    # en el mismo segundo (ej. "gasté 500..." y "pagué 1200..." casi
    # seguidas) no deben terminar con el mismo nombre de archivo.
    marca = f"{ahora.strftime('%Y-%m-%d_%H%M%S')}{ahora.microsecond // 1000:03d}"
    base = f"{marca}_{_slug(titulo)}"
    ruta = carpeta / f"{base}.md"

    # aun con milisegundos, dos escrituras podrian coincidir (reloj
    # de baja resolucion, llamadas muy rapidas): antes de pisar un
    # archivo existente, se le agrega un sufijo. Nunca se sobreescribe
    # una nota — es la unica garantia real de "si no esta, no paso".
    contador = 2
    while ruta.exists():
        ruta = carpeta / f"{base}-{contador}.md"
        contador += 1

    post = frontmatter.Post(contenido)
    post["titulo"] = titulo
    post["fecha"] = ahora.isoformat(timespec="seconds")
    for k, v in (metadata or {}).items():
        post[k] = v

    ruta.write_bytes(frontmatter.dumps(post).encode("utf-8"))
    return ruta


def read_notes(subcarpeta: str, limite: int = 10) -> list[frontmatter.Post]:
    """Lee las notas más recientes (por fecha de modificación) de una subcarpeta."""
    if subcarpeta not in _SUBCARPETAS:
        raise ValueError(f"subcarpeta inválida: '{subcarpeta}' (opciones: {list(_SUBCARPETAS)})")

    carpeta = _SUBCARPETAS[subcarpeta]
    if not carpeta.exists():
        return []

    archivos = sorted(carpeta.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    notas = []
    for archivo in archivos[:limite]:
        with open(archivo, "r", encoding="utf-8") as f:
            notas.append(frontmatter.load(f))
    return notas


def contar_notas(subcarpeta: str) -> int:
    """Cantidad de notas .md en una subcarpeta del vault. La usa el HUD (Paso 5)."""
    if subcarpeta not in _SUBCARPETAS:
        raise ValueError(f"subcarpeta inválida: '{subcarpeta}' (opciones: {list(_SUBCARPETAS)})")
    carpeta = _SUBCARPETAS[subcarpeta]
    return len(list(carpeta.glob("*.md"))) if carpeta.exists() else 0


def search(query: str, subcarpetas: list[str] | None = None) -> list[tuple[Path, frontmatter.Post]]:
    """Busca (sin distinguir mayúsculas) un texto en título o contenido de las notas."""
    query_low = query.lower()
    carpetas = subcarpetas or list(_SUBCARPETAS)
    resultados = []
    for sc in carpetas:
        carpeta = _SUBCARPETAS[sc]
        if not carpeta.exists():
            continue
        for archivo in carpeta.glob("*.md"):
            with open(archivo, "r", encoding="utf-8") as f:
                post = frontmatter.load(f)
            if query_low in post.content.lower() or query_low in str(post.get("titulo", "")).lower():
                resultados.append((archivo, post))
    return resultados


def run(texto: str) -> str:
    """
    Entrada de voz genérica de la skill vault:
      - "muéstrame / léeme lo último"    -> lee la nota más reciente
      - "guarda / anota <algo>"          -> lo guarda en crudo/
      - cualquier otra cosa              -> se guarda en pedidos/ (nunca se pierde)

    "cierra el día" ya no se maneja acá — es la skill `reflexion`
    (además de guardar, analiza correcciones del día).
    """
    texto_low = texto.lower()

    if any(p in texto_low for p in ("muéstrame", "muestrame", "léeme", "leeme", "lee ", "qué guardé", "que guarde")):
        notas = (
            read_notes("salidas", limite=1)
            or read_notes("medio", limite=1)
            or read_notes("crudo", limite=1)
        )
        if not notas:
            return "No se encontró nada guardado todavía."
        nota = notas[0]
        return f"Lo último que se guardó: {nota.get('titulo', 'sin título')}. {nota.content.strip()}"

    if any(p in texto_low for p in ("guarda", "anota")):
        ruta = write_note("crudo", titulo=texto[:60], contenido=texto)
        return f"Guardado en {ruta.relative_to(config.ROOT_DIR)}."

    ruta = write_note("pedidos", titulo=texto[:60], contenido=texto)
    return (
        f'No reconocí un comando específico en "{texto[:60]}", así que lo guardé como pedido '
        f"en {ruta.relative_to(config.ROOT_DIR)} para no perderlo. Decí \"ayuda\" si querés "
        f"un repaso de lo que puedo hacer."
    )

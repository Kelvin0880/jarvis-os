"""
Skill: music_manager
Autor: Kelvin Gomez

Propósito único: preparar subidas a YouTube. A partir de un título,
genera una nota en el vault con etiquetas, descripción base y
metadatos sugeridos.

Heurístico, no una IA (decisión del 2026-08-13: 100% local): las
etiquetas salen de las palabras del título más un puñado de
etiquetas genéricas útiles. No son "las etiquetas óptimas" que
generaría una IA real — son un punto de partida editable, no un
resultado final.
"""

import re
from datetime import date

from skills import vault

_ENCABEZADO = re.compile(
    r"^(música|musica|youtube)[:\s]*(prepará|prepara|sube|subida)?[:\s]*(la subida( de| para)?)?\s*:?\s*",
    re.IGNORECASE,
)
_ETIQUETAS_GENERICAS = ("música", "official", str(date.today().year), "nuevo lanzamiento")
_STOPWORDS = {"el", "la", "los", "las", "de", "del", "y", "en", "un", "una", "con", "por", "para"}


def _etiquetas_desde_titulo(titulo: str) -> list[str]:
    palabras = re.findall(r"[a-záéíóúñ0-9]+", titulo.lower())
    claves = [p for p in palabras if p not in _STOPWORDS and len(p) > 2]

    vistas: list[str] = []
    for p in claves + list(_ETIQUETAS_GENERICAS):
        if p not in vistas:
            vistas.append(p)
    return vistas[:15]


def run(texto: str) -> str:
    titulo = _ENCABEZADO.sub("", texto.strip()).strip(" :")
    if not titulo:
        return 'Decime el título así: "YouTube: <título del video>".'

    etiquetas = _etiquetas_desde_titulo(titulo)
    hashtags = " ".join(f"#{e.replace(' ', '')}" for e in etiquetas[:5])
    descripcion = f"{titulo}\n\n🎧 Escuchalo acá.\n📌 Seguime para más contenido.\n\n{hashtags}"

    contenido = (
        f"# {titulo}\n\n"
        f"## Etiquetas sugeridas\n{', '.join(etiquetas)}\n\n"
        f"## Descripción sugerida\n{descripcion}\n\n"
        f"## Metadatos\n- Fecha: {date.today().isoformat()}\n- Categoría: Música\n"
    )

    ruta = vault.write_note(
        "salidas",
        titulo=f"YouTube — {titulo}",
        contenido=contenido,
        metadata={"tipo": "youtube_metadata", "titulo_video": titulo},
    )
    return f"Preparé los metadatos de '{titulo}' en {ruta.name}. Revísalos antes de subir — son un punto de partida, no un resultado final."

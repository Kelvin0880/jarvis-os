"""
El enrutador — el "cerebro" de JARVIS OS.
Autor: Kelvin Gomez

Recibe texto (ya transcrito por voice_input) y decide qué skill
llamar. Emparejamiento por palabras clave: simple, transparente,
sin dependencias externas ni llamadas a ningún modelo para decidir
(decisión del 2026-08-13: aprendizaje 100% local, sin API).

Cada llamada a enrutar() hace, en orden:
  1. Lee vault/medio/core_instructions.md (el "ADN" — ver core/instrucciones.py).
  2. Resuelve la skill instalada que corresponde, o el flujo de
     skills auto-expandibles si no hay ninguna (ver core/auto_skills.py).
  3. Corre la skill con una red de seguridad anti-crash: nada de lo
     que pasa acá puede tumbar el proceso (ver core/errores.py).
  4. Registra la interacción en la bitácora del día (ver core/bitacora.py),
     que la skill `reflexion` usa al cerrar el día para aprender.
"""

from core import auto_skills, bitacora, errores, instrucciones
from skills import ayuda, inbox, metricas, music_manager, plan, reflexion, vault, workspace

# El orden importa: se evalúa de arriba hacia abajo y gana la
# primera regla que coincide. Las reglas más específicas van primero.
_REGLAS: list[tuple[tuple[str, ...], object]] = [
    (("métrica", "metrica", "suscriptor", "vistas", "seguidor", "gasté", "gasto", "compré", "pagué"), metricas),
    (("resumen", "inbox", "correo", "mail", "novedades"), inbox),
    (("cierra el día", "cierra el dia", "cierre del día", "cierre del dia"), reflexion),
    (("plan", "prioridad", "top 3", "top tres"), plan),
    (("youtube", "subida a youtube", "metadatos del video"), music_manager),
    (("abre", "abrir", "workspace", "entorno de trabajo"), workspace),
    (("ayuda", "qué puedes hacer", "que puedes hacer", "qué puedo decir", "que puedo decir",
      "cómo funciona", "como funciona", "qué comandos", "que comandos"), ayuda),
    (("vault", "guarda", "anota", "muéstrame", "léeme", "lee"), vault),
]

# Si nada coincide (y tampoco hay una plantilla auto-instalable que
# aplique), igual se guarda en el vault: nunca se pierde lo que se
# dijo, aunque el router no haya sabido clasificarlo.
_SKILL_POR_DEFECTO = vault


def _buscar_regla(texto: str):
    """Skill de una regla instalada que matchea, o None si ninguna."""
    texto_low = texto.lower()
    prefijo = " ".join(texto_low.split()[:6])

    for palabras_clave, skill in _REGLAS:
        if any(p in prefijo for p in palabras_clave):
            return skill

    for palabras_clave, skill in _REGLAS:
        if any(p in texto_low for p in palabras_clave):
            return skill

    return None


def resolver_skill(texto: str):
    """
    Devuelve el módulo que correspondería para el texto (para HUD/debug).
    No cubre los mensajes de oferta/confirmación de auto_skills —
    para eso hay que pasar por enrutar().
    """
    skill = _buscar_regla(texto)
    if skill is not None:
        return skill

    nombre_plantilla = auto_skills.buscar_plantilla(texto)
    if nombre_plantilla and auto_skills.esta_instalada(nombre_plantilla):
        return auto_skills.obtener_modulo(nombre_plantilla)

    return _SKILL_POR_DEFECTO


def _resolver_o_expandir(texto: str):
    """
    Devuelve (skill, respuesta_directa). Si respuesta_directa no es
    None, ya es la respuesta final (oferta u instalación de una skill
    auto-expandible) y no hace falta llamar a ningún .run().
    """
    skill = _buscar_regla(texto)
    if skill is not None:
        return skill, None

    nombre_plantilla = auto_skills.buscar_plantilla(texto)
    if nombre_plantilla:
        if auto_skills.esta_instalada(nombre_plantilla):
            return auto_skills.obtener_modulo(nombre_plantilla), None

        if auto_skills.es_confirmacion_instalar(texto, nombre_plantilla):
            ok, detalle = auto_skills.instalar(nombre_plantilla)
            if ok:
                return None, f"He creado una nueva skill de {nombre_plantilla}. La probé y funcionó: {detalle}."
            return None, f"Intenté crear la skill de {nombre_plantilla}, pero no pasó la prueba: {detalle}"

        return None, (
            f'No tengo una skill para eso todavía, pero tengo una plantilla lista para "{nombre_plantilla}". '
            f'Decí "instalá la skill de {nombre_plantilla}" si querés que la pruebe.'
        )

    return _SKILL_POR_DEFECTO, None


def enrutar(texto: str) -> str:
    """Encuentra la skill correcta, la ejecuta y devuelve la respuesta en texto."""
    if not texto or not texto.strip():
        return "No se escuchó nada."

    nombre_skill = "auto_skills"
    try:
        instrucciones.leer_texto()  # el "ADN": se lee antes de responder, silenciosamente

        skill, respuesta_directa = _resolver_o_expandir(texto)
        if respuesta_directa is not None:
            respuesta = respuesta_directa
        else:
            nombre_skill = skill.__name__
            try:
                respuesta = skill.run(texto)
            except Exception as e:
                errores.registrar(f'skill "{nombre_skill}", entrada: "{texto}"', e)
                respuesta = "Hubo un problema al ejecutar esa tarea, lo he registrado en tus errores."
    except Exception as e:
        # red de seguridad final: nada de lo de arriba, ni siquiera un
        # bug en el propio enrutador, debe poder tumbar el proceso.
        errores.registrar(f'enrutador, entrada: "{texto}"', e)
        respuesta = "Hubo un problema al ejecutar esa tarea, lo he registrado en tus errores."

    bitacora.registrar(texto, nombre_skill, respuesta)
    return respuesta


if __name__ == "__main__":
    # Prueba manual por texto, sin pasar por voz (para desarrollo rápido).
    import sys

    texto = " ".join(sys.argv[1:]) or "hola jarvis"
    print(f'> "{texto}"')
    print(enrutar(texto))

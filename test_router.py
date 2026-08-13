"""
Prueba del enrutador + las 4 skills, por texto (sin voz), para
validar el Paso 3 de punta a punta sin depender del micrófono.
"""

from core import router

FRASES = [
    "métricas: 120 suscriptores, 4500 vistas, 30 seguidores nuevos",
    "dame el resumen de la mañana",
    "mi plan de hoy es: primero terminar el HUD, segundo grabar el video, tercero responder correos",
    "guarda que tengo que comprar café",
    "muéstrame lo último que guardé",
    "esto no coincide con ninguna regla clara",
]

for frase in FRASES:
    skill = router.resolver_skill(frase)
    respuesta = router.enrutar(frase)
    print(f'> "{frase}"')
    print(f"  skill: {skill.__name__}")
    print(f"  respuesta: {respuesta}")
    print("-" * 70)

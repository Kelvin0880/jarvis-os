"""
Skill: ayuda
Autor: Kelvin Gomez

Propósito único: cuando no se sabe qué decirle a Jarvis, esto explica
qué puede hacer, en un menú corto y hablado. Sin esta skill, un pedido
como "¿qué puedes hacer?" caía en la skill vault por defecto — se
guardaba como un pedido genérico y no explicaba nada (bug real,
encontrado en uso real del 2026-08-13).
"""


def run(texto: str) -> str:
    return (
        "Puedo hacer varias cosas. "
        'Métricas y gastos: decime un número y una etiqueta, como "120 suscriptores" o "gasté 500 en algo". '
        'Plan del día: decí "mi plan de hoy es" con hasta tres prioridades. '
        'Resumen: decí "resumen de hoy" para un repaso de lo guardado. '
        'Memoria: decí "guarda" para anotar algo, o "muéstrame lo último" para escucharlo de vuelta. '
        'Entorno de trabajo: decí "abre" y el nombre del programa, como "abre VS Code". '
        'Al final del día, decí "cierra el día" para que aprenda de tus correcciones. '
        "Si decís algo que no reconozco, igual lo guardo como pedido para no perderlo."
    )

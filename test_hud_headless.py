"""
Prueba headless del HUD (Paso 5 + integración de voz): lo monta y
refresca en una terminal virtual (sin ventana real), simula una
interacción de voz completa (sin micrófono humano) y sobre todo
confirma que el proceso puede cerrar limpio — el riesgo real acá
es que el listener de pynput, bloqueado en otro hilo, deje el
proceso colgado para siempre al salir.

La limpieza (soltar el listener de voz) va en un finally: si algún
assert de este script falla, IGUAL tiene que cerrar limpio. Sin eso,
un test que falla deja un proceso colgado para siempre — ya pasó una
vez armando esta prueba.
"""

import asyncio
import html

from hud.dashboard import JarvisHUD


async def main():
    app = JarvisHUD()
    # 80x24 = tamaño de terminal chico típico; si entra ahí, entra en cualquier lado.
    async with app.run_test(size=(80, 24)) as pilot:
        try:
            await pilot.pause()

            # el worker de voz arranca en on_mount, en otro hilo: se espera
            # a que el listener real de pynput quede efectivamente creado.
            for _ in range(20):
                if app._recorder is not None and app._recorder._listener is not None:
                    break
                await asyncio.sleep(0.1)
            print(f"listener de voz activo: {app._recorder is not None and app._recorder._listener is not None}", flush=True)

            # simula una interacción de voz completa sin micrófono humano:
            # se llama al mismo callback que usaría el listener real, pero
            # en un hilo aparte de verdad (asyncio.to_thread) — llamarlo
            # directamente en el hilo del event loop haría que
            # call_from_thread() se bloquee esperándose a sí mismo.
            await asyncio.to_thread(
                app._on_transcript,
                "mi plan de hoy es: primero probar el HUD, segundo confirmar el cierre limpio",
            )
            await pilot.pause()
            print("--- interaccion (tras simular una transcripción) ---", flush=True)
            print(app.query_one("#interaccion").content, flush=True)

            print("regiones (deberían estar todas dentro de 80x24, sin superposición):", flush=True)
            for panel_id in ("vitales", "comandos", "agenda", "gastos", "vault", "interaccion"):
                widget = app.query_one(f"#{panel_id}")
                print(f"  {panel_id}: {widget.region}", flush=True)

            # widget.content NO alcanza para detectar recorte visual:
            # devuelve el texto completo aunque overflow:hidden lo esté
            # tapando en pantalla. Se exporta el render real (SVG) y se
            # busca la ÚLTIMA línea esperada de cada panel — si el panel
            # recorta, esa línea (la más al fondo) es la primera en
            # desaparecer del render.
            print("\nverificando que ninguna línea se recorte visualmente...", flush=True)
            # Textual codifica espacios como entidades &#160; (NBSP) en el
            # SVG: sin normalizar esto, cualquier fragmento con más de una
            # palabra falla la búsqueda aunque esté perfectamente visible.
            svg = html.unescape(app.export_screenshot()).replace("\xa0", " ")
            ultimas_lineas_esperadas = {
                "vitales": "notas, 0 reglas",
                "comandos": "guarda / muéstrame",
                "agenda": "2. confirmar el cierre limpio",
                "gastos": "gasté <monto> en <algo>",
                "vault": "salidas:",
                "interaccion": "Plan guardado en",
            }
            fallos = []
            for panel_id, fragmento in ultimas_lineas_esperadas.items():
                visible = fragmento in svg
                print(f'  {panel_id}: "{fragmento}" {"VISIBLE" if visible else "RECORTADO — NO VISIBLE"}', flush=True)
                if not visible:
                    fallos.append(panel_id)

            if fallos:
                print(f"\nFALLÓ: paneles con contenido recortado: {fallos}", flush=True)
            else:
                print("\nOK: ningún panel recorta contenido.", flush=True)
        finally:
            # cierre: la parte critica de esta prueba. Si action_quit no
            # detiene el listener de pynput, esto se queda colgado —
            # por eso va en finally, pase lo que pase arriba.
            print("\ncerrando con la acción 'q' (debe detener el listener de voz)...", flush=True)
            await pilot.press("q")
            await pilot.pause()

    print("HUD headless: se cerró sin excepciones y sin quedar colgado.", flush=True)


asyncio.run(main())
print("PROCESO TERMINADO LIMPIO.", flush=True)

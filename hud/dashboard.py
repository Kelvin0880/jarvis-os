"""
El HUD — la cara de JARVIS OS.
Autor: Kelvin Gomez

Terminal oscura, una sola pantalla, sin scroll: vitales, comandos,
agenda, gastos, datos del vault y la última interacción de voz,
todo a la vista. Al abrirse, también activa los oídos (push-to-talk
con la barra espaciadora) — este es el punto de entrada único para
el uso diario: una pantalla que ves y le hablas al mismo tiempo.

Se refresca solo cada config.HUD_REFRESH_SECONDS segundos (lee el
vault), y además al instante después de cada interacción de voz.
"""

from datetime import datetime

from textual.app import App, ComposeResult
from textual.widgets import Footer, Header, Static

import config
from core import instrucciones
from core.router import enrutar
from core.voice_input import PushToTalkRecorder, has_microphone
from core.voice_output import speak
from skills import vault

# Ejemplos cortos a propósito: el panel tiene ~34 columnas útiles de
# ancho (mitad de una terminal de 80 columnas) — algo más largo se
# corta por word-wrap y termina invisible bajo overflow:hidden.
_COMANDOS = [
    ("métricas", '"120 suscriptores..."'),
    ("gastos", '"gasté 500 en algo"'),
    ("plan", '"primero X, segundo Y"'),
    ("resumen", '"resumen de hoy"'),
    ("vault", '"guarda / muéstrame"'),
]

_ANCHO_PANEL = 33  # columnas útiles seguras: ver nota sobre _COMANDOS arriba


def _acortar_linea(etiqueta: str, texto: str, ancho: int = _ANCHO_PANEL) -> str:
    linea = f"{etiqueta} {texto.strip()}".replace("\n", " ")
    return linea if len(linea) <= ancho else linea[: ancho - 1] + "…"


class Panel(Static):
    """Caja con título fijo en el borde y contenido reemplazable."""

    def __init__(self, titulo: str, **kwargs):
        super().__init__(**kwargs)
        self.border_title = titulo

    def set_texto(self, texto: str) -> None:
        self.update(texto)


class JarvisHUD(App):
    CSS = """
    Screen {
        layout: grid;
        grid-size: 2 3;
        grid-rows: 1fr 1fr auto;
        grid-columns: 1fr 1fr;
        overflow: hidden;
        background: $background;
    }

    Panel {
        border: round $primary;
        padding: 0 2;
        height: 100%;
        overflow: hidden;
        color: $text;
    }

    #vault, #interaccion {
        height: auto;
        max-height: 7;
    }
    """

    BINDINGS = [("q", "quit", "Salir"), ("r", "refrescar", "Refrescar")]
    TITLE = "JARVIS OS"

    _ultima_interaccion = 'Mantén la barra espaciadora y habla.'
    _recorder: PushToTalkRecorder | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Panel("VITALES", id="vitales")
        yield Panel("COMANDOS", id="comandos")
        yield Panel("AGENDA — plan de hoy", id="agenda")
        yield Panel("GASTOS", id="gastos")
        yield Panel("VAULT", id="vault")
        yield Panel("ÚLTIMA INTERACCIÓN", id="interaccion")
        yield Footer()

    def on_mount(self) -> None:
        self.refrescar_todo()
        self.set_interval(config.HUD_REFRESH_SECONDS, self.refrescar_todo)
        self._iniciar_voz()
        self.run_worker(self._precargar_modelos, thread=True, name="precarga", exit_on_error=False)

    def _precargar_modelos(self) -> None:
        # STT y TTS se cargan una sola vez acá, al arrancar — así la
        # primera frase que digas no paga el costo de cargar el
        # modelo desde disco (varios segundos, sobre todo con XTTS).
        from core.voice_input import preload as preload_stt
        from core.voice_output import preload as preload_tts

        preload_stt()
        preload_tts()

    def _iniciar_voz(self) -> None:
        if not has_microphone():
            self._ultima_interaccion = "Sin micrófono detectado: la voz está desactivada."
            self._refrescar_interaccion()
            return

        # stop_on_escape=False: dentro del HUD, ESC no debe cortar la
        # voz por accidente. "q" cierra la app entera (y con ella,
        # este hilo en segundo plano).
        self._recorder = PushToTalkRecorder(self._on_transcript, stop_on_escape=False)
        self.run_worker(self._correr_voz, thread=True, name="voz", exit_on_error=False)

    def _correr_voz(self) -> None:
        # Corre en un hilo aparte: pynput.Listener().join() bloquea,
        # y no puede bloquear el hilo de la interfaz.
        try:
            self._recorder.run_forever()
        except Exception as e:
            self.call_from_thread(self._mostrar_error_voz, str(e))

    def _on_transcript(self, texto: str) -> None:
        # También corre en el hilo de voz: la UI solo se toca a
        # través de call_from_thread, nunca directamente desde acá.
        if not texto.strip():
            return
        respuesta = enrutar(texto)
        speak(respuesta)
        self.call_from_thread(self._mostrar_interaccion, texto, respuesta)

    def _mostrar_interaccion(self, texto: str, respuesta: str) -> None:
        # Se acorta a una línea por parte, a proposito: el panel tiene
        # espacio para pocas filas y una respuesta larga de una skill
        # no debe desbordarlo. La respuesta completa siempre queda
        # dicha en voz alta y guardada en el vault — esto es un
        # resumen glanceable, no la transcripción completa.
        self._ultima_interaccion = (
            f'{_acortar_linea("Dijiste:", f"\"{texto}\"")}\n'
            f"{_acortar_linea('Jarvis:', respuesta)}"
        )
        self.refrescar_todo()

    def _mostrar_error_voz(self, error: str) -> None:
        self._ultima_interaccion = _acortar_linea("Voz desactivada:", error)
        self.refrescar_todo()

    def action_refrescar(self) -> None:
        self.refrescar_todo()

    def action_quit(self) -> None:
        # Sin esto, el listener de voz (bloqueado en otro hilo) nunca
        # retorna y el proceso queda colgado al cerrar con "q".
        if self._recorder is not None:
            self._recorder.stop()
        self.exit()

    def refrescar_todo(self) -> None:
        self._refrescar_vitales()
        self._refrescar_comandos()
        self._refrescar_agenda()
        self._refrescar_gastos()
        self._refrescar_vault()
        self._refrescar_interaccion()

    def _refrescar_vitales(self) -> None:
        ahora = datetime.now().strftime("%H:%M:%S")
        total_notas = sum(vault.contar_notas(s) for s in ("crudo", "medio", "pedidos", "salidas"))
        texto = (
            f"Hora: {ahora}\n"
            f"Micrófono: {'ok' if has_microphone() else 'NO detectado'}\n"
            f"Motor: whisper({config.WHISPER_MODEL_SIZE})+{config.TTS_ENGINE}\n"
            f"Vault: {total_notas} notas, {instrucciones.contar_reglas()} reglas"
        )
        self.query_one("#vitales", Panel).set_texto(texto)

    def _refrescar_comandos(self) -> None:
        lineas = [f"{nombre:<9} {ejemplo}" for nombre, ejemplo in _COMANDOS]
        self.query_one("#comandos", Panel).set_texto("\n".join(lineas))

    def _refrescar_agenda(self) -> None:
        planes = vault.read_notes("salidas", limite=5)
        plan = next((p for p in planes if p.get("tipo") == "plan_diario"), None)
        if not plan:
            texto = 'Sin plan guardado todavía.\nDi: "mi plan de hoy es..."'
        else:
            items = plan.get("items", [])
            texto = "\n".join(f"{i}. {item}" for i, item in enumerate(items, start=1))
            texto = texto or plan.content.strip()
        self.query_one("#agenda", Panel).set_texto(texto)

    def _refrescar_gastos(self) -> None:
        notas = vault.read_notes("medio", limite=20)
        gastos = [n for n in notas if n.get("tipo") == "gasto"]
        if not gastos:
            texto = 'Sin gastos registrados.\nDi: "gasté <monto> en <algo>"'
        else:
            lineas = []
            for g in gastos[:5]:
                items = {k: v for k, v in g.metadata.items() if k not in ("tipo", "titulo", "fecha")}
                detalle = ", ".join(f"{v} {k}" for k, v in items.items())
                lineas.append(f"- {detalle}")
            texto = "\n".join(lineas)
        self.query_one("#gastos", Panel).set_texto(texto)

    def _refrescar_vault(self) -> None:
        conteos = {s: vault.contar_notas(s) for s in ("crudo", "medio", "pedidos", "salidas")}
        texto = "   ".join(f"{s}: {n}" for s, n in conteos.items())
        self.query_one("#vault", Panel).set_texto(texto)

    def _refrescar_interaccion(self) -> None:
        self.query_one("#interaccion", Panel).set_texto(self._ultima_interaccion)


def main() -> None:
    JarvisHUD().run()


if __name__ == "__main__":
    main()

"""
Oidos de JARVIS OS — push-to-talk + STT local.
Autor: Kelvin Gomez

REGLA CRITICA: el microfono SOLO graba mientras se mantiene
presionada la BARRA ESPACIADORA. Nada de wake words, nada de
escucha continua. Al soltar la barra, se transcribe con
faster-whisper (100% local, 100% offline).
"""

import numpy as np
import sounddevice as sd
from pynput import keyboard
from faster_whisper import WhisperModel

import config

_model = None


def _get_model() -> WhisperModel:
    """Carga el modelo de whisper una sola vez (perezoso)."""
    global _model
    if _model is None:
        print(f"[voice_input] cargando modelo whisper '{config.WHISPER_MODEL_SIZE}'...")
        compute_type = "int8" if config.WHISPER_DEVICE == "cpu" else "float16"
        _model = WhisperModel(
            config.WHISPER_MODEL_SIZE,
            device=config.WHISPER_DEVICE,
            compute_type=compute_type,
        )
        print("[voice_input] modelo listo.")
    return _model


def preload() -> None:
    """Carga el modelo en memoria de antemano (lo llama el HUD al arrancar)."""
    _get_model()


def transcribe_array(audio: np.ndarray, sample_rate: int = config.SAMPLE_RATE) -> str:
    """Transcribe un array de audio (float32 mono, 16kHz) ya capturado en memoria."""
    model = _get_model()
    segments, _info = model.transcribe(audio, language="es", beam_size=5)
    return " ".join(seg.text.strip() for seg in segments).strip()


def list_input_devices() -> list[dict]:
    """Dispositivos de entrada de audio disponibles en la maquina."""
    devices = sd.query_devices()
    return [d for d in devices if d["max_input_channels"] > 0]


def has_microphone() -> bool:
    try:
        return len(list_input_devices()) > 0
    except Exception:
        return False


class PushToTalkRecorder:
    """
    Graba SOLO mientras la barra espaciadora esta presionada.
    Al soltarla, transcribe y llama a on_transcript(texto).
    """

    def __init__(self, on_transcript, stop_on_escape: bool = True):
        self._on_transcript = on_transcript
        self._stop_on_escape = stop_on_escape
        self._recording = False
        self._frames: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self._listener: keyboard.Listener | None = None

    def _audio_callback(self, indata, frames, time_info, status):
        if self._recording:
            self._frames.append(indata.copy())

    def _start_recording(self):
        if self._recording:
            return  # la tecla mantenida repite el evento 'press'; ignoramos repeticiones
        self._recording = True
        self._frames = []
        self._stream = sd.InputStream(
            samplerate=config.SAMPLE_RATE,
            channels=1,
            dtype="float32",
            callback=self._audio_callback,
        )
        self._stream.start()
        print("[voice_input] grabando... (suelta la barra para terminar)")

    def _stop_recording(self):
        if not self._recording:
            return
        self._recording = False
        self._stream.stop()
        self._stream.close()
        self._stream = None

        if not self._frames:
            print("[voice_input] no se capturó audio.")
            return

        audio = np.concatenate(self._frames, axis=0).flatten()
        duration_s = len(audio) / config.SAMPLE_RATE
        print(f"[voice_input] transcribiendo {duration_s:.1f}s de audio...")
        text = transcribe_array(audio)
        print(f'[voice_input] se escuchó: "{text}"')

        if text.strip():
            # acuse de recibo inmediato: un beep, no voz (la voz tardaría
            # justo lo que esto busca evitar). Suena mientras el llamador
            # (on_transcript) recién está por enrutar el pedido.
            from core.voice_output import play_ack

            play_ack()

        self._on_transcript(text)

    def _on_press(self, key):
        if key == keyboard.Key.space:
            self._start_recording()

    def _on_release(self, key):
        if key == keyboard.Key.space:
            self._stop_recording()
        if key == keyboard.Key.esc and self._stop_on_escape:
            return False  # corta el listener

    def run_forever(self):
        instrucciones = "[voice_input] mantén presionada la BARRA ESPACIADORA para hablar."
        if self._stop_on_escape:
            instrucciones += " ESC para salir."
        print(instrucciones)
        # se guarda la referencia: sin esto, stop() no tiene forma de
        # llegar al listener desde otro hilo y run_forever() nunca
        # retorna (el proceso queda colgado al intentar salir).
        self._listener = keyboard.Listener(on_press=self._on_press, on_release=self._on_release)
        with self._listener:
            self._listener.join()

    def stop(self):
        """Corta el listener desde otro hilo. Sin esto, un proceso que
        use PushToTalkRecorder en un hilo aparte no puede terminar
        limpio: run_forever() se queda bloqueado para siempre."""
        if self._listener is not None:
            self._listener.stop()

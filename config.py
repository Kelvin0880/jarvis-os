"""
JARVIS OS — configuracion central
Autor: Kelvin Gomez

Un solo lugar para rutas y ajustes. Nada de rutas hardcodeadas
sueltas por el resto del proyecto.
"""

import shutil
import sys
from pathlib import Path

# La consola de Windows por defecto no es UTF-8: sin esto, tildes/emojis
# rompen o se ven como mojibake. Se fuerza aquí porque config.py lo
# importa todo el proyecto, siempre antes del primer print().
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# --- Raiz del proyecto ---
ROOT_DIR = Path(__file__).resolve().parent

# --- Pieza 2: La memoria (vault de Obsidian) ---
VAULT_DIR = ROOT_DIR / "vault"
VAULT_CRUDO = VAULT_DIR / "crudo"      # capturas sin procesar (transcripciones, datos jalados)
VAULT_MEDIO = VAULT_DIR / "medio"      # datos ya limpiados/estructurados
VAULT_PEDIDOS = VAULT_DIR / "pedidos"  # lo que el usuario pidio (comandos, prompts)
VAULT_SALIDAS = VAULT_DIR / "salidas"  # resultados finales (planes, resumenes, reflexiones)

# --- Pieza 3: Voz local ---
PUSH_TO_TALK_KEY = "space"       # tecla que activa la grabacion (barra espaciadora)
SAMPLE_RATE = 16000               # Hz, lo que espera whisper
WHISPER_MODEL_SIZE = "small"      # tiny | base | small | medium (mas grande = mas preciso, mas lento)
WHISPER_DEVICE = "cpu"            # "cuda" si tienes GPU compatible

# Motor de TTS: "xtts" (neuronal, clona tu voz, necesita GPU decente)
# o "piper" (rapido, liviano, corre bien en CPU).
#
# DECISION (Fase C, medida en esta maquina — RTX 4050, 6GB VRAM):
#   XTTSv2: carga del modelo 287.6s, sintesis 1.47-2.86s por frase
#           (rtf~0.5, antes de que empiece a sonar).
#   Piper:  carga en segundos, sintesis practicamente instantanea.
# Segun tu propia regla ("si la latencia es inaceptable para un
# entorno en vivo, usa piper"), XTTS queda descartado como motor
# principal: casi 5 minutos de carga y ~2-3s de silencio antes de
# cada respuesta no es aceptable para un push-to-talk en vivo.
# XTTS sigue disponible (core/voz_xtts.py) por si mas adelante
# preferis clonacion de voz sobre velocidad.
TTS_ENGINE = "piper"
TTS_VOICE = "es_MX-claude-high"   # voz de Piper en espanol neutro (si TTS_ENGINE == "piper")
TTS_VOICES_DIR = ROOT_DIR / "voices"  # donde se guardan los modelos .onnx de Piper

# --- XTTSv2 (si TTS_ENGINE == "xtts") ---
XTTS_MODEL = "tts_models/multilingual/multi-dataset/xtts_v2"
XTTS_LANGUAGE = "es"
XTTS_VOCES_DIR = VAULT_DIR / "voces"  # .wav de referencia para clonar una voz
XTTS_USE_GPU = True  # se ignora si no hay CUDA disponible

# --- Pieza 4: El HUD ---
HUD_REFRESH_SECONDS = 2

# --- Pieza 1: El cerebro ---
SKILLS_DIR = ROOT_DIR / "skills"

# --- Aprendizaje continuo (2026-08-13): reglas 100% locales, sin API ---
CORE_INSTRUCTIONS_PATH = VAULT_MEDIO / "core_instructions.md"
ERRORES_PATH = VAULT_SALIDAS / "errores.md"

# --- Skill clima (auto-instalable): cambiá esto por tu ciudad real ---
# Buenos Aires, Argentina, como valor de arranque — no se asume que sea
# donde estás. Sin esto configurado, la skill de clima avisa en vez de
# fallar en silencio.
UBICACION_NOMBRE = "Buenos Aires"
UBICACION_LAT = -34.6037
UBICACION_LON = -58.3816

# --- Skill workspace: programas del entorno de trabajo ---
# Cada entrada: alias por los que se puede pedir (en minúscula, sin
# tildes no hace falta) y el comando exacto para abrirlo. "godot" y
# "servidor" son plantillas — completá la ruta/comando real cuando los
# tengas instalados; mientras tanto, workspace.py avisa en vez de fallar
# en silencio.
PROGRAMAS = {
    "vscode": {
        "alias": ("vscode", "visual studio code", "codigo", "código", "editor"),
        "comando": ["code" if shutil.which("code") else r"C:\ruta\a\code.cmd"],
    },
    "godot": {
        "alias": ("godot",),
        "comando": [r"C:\ruta\a\Godot.exe"],  # TODO: poné la ruta real
    },
    "servidor": {
        "alias": ("servidor", "server", "base de datos", "database"),
        "comando": [r"C:\ruta\a\tu-servidor.exe"],  # TODO: poné el comando real
    },
}

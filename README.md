# JARVIS OS

Asistente de inteligencia artificial local, modular y autónomo.
Autor: **Kelvin Gomez**.

## La arquitectura (4 piezas)

1. **El cerebro** (`core/router.py` + `skills/`) — enrutador que decide qué skill llamar. Una skill, un propósito.
2. **La memoria** (`vault/`) — todo en Markdown plano, sin base de datos. Si no está en el vault, no pasó.
3. **La voz local** (`core/voice_input.py`, `core/voice_output.py`) — push-to-talk con la barra espaciadora + STT/TTS 100% offline.
4. **El HUD** (`hud/dashboard.py`) — terminal oscura, una sola pantalla, sin scroll.

## Estructura

```
jarvis/
├── iniciar_jarvis.bat      # acceso rápido: doble clic y arranca todo
├── main.py                  # punto de entrada liviano (sin HUD)
├── config.py                 # rutas y ajustes centrales
├── requirements.txt
├── core/
│   ├── router.py               # el cerebro (Paso 3, ampliado en Fase A/B)
│   ├── voice_input.py           # oídos: push-to-talk + whisper (Paso 2)
│   ├── voice_output.py          # boca: despachador de motor de TTS (Paso 2, Fase C)
│   ├── voz_piper.py              # motor de voz activo: Piper + streaming (Fase C)
│   ├── voz_xtts.py                # motor de voz alternativo: XTTSv2 neuronal (Fase C)
│   ├── instrucciones.py         # el "ADN": lee/escribe core_instructions.md (Fase A)
│   ├── bitacora.py               # log diario de interacciones (Fase A)
│   ├── errores.py                # protocolo anti-crash (Fase B)
│   └── auto_skills.py            # skills auto-expandibles (Fase A)
├── skills/
│   ├── metricas.py            # números y gastos (Paso 3)
│   ├── inbox.py                 # resumen matutino, respeta reglas aprendidas (Paso 3 + Fase A)
│   ├── plan.py                   # top 3 del día (Paso 3)
│   ├── vault.py                   # leer/escribir memoria (Paso 3)
│   ├── reflexion.py                # cierra el día + aprende de correcciones (Fase A)
│   ├── workspace.py                 # abre programas del entorno de trabajo (Fase B)
│   ├── music_manager.py              # metadatos de YouTube (Fase B)
│   ├── clima.py                       # auto-instalada la primera vez que se pidió (Fase A)
│   └── _plantillas/
│       └── clima.py                    # plantilla original, no se usa directo
├── hud/
│   └── dashboard.py          # la cara + la voz integrada (Paso 5)
└── vault/
    ├── crudo/                # capturas sin procesar + bitácora diaria
    ├── medio/                 # datos limpios + core_instructions.md
    ├── pedidos/                # lo que se pidió
    ├── salidas/                 # resultados finales + errores.md
    └── voces/                    # audio de referencia para clonar voz (Fase C)
```

## Regla de oro de la voz

El micrófono **solo** graba mientras mantienes presionada la **barra espaciadora**.
Sin wake words, sin escucha continua. Sueltas la barra → se transcribe.

## Cómo usarlo

Uso diario, todo en una sola pantalla (voz + interfaz visual integradas):

```
venv\Scripts\python.exe -m hud.dashboard
```

Alternativa liviana, solo texto en consola, sin interfaz visual (para dejarlo corriendo
en segundo plano o por SSH, por ejemplo):

```
venv\Scripts\python.exe main.py
```

## Instalación

Ya hay un entorno virtual creado en `venv/` con todo instalado. Si necesitas recrearlo desde cero:

```
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe -m piper.download_voices es_MX-claude-high --download-dir voices
```

## Paso 2 — voz local (ya validado)

Voz elegida: **es_MX-claude-high** (español neutro), descargada en `voices/`.

Ya se probó de forma automática, sin necesitar tu voz ni tu mano en el teclado:

- `test_voice_roundtrip.py` — Piper genera audio → Whisper lo transcribe. 3/3 frases con contenido correcto.
- `test_recorder_hardware.py` — graba 3s reales del micrófono por defecto (Headset USB) y los transcribe sin errores.
- Se reprodujo un saludo de prueba por el altavoz con `voice_output.speak(...)` sin excepciones.

Lo único que no se puede probar de forma automática (necesita tu voz real y tu mano en la barra espaciadora):

```
venv\Scripts\python.exe prueba_voz.py
```

Mantén la barra espaciadora, di algo, suéltala. Jarvis va a repetir en voz alta lo que entendió. ESC para salir.

## Paso 3 — enrutador y skills (ya validado)

`core/router.py` clasifica el texto por palabras clave, con prioridad a lo que aparece
al **principio** de la frase (para no confundir la intención principal con una palabra
mencionada de paso — ej. "mi plan de hoy es... responder correos" es un `plan`, no un `inbox`,
aunque contenga "correos").

Las 4 skills ya hacen trabajo real, no son cascarones:

- **`skills/vault.py`** — lee y escribe `.md` con frontmatter YAML en `vault/<subcarpeta>/`. Es la única que toca disco; las demás la importan. *(Esto además cubre el Paso 4 del plan original — memoria y skill vault terminaron siendo el mismo archivo, que es justamente como lo pedía la arquitectura.)*
- **`skills/metricas.py`** — extrae pares número+etiqueta ("120 suscriptores") y los guarda en `medio/`.
- **`skills/plan.py`** — separa el top 3 (por ordinales, comas o "y") y lo guarda en `salidas/`.
- **`skills/inbox.py`** — arma el resumen con lo que ya hay en el vault. **No inventa correos ni agenda**: conectar Gmail/Calendar reales necesita que se agreguen credenciales de esas APIs cuando se quiera dar ese paso.

Se probó todo con texto (sin voz) en `test_router.py` y se encontraron y corrigieron 2 errores reales antes de darlo por bueno:
1. El router mandaba un plan a la skill equivocada por una palabra mencionada de pasada.
2. El analizador del plan dejaba un `":"` suelto como ítem fantasma y por eso perdía la 3ª prioridad real.

Adición no solicitada explícitamente pero necesaria: se agregó reconocimiento de **gastos**
dentro de `metricas.py` (mismo patrón número+etiqueta, pero detecta verbos como
"gasté"/"pagué"/"compré" y lo etiqueta `tipo: gasto` en vez de `tipo: metricas`) y un
caso de **"cierra el día"** dentro de `vault.py` — el HUD y el caso de uso del día real
los necesitaban y no estaban en las 4 skills originales.

El vault quedó limpio de las notas de prueba — las carpetas están vacías, listas para uso real.

## Paso 5 — el HUD (validado, revisión visual confirmada)

```
venv\Scripts\python.exe -m hud.dashboard
```

Una sola pantalla oscura, cuadrícula de 2x3, `overflow: hidden` en todos lados para que
sea físicamente imposible que aparezca una barra de desplazamiento. 6 paneles:

- **Vitales** — hora, estado del micrófono, modelo STT/TTS cargado, total de notas.
- **Comandos** — los 5 comandos de voz disponibles, con ejemplo de cada uno.
- **Agenda** — el último plan del día guardado (o el mensaje por defecto si no hay ninguno).
- **Gastos** — últimos gastos registrados (o el mensaje por defecto si no hay ninguno).
- **Vault** — conteo de notas por subcarpeta, en vivo.
- **Última interacción** — lo último que se dijo y lo que Jarvis respondió.

Se refresca solo cada 2 segundos leyendo el vault, y al instante después de cada
interacción de voz. `q` para salir, `r` para refrescar manualmente.

**La voz vive adentro del HUD.** Al abrirlo, el push-to-talk arranca automáticamente en
segundo plano — no hace falta tener `main.py` corriendo aparte. Esto exigió resolver un
problema real de concurrencia: el listener de teclado de `pynput` bloquea el hilo que lo
corre (`.join()`), así que corre en un hilo aparte del de la interfaz; y sin detenerlo
explícitamente al salir, el proceso queda colgado para siempre al cerrar con "q" (Python
espera a que ese hilo termine antes de terminar). Se agregó un `stop()` real al
grabador y se conectó a la tecla "q", y se probó **headless**: se montó la app con el
listener de voz real activo, se simuló una transcripción completa de punta a punta
(router → skill → vault → voz de vuelta) sin necesitar micrófono humano, se confirmó que
las 6 regiones entran en 80x24 sin superponerse, y se verificó que al cerrar con "q" el
proceso termina limpio — sin esa prueba, el cuelgue no se habría notado hasta sufrirlo
en uso real. ESC ya no cierra la voz dentro del HUD (para no cortarla por accidente
mientras navegas la interfaz) — "q" cierra todo.

## Paso 6 — simulación del "día real" (ya ejecutada)

```
venv\Scripts\python.exe dia_real.py          (silencioso)
venv\Scripts\python.exe dia_real.py --voz     (además lo dice en voz alta)
```

Dispara los 4 momentos del caso de uso en orden — resumen, plan, métricas, cierre del
día — por texto (mismo camino que usaría la voz ya transcrita). Ya se ejecutó: los 4
quedaron guardados en la subcarpeta correcta del vault, y después se limpiaron esos
datos de prueba para dejar el vault real vacío.

## Fase A — aprendizaje continuo y reflexión agentiva (ya validada)

Jarvis lee sus propias reglas antes de responder y las reescribe solo al final del día,
**sin ninguna llamada a un modelo de lenguaje** — se decidió así explícitamente para no
romper el principio de "100% local, sin API" del resto del proyecto (aprender de
correcciones con un LLM real habría exigido una llamada en vivo a un servicio externo).
El aprendizaje es determinista: patrones de texto y reglas, no razonamiento generativo.

- **`vault/medio/core_instructions.md`** — el "ADN" de Jarvis. `core/router.py` lo lee
  al principio de `enrutar()` (silencioso, no hablado) y aplica lo que encuentra —
  por ejemplo, reglas `[inbox] excluir: <palabra>` hacen que `inbox.py` filtre esos
  correos de los resúmenes futuros.
- **`skills/reflexion.py`** ("cierra el día") — relee la bitácora completa del día
  (`vault/crudo/bitacora_<fecha>.md`), busca frases de corrección ("no, Jarvis...",
  "no me muestres...", "dejá de...") y las convierte en reglas nuevas en
  `core_instructions.md`. Solo cuenta como "aprendida" una regla genuinamente nueva —
  pedir "cierra el día" varias veces el mismo día no vuelve a reportar reglas ya conocidas.
- **Skills auto-expandibles (`core/auto_skills.py`)** — si ningún skill existente coincide
  con el pedido, Jarvis busca en un catálogo de plantillas (`skills/_plantillas/`, hoy solo
  `clima.py`). Si hay una coincidencia, pregunta en voz alta: *"He creado una nueva skill,
  ¿deseas que la pruebe?"*. Solo tras una confirmación explícita la copia a `skills/`, la
  importa y corre su propia función `_prueba()` en aislamiento — si esa prueba falla, revierte
  la instalación entera. Nunca se instala ni se ejecuta código nuevo sin ese doble filtro
  (confirmación + autoprueba). Probado de punta a punta: pedido de clima → oferta → confirmación
  → autoprueba → instalación real → respuesta de clima funcionando, con la skill instalada
  permanentemente.

## Fase B — robustez, manejo de errores y sistema operativo (ya validada)

- **Protocolo anti-crash** — `core/router.py` envuelve la ejecución de cada skill en su
  propio `try/except` (un fallo de una skill no tira abajo el proceso) y además tiene una
  red de seguridad exterior que envuelve todo `enrutar()`. Cualquier error se guarda en
  `vault/salidas/errores.md` con contexto, y Jarvis responde con voz natural: *"Hubo un
  problema al ejecutar esa tarea, lo he registrado en tus errores"* — nunca un traceback,
  nunca un silencio. Probado forzando fallos deliberados en una skill.
- **`skills/workspace.py`** — abre programas del entorno de trabajo por comando de voz
  ("abre VS Code", "abre el servidor"). Los comandos reales viven en `config.PROGRAMAS`,
  nunca se ejecuta texto de voz crudo como comando. `godot` y `servidor` son plantillas con
  ruta pendiente — avisan en vez de fallar en silencio hasta que se complete la ruta real.
- **`skills/music_manager.py`** — a partir de un título, genera tags/descripción/metadata
  sugeridos para YouTube y los guarda en `vault/salidas/`.
- **Respuesta rápida (fast-reply)** — apenas termina la transcripción, antes de que el
  enrutador decida qué skill correr, suena un beep corto (`voice_output.play_ack()`, no voz
  — usar voz ahí sería justo la latencia que esto evita) para que Jarvis nunca se sienta
  congelado mientras procesa.

## Fase C — voz neuronal: XTTSv2 vs Piper (decisión tomada con datos reales)

Se instaló y midió XTTSv2 (Coqui TTS) en esta máquina (RTX 4050, 6GB VRAM) para evaluar
si reemplazaba a Piper como motor principal, con clonación de voz como beneficio a favor:

| | Piper (`es_MX-claude-high`) | XTTSv2 |
|---|---|---|
| Carga del modelo | segundos | **287.6s** (~4:48 min) |
| Síntesis por frase | prácticamente instantánea | 1.47s–2.86s antes de sonar (rtf≈0.5) |
| Clonación de voz | no | sí, con un `.wav` de referencia |
| GPU necesaria | no | sí, recomendable |

Siguiendo tu propia regla ("si la latencia es inaceptable para un entorno en vivo, usa
Piper"), **el motor activo queda en Piper** (`config.TTS_ENGINE = "piper"`): casi 5 minutos
de carga y 1.5–3 segundos de silencio antes de cada respuesta no es aceptable para un
push-to-talk en vivo, por más que la calidad de voz de XTTS sea superior. XTTSv2 queda
completo y funcional en `core/voz_xtts.py` por si en el futuro preferís priorizar
clonación de voz sobre velocidad (GPU más rápida, o tolerancia a la espera inicial) —
cambiar de motor es una sola línea en `config.py`, sin tocar el resto del código.

*Nota sobre el modelo de voz que sugeriste (`es_ES-carlota-x_low`): pese al nombre, es un
modelo de calidad **baja** (el sufijo `x_low` lo indica). Se mantiene `es_MX-claude-high`,
ya validado y de calidad alta, como voz activa.*

**Streaming implementado** (para el motor activo, Piper): `voz_piper.synthesize_stream()`
entrega el audio frase por frase a medida que Piper las sintetiza, y
`voice_output.speak()` las reproduce en un `sd.OutputStream` continuo — Jarvis empieza a
hablar con la primera frase lista, sin esperar a que termine de sintetizar el párrafo
completo. Probado con `test_streaming_voz.py`: un texto de 3 frases entrega 3 trozos, y
el audio concatenado por streaming coincide con la síntesis de una sola pasada.

**Clonación de voz** (disponible si en algún momento cambiás a `TTS_ENGINE = "xtts"`): dejá
un `.wav` de ~5 segundos, voz clara, sin ruido de fondo, en `vault/voces/`. `voz_xtts.py`
usa el primero que encuentre (orden alfabético); sin ninguno ahí, usa un locutor de
referencia que ya trae el modelo.

Instalación de XTTS (ya hecha en este `venv/`, documentada por si se recrea desde cero):

```
venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu126
venv\Scripts\python.exe -m pip install torchaudio --index-url https://download.pytorch.org/whl/cu126
venv\Scripts\python.exe -m pip install torchcodec --index-url https://download.pytorch.org/whl/cu126
venv\Scripts\python.exe -m pip install coqui-tts "transformers<5.0"
```

`coqui-tts` es el fork comunitario que reemplaza al paquete `TTS` original (Coqui Inc.
cerró). El pin `transformers<5.0` es necesario: la versión 5.x rompe la carga del modelo
XTTS con este `coqui-tts`. El modelo (~1.8GB) se descarga solo la primera vez que corre
`voz_xtts.preload()`; hace falta aceptar sus términos de uso una sola vez (variable de
entorno `COQUI_TOS_AGREED=1`, o respondiendo "y" al prompt interactivo).

## Acceso rápido (uso diario)

Para no tener que abrir una terminal cada vez:

- **Doble clic en `iniciar_jarvis.bat`** — valida que el entorno virtual exista y arranca
  el HUD con voz integrada. Si falla, muestra el error y espera que lo leas antes de cerrar
  la ventana.
- **Acceso directo "Jarvis OS" en el Escritorio** — apunta al mismo `.bat`; es el atajo
  más rápido para uso diario.

## Estado

- [x] Paso 1 — estructura de directorios y `requirements.txt`
- [x] Paso 2 — voz local (push-to-talk + whisper + piper) — confirmado
- [x] Paso 3 — enrutador y skills
- [x] Paso 4 — memoria (vault) — resuelto dentro de `skills/vault.py`
- [x] Paso 5 — HUD — confirmado visualmente, y ahora con la voz integrada adentro
- [x] Paso 6 — simulación del "día real" — ejecutada y verificada
- [x] Todo el proyecto reescrito en español neutro (código, voz, documentación)
- [x] HUD + voz unificados en un solo punto de entrada (`hud/dashboard.py`), con cierre limpio verificado
- [x] Fase A — aprendizaje continuo y skills auto-expandibles, 100% local sin API
- [x] Fase B — protocolo anti-crash, skills de sistema operativo, respuesta rápida
- [x] Fase C — motor de voz neuronal evaluado con datos reales; Piper confirmado como
      motor activo (streaming agregado); XTTSv2 disponible como alternativa

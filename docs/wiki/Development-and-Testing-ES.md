> **Idioma / Language:** [Read in English](https://github.com/ShaneGooseman/visonic/wiki/Development-and-Testing) | **Español**

# Desarrollo y pruebas

Esta página describe cómo se verifica la integración, cuáles son las líneas base de calidad y qué problemas
conocidos siguen abiertos. Está dirigida a quien modifica el código, no al usuario final.

- Historial canónico de cambios: [`CHANGELOG.md`](https://github.com/ShaneGooseman/visonic/blob/master/CHANGELOG.md)
- Copia local de la wiki: [`docs/wiki/`](https://github.com/ShaneGooseman/visonic/tree/master/docs/wiki)

## Capas: qué se puede probar sin Home Assistant

```
custom_components/visonic/
  __init__.py      alta/baja, servicios, migraciones          -> requiere Home Assistant
  config_flow.py   configuración, opciones, zeroconf, reconfigure -> requiere Home Assistant
  core/            cliente, transporte, coordinadores, registry    -> requiere Home Assistant
  protocol/        framing, CRC, despatcher, secuenciador, decodificado -> Python puro
```

`protocol/` solo importa la biblioteca estándar y sus módulos hermanos, así que puede ejecutarse directamente desde
los tests. Eso es lo que hace posible el arnés de tramas doradas: **el protocolo se puede ejercitar sin panel, sin
Home Assistant y sin red.**

## Verjas de calidad

El análisis estático está configurado en [`pyproject.toml`](https://github.com/ShaneGooseman/visonic/blob/master/pyproject.toml).
Todo cambio debe pasar:

```bash
python -m unittest discover -s tests -v      # tests funcionales, regresión y guardas
python scripts/quality_gate.py               # Ruff + Mypy contra la línea base registrada
```

| Verja | Línea base | Notas |
| --- | --- | --- |
| `unittest` | **55 tests, todos en verde** | 32 funcionales + 6 de tramas doradas + 4 de dependencias del manifiesto + 7 de resolución de entidades + 6 de guardas del decodificador |
| `Home Assistant tests` | **7 tests en dos versiones** | matriz `2026.5.1` / `2026.10.4`, más un smoke test de importación en `2026.11.3` |
| `ruff` (`E9`, `F`, `B`, `I`) | 263 hallazgos | Repositorio completo; conjunto de reglas fijado en `pyproject.toml`, `examples/` excluido |
| `mypy` | 367 errores en 13 ficheros | Dominan `protocol/visonic.py` y `core/client.py` |
| Tier de tolerancia cero | **0 hallazgos** | `E9`, `F63`, `F7`, `F82`, `F821`: errores de sintaxis y nombres indefinidos |
| CI | workflows `Quality gates` y `Run Tests` | `hassfest` y la validación de HACS también en cada push |

No se espera que Ruff y Mypy estén limpios. La verja es un **trinquete**:
[`scripts/quality_baseline.json`](https://github.com/ShaneGooseman/visonic/blob/master/scripts/quality_baseline.json)
registra cuántos hallazgos produce cada regla en cada fichero, y
`python scripts/quality_gate.py` falla cuando un fichero gana hallazgos, cuando aparece un fichero nuevo con
hallazgos, o cuando una regla que estaba limpia empieza a saltar. Las mejoras se reportan pero nunca hacen fallar la
verja, y se pueden consolidar con `--update`.

Ambas herramientas están fijadas (`ruff 0.17.6`, `mypy 2.4.1`) y la verja se niega a ejecutarse con otra versión, de
modo que las cifras son comparables entre máquinas y ejecuciones de CI.

### Guarda de dependencias

`tests/test_manifest_dependencies.py` recorre los imports **de módulo e incondicionales** y comprueba la regla en las
dos direcciones:

* un módulo de terceros que se importa debe figurar en `requirements` de `manifest.json`;
* un módulo que ya aporta Home Assistant (`homeassistant`, `voluptuous`, `requests`) **no** debe figurar.

Es el único conjunto de imports que puede romper `async_setup_entry` antes de ejecutarse, y los dos errores son
fáciles de cometer. La integración importaba `aioesphomeapi` sin declararlo, lo que falla en una instalación limpia
con una traza que el usuario no puede interpretar; y declarar `requests` (dependencia de HA) hace que `hassfest`
rechace la integración con `[REQUIREMENTS] Requirement requests is a dependency of Home Assistant itself and must not
be listed in the manifest of a custom integration`, que es exactamente lo que ocurrió al añadir esta guarda. Los
imports dentro de funciones (perezosos), dentro de `if` (las ramas de MicroPython) y dentro de `try` (los fallbacks
autónomos) se ignoran a propósito.


## El arnés de tramas doradas

`tests/test_protocol_golden.py` ejecuta el `VisonicProtocol` real y compara todo lo observable con snapshots
versionados en `tests/golden/`:

| Snapshot | Qué bloquea |
| --- | --- |
| `protocol_rx_powerlink.json` | Flujo de bytes → eventos emitidos, respuestas en cola (prioridad, comando, opciones, respuestas esperadas), estado decodificado y **todas las líneas de log**, en modo `POWERLINK` |
| `protocol_rx_bridged.json` | El mismo flujo en modo `POWERLINK_BRIDGED`, es decir, el modo usado junto a `visonic_proxy` |
| `protocol_dispatch.json` | Para los 27 tipos de recepción: qué handler se ejecuta, el resultado de `condition`/`pushchange` y el texto literal de log de la capa de despacho |
| `protocol_tx_queue.json` | Los mensajes y prioridades exactos que se encolan para un conjunto fijo de comandos (incluidos los `E1 …` del puente) |

Dos pruebas adicionales cubren el formato de cable de extremo a extremo: un PDU en crudo debe escribirse tal cual, y
una entrada de comando debe recibir cabecera, checksum y pie del despatcher.

Ejecutarlos:

```bash
python -m unittest tests.test_protocol_golden -v
```

Si un snapshot difiere, el test escribe `<nombre>.json.actual` junto al fichero guardado y falla, para poder revisar
la diferencia línea a línea.

### Cuándo regenerar los snapshots

Solo cuando el cambio **debe** alterar el comportamiento, y revisando antes la diferencia:

```bash
UPDATE_GOLDEN=1 python -m unittest tests.test_protocol_golden -v   # bash
$env:UPDATE_GOLDEN="1"; python -m unittest tests.test_protocol_golden   # PowerShell
```

Para trabajo puramente interno (refactor, logging, rendimiento) los snapshots deben quedar intactos: esa es la prueba
de que el cambio preserva el comportamiento.

### Qué no cubre el arnés

- `_handle_msgtypeA7` no se ejecuta porque hace `from .. import …`, que solo resuelve cuando el módulo se importa como
  `custom_components.visonic.protocol.visonic` (dentro de Home Assistant). Su enrutado sí está cubierto por el snapshot de despacho.
- Los mensajes `B0` y `F4` solo se ejercitan con contenido sintético; el decodificado profundo de EPROM e imágenes no está cubierto.
- La capa de Home Assistant (`core/`, entidades, config flow) no está cubierta: todavía no hay tests de integración con
  `pytest-homeassistant-custom-component`.

## Pruebas de nivel Home Assistant

`tests/ha/` ejecuta la integración dentro de una instancia real (de prueba) de Home Assistant. Es la capa que la
batería `unittest`, libre de dependencias, no alcanza, y la que permitió cambiar el ciclo de vida de la entrada con
seguridad:

| Fichero | Qué cubre |
| --- | --- |
| `tests/ha/test_config_flow.py` | formulario inicial, paso Ethernet con la sonda de conexión simulada (éxito y rechazo) y un número de panel duplicado que aborta con `already_configured` |
| `tests/ha/test_setup_entry.py` | ciclo de vida de la entrada: número de panel ausente o duplicado termina en `SETUP_ERROR` con el motivo en `entry.reason`, más la regla de coincidencia de `findClient` |

Para ejecutarlas (Linux/macOS):

```bash
python -m pip install pytest-homeassistant-custom-component==0.13.330
python -m pip install \
  -c "$(python -c 'import pathlib, homeassistant; print(pathlib.Path(homeassistant.__file__).parent / "package_constraints.txt")')" \
  serialx
python -m pytest tests/ha -q
```

`aioesphomeapi` no se instala ahí a propósito: el transporte lo importa de forma defensiva porque solo hace falta para
los proxies serie de ESPHome, y su versión actual exige una `cryptography` más nueva que la que fija Home Assistant.

Dos notas de entorno que conviene conocer antes de intentar ejecutarlas en local:

* **Windows no es compatible.** `homeassistant.runner` importa `fcntl` y `resource`, y el arnés bloquea los sockets que
  necesita el bucle de eventos.
* **Requiere Python 3.14.** En Python 3.13 el build más reciente disponible fija Home Assistant 2026.2.3, anterior al
  `SerialPortSelector` que importa `config_flow`, así que la integración no se puede ni importar.

### Qué versiones de Home Assistant están cubiertas

`homeassistant` en `hacs.json` es el *mínimo* (`2026.5.1`), heredado del fork. Nunca se había verificado hasta que
existe esta capa de pruebas; ahora cada extremo del rango se ejercita en cada push:

| Job | Home Assistant | Qué demuestra |
| --- | --- | --- |
| `HA 2026.5.1` | mínimo declarado | toda la batería pasa en la versión soportada más antigua |
| `HA 2026.10.4` | arnés más reciente disponible | toda la batería pasa en una release actual |
| `Import on HA 2026.11.3` | Home Assistant más reciente | la integración y **todos los módulos de plataforma** importan sin errores |

El último existe porque `pytest-homeassistant-custom-component` se publica poco *después* de cada release de Home
Assistant: en el momento de escribir esto el arnés más nuevo fija `2026.10.4`, mientras que la versión con la que se
ejecuta realmente esta integración es `2026.11.3`. Una API de Home Assistant eliminada o renombrada es la rotura más
probable y aparece al importar, así que importar la integración y todas sus plataformas contra esa versión exacta ya
la detecta (así se encontró el `SerialPortSelector` que faltaba). Cuando el arnés se ponga al día, basta con subir la
entrada de la matriz.

La batería `unittest` sigue sin dependencias de terceros, así que se ejecuta en cualquier entorno con Python 3.13.

## Banco del camino de recepción

`tests/bench_protocol_rx.py` mide cuántas veces por segundo se puede decodificar una ráfaga representativa de 1.404 B.
Se le pasa el árbol a medir, de modo que se pueden comparar dos versiones:

```bash
python tests/bench_protocol_rx.py ../visonic_baseline/custom_components/visonic 300
python tests/bench_protocol_rx.py custom_components/visonic 300
```

Resultado de referencia del trabajo de `1.1.0` (mismo equipo, 300 iteraciones):

| Nivel de log | Antes | Después | Ganancia |
| --- | --- | --- | --- |
| `WARNING` (producción) | 51 flujos/s | **171 flujos/s** | **×3,35** |
| `DEBUG` | 39 flujos/s | **92 flujos/s** | **×2,36** |

La ganancia viene de eliminar las tres funciones anidadas que se creaban por **cada byte** recibido, de no
reconstruir la tabla de despacho (ni formatear tres `toString()` del PDU completo) en cada paquete, y de no calcular
el CRC que solo servía para logs cuando un PDU falla.

## Regla para cambios seguros

1. Ejecutar los tests y el banco **antes** de tocar nada y anotar los números.
2. Hacer el cambio.
3. Repetir los tests. Si un snapshot difiere y el cambio no debía alterar el comportamiento, **revertir**.
4. Repetir el banco y anotar la diferencia en el pull request.

El arnés cubre la capa de protocolo y `tests/ha` cubre el andamiaje de Home Assistant con mocks. **Ninguno puede demostrar que una entidad se crea correctamente contra un panel real.** Un cambio en esa área (`async_add_alarm`, el nombrado de entidades, `update_before_add`) necesita un registro de arranque de la instalación afectada antes y después, no solo el verde de las pruebas: la regresión de 1.1.4 pasó todas las pruebas y aun así rompió una instalación que funcionaba.

## Problemas conocidos (sin corregir en `1.1.5`)

Se detectaron al auditar el camino de recepción y quedan documentados aquí para no perderlos. La severidad refleja el
impacto en estabilidad o funcionalidad.

| Severidad | Problema | Ubicación |
| --- | --- | --- |
| Alta | `_add_message_to_send_queue` encola con `loop.call_soon_threadsafe` desde el propio bucle de eventos, así que el mensaje no está en la cola cuando el llamante la consulta; por eso `setPanelBaud` informa de éxito antes de enviar el comando | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_add_message_to_send_queue`, `setPanelBaud` |
| Alta | Entidades de alarma por partición: el intento de 1.1.4 de hacer idempotente su creación rompió la creación de entidades en una instalación real (estado de la alarma perdido, zonas sin nombre de dispositivo ni estado) y se revirtió en 1.1.5. La causa raíz **no está identificada**, así que hace falta un registro de arranque de un panel con varias particiones antes de volver a tocarlo | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_add_alarm` |
| Alta | `reset_vars()` asigna variables del secuenciador sin `nonlocal`, así que el estado no se reinicia realmente | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `reset_vars` |
| Alta | `cleanup_stale_entities` usa un patrón que ningún `entity_id` real cumple, así que nunca elimina nada | [`__init__.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/__init__.py) |
| Media | El despatcher sondea cada 10 ms mientras espera respuesta (hasta 10 s por intercambio) | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_despatcher` |
| Media | El panel de alarma reconstruye todo su diccionario de estado (`merge` + `deepcopy`) en cada evento, con refresco forzado | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_update` |
| Baja | `serialx` no está fijado en `manifest.json`; aún no se ha verificado la versión que trae HA 2026.5.1 | [`manifest.json`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/manifest.json) |
| Media | `VisonicSchema.getConfig()` devuelve `str()` de los marcadores de voluptuous, así que las entradas creadas por zeroconf arrastran claves basura | [`core/schema.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/core/schema.py) |
| Baja | `examples/` (1,8 kLOC) se distribuye dentro del directorio de la integración | [`examples/`](https://github.com/ShaneGooseman/visonic/tree/master/custom_components/visonic/examples) |
| Baja | Argumentos por defecto mutables (`partitions={1,2,3}`, `options=[]`, `d={}`) | varios módulos |

Cualquier cambio que modifique **cuándo** o **qué** se envía al panel debe validarse contra un panel físico o contra
un [`visonic_proxy`](https://github.com/ShaneGooseman/visonic_proxy) en marcha antes de publicarse. Los snapshots
dorados demuestran que el protocolo hace lo mismo para la misma entrada; no pueden demostrar que una nueva
temporización sea segura para hardware real.

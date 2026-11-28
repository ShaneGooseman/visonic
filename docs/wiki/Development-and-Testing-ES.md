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

Ejecutar desde la raíz del repositorio antes de abrir un cambio:

```bash
python -m unittest discover -s tests -v     # tests funcionales + regresión
python -m ruff check custom_components/visonic
python -m mypy custom_components/visonic --ignore-missing-imports
```

Líneas base actuales (release `1.1.1`):

| Verja | Línea base | Notas |
| --- | --- | --- |
| `unittest` | **38 tests, todos en verde** | 32 funcionales + 6 de tramas doradas |
| `ruff` | 670 hallazgos | Mayoritariamente estilo; el repositorio aún no tiene `ruff.toml`, así que el conjunto de reglas depende de la configuración local |
| `mypy` | 399 errores en 17 ficheros | Dominan `protocol/visonic.py` (249) y `core/client.py` (83) |
| CI | `.github/workflows/tests.yaml` ejecuta solo `unittest` | `hassfest` y la validación de HACS también se ejecutan en cada push |

Los recuentos de Ruff y Mypy **no** son un objetivo a alcanzar de una vez; están registrados para que los cambios
futuros no empeoren las cifras.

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

## Problemas conocidos (sin corregir en `1.1.1`)

Se detectaron al auditar el camino de recepción y quedan documentados aquí para no perderlos. La severidad refleja el
impacto en estabilidad o funcionalidad.

| Severidad | Problema | Ubicación |
| --- | --- | --- |
| Crítica | Las entidades de alarma por partición se crean pero no se registran en `runtime_data`, así que una recarga deja entidades huérfanas y puede colisionar en `unique_id` | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_add_alarm` |
| Alta | `_add_message_to_send_queue` encola con `loop.call_soon_threadsafe` desde el propio bucle de eventos, así que el mensaje no está en la cola cuando el llamante la consulta; por eso `setPanelBaud` informa de éxito antes de enviar el comando | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_add_message_to_send_queue`, `setPanelBaud` |
| Alta | `reset_vars()` asigna variables del secuenciador sin `nonlocal`, así que el estado no se reinicia realmente | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `reset_vars` |
| Alta | Los `entity_id` de la respuesta del servicio de zonas y de los eventos de comando se construyen a mano (`binary_sensor.visonic_z01`) y no coinciden con los reales (`binary_sensor.visonic_z01_zone`) | [`core/client.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/core/client.py) `_populateSensorDictionary`, `async_service_panel_zoneinfo` |
| Alta | `cleanup_stale_entities` usa un patrón que ningún `entity_id` real cumple, así que nunca elimina nada | [`__init__.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/__init__.py) |
| Alta | `async_setup_entry` devuelve `False` en lugar de lanzar `ConfigEntryError`/`ConfigEntryNotReady`, así que los fallos no reintentan y no llevan mensaje | [`__init__.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/__init__.py) |
| Media | Los handlers `A3`/`A6` no validan el byte de secuencia; `data[1] == 0` produce `IndexError` dentro del handler | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_handle_msgtypeA3`, `_handle_msgtypeA6` |
| Media | El índice directo en `pmZoneTypeKey` puede lanzar `KeyError` antes de la comprobación de modo | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_handle_msgtypeA6` |
| Media | El despatcher sondea cada 10 ms mientras espera respuesta (hasta 10 s por intercambio) | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_despatcher` |
| Media | El panel de alarma reconstruye todo su diccionario de estado (`merge` + `deepcopy`) en cada evento, con refresco forzado | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_update` |
| Media | `aioesphomeapi` y `requests` se importan pero no se declaran en `manifest.json`, y `serialx` no está fijado | [`manifest.json`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/manifest.json) |
| Media | `VisonicSchema.getConfig()` devuelve `str()` de los marcadores de voluptuous, así que las entradas creadas por zeroconf arrastran claves basura | [`core/schema.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/core/schema.py) |
| Media | La entidad de imagen nunca pasa a no disponible cuando el panel desaparece | [`image.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/image.py) |
| Baja | `examples/` (1,8 kLOC) se distribuye dentro del directorio de la integración | [`examples/`](https://github.com/ShaneGooseman/visonic/tree/master/custom_components/visonic/examples) |
| Baja | Argumentos por defecto mutables (`partitions={1,2,3}`, `options=[]`, `d={}`) | varios módulos |
| Baja | No hay `pyproject.toml`/`ruff.toml`/`mypy.ini`, así que los resultados del análisis estático no son reproducibles | raíz del repositorio |

Cualquier cambio que modifique **cuándo** o **qué** se envía al panel debe validarse contra un panel físico o contra
un [`visonic_proxy`](https://github.com/ShaneGooseman/visonic_proxy) en marcha antes de publicarse. Los snapshots
dorados demuestran que el protocolo hace lo mismo para la misma entrada; no pueden demostrar que una nueva
temporización sea segura para hardware real.

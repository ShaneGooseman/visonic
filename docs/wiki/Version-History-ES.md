> **Idioma / Language:** [Read in English](https://github.com/ShaneGooseman/visonic/wiki/Version-History) | **Español**

# Versiones e historial

Este fork se versiona de forma independiente del proyecto original. La versión que muestran Home Assistant y HACS es la declarada en [`manifest.json`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/manifest.json) (`"version"`), y cada release se publica como tag de Git más una [release de GitHub](https://github.com/ShaneGooseman/visonic/releases).

- Historial canónico de cambios: [`CHANGELOG.md`](https://github.com/ShaneGooseman/visonic/blob/master/CHANGELOG.md)
- Todas las releases: [Releases](https://github.com/ShaneGooseman/visonic/releases)

## `1.2.0` — 2026-12-03

Release: [`v1.2.0`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.2.0)

**Versión mínima de Home Assistant fijada en `2026.12.0`.** A partir de esta release la integración solo es compatible con Home Assistant `2026.12.0` o superior (Python 3.14+).

### Cambiado / Compatibilidad
- **`core/client.py`:** Eliminado el import de `UNDEFINED` y `UndefinedType` desde `homeassistant.helpers.entity` (retirado en HA 2026.12.0); `suggested_area` se pasa a `device_registry.async_get_or_create` únicamente cuando tiene valor.
- **`alarm_control_panel.py`:** `self._attr_device_info` pasa a construirse con `DeviceInfo(...)` en lugar de un `dict` plano, alineado con el modelo `dataclass` de `DeviceInfo` en HA 2026.11/2026.12.
- **`hacs.json` y CI:** Versión mínima fijada en `2026.12.0` y `.github/workflows/ha-tests.yaml` (`import-smoke`) actualizado a `2026.12.0`.

## `1.1.7` — 2026-11-29

Release: [`v1.1.7`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.7)

Limpieza de deuda: código muerto retirado, argumentos mutables eliminados y los prototipos fuera del directorio de la
integración. **El comportamiento no cambia**: los snapshots dorados del protocolo y del secuenciador son idénticos antes
y después.

### Retirado
- **`cleanup_stale_entities`**: borraba toda entidad cuyo `entity_id` casara con `visonic_[zsx]\d\d`, sin comparar contra lo que la integración ofrece y al principio del alta. El patrón no casa con nada de lo que genera el código actual, así que era inerte, pero ampliarlo habría borrado todas las entidades de zona en cada arranque. La limpieza segura (`core.registry.rationalise_panel_devices`, en `STARTUP_SUCCESS` con las listas vivas) no se toca.

### Cambiado
- **`examples/` pasa a la raíz del repositorio**, así que los prototipos de línea de comandos, la plantilla Jinja2 y las plantillas ESPHome dejan de distribuirse por HACS. El componente solo contiene ya lo que carga Home Assistant. Actualizadas ~24 referencias de la documentación y las reglas por ruta de `pyproject.toml`.
- **Tres de los cuatro ejemplos estaban rotos y vuelven a funcionar**: `simple_example.py` y `complete_example.py` heredaban de `AlTransport`, que ya no existe, y `MessageDecoder.py` construía el protocolo fuera de una corrutina.

### Corregido
- **Los cinco argumentos por defecto mutables que quedaban** (`B006`/`B008`): `sendCommand(partitions)`, `requestPanelCommand(partitions)` (abstracta e implementación), `sendPanelUpdate(d)` y `chunky(data)`. En todos los casos el cuerpo ya trataba `None` como «todas las particiones» o «sin datos».
- **Una expresión de `sendCommand` que llamaba dos veces a `list(partitions)`** y no era segura frente a `None`.

### Notas
- **`serialx` se queda sin fijar a propósito:** Home Assistant instala los requisitos de integraciones personalizadas con su `package_constraints.txt`, que fija `serialx` por versión, así que un pin exacto fuera de ese rango haría fallar la instalación del requisito.
- Mejoran los suelos de calidad: Ruff 263 → 257, mypy 367 → 366. Problemas conocidos: 6 → 3, todos de temporización o rendimiento.
- Prueba nueva: `tests/ha/test_no_registry_cleanup.py` (2 pruebas), que impide que vuelva un borrado incondicional del registro.

## `1.1.6` — 2026-11-28

Release: [`v1.1.6`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.6)

Soporte de particiones rehecho sobre el código que funciona (`1.1.3`), con la prueba de regresión que faltaba. **Para
un panel sin particiones el comportamiento es idéntico al de `1.1.5` por construcción:** el código nuevo solo se ejecuta
cuando el panel reporta más de una partición en uso.

### Corregido
- **Causa raíz de la rotura de `1.1.4`, identificada:** el registro de depuración de una instalación real mostró `Partitions in use None`, así que el código de particiones reescrito en `1.1.4` nunca se ejecutaba ahí. El único cambio efectivo era dejar de pasar `update_before_add=True`, y el log muestra además que la entidad de alarma se crea **~16 s antes de que el panel envíe ningún dato**; `VisonicAlarm.async_update()` es quien fija su `device_info` y su estado, así que sin esa marca la entidad se añadía sin dispositivo y sin estado.

### Añadido
- **Entidades por partición, rehecho de forma mínima:** se conserva la estructura de `1.1.3` (entidad principal con `partition=None`, `resetPartition(0)` en el despacho posterior) junto con `update_before_add=True`. Lo único nuevo es el registro de las entidades por partición en `runtime_data.partition_entities` y el salto de las ya creadas, para que un despacho repetido no añada duplicados.
- **`tests/ha/test_alarm_entity_creation.py`** (5 pruebas), incluida la que habría evitado la regresión: que se pase `update_before_add=True` y que `async_update()` produzca el `device_info` y el estado.
- **Capa de Home Assistant: 12 pruebas** en `2026.5.1` y `2026.10.4`, más el smoke test de importación en `2026.11.3`.

## `1.1.5` — 2026-11-28

Release: [`v1.1.5`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.5)

**Retira la `1.1.4`.** Esa versión rompió la creación de entidades en una instalación real: el estado de la alarma
desapareció y las zonas se mostraron sin su nombre de dispositivo ni su estado. Volver a `1.1.3` lo arreglaba.

El código de la integración es **idéntico al de `1.1.3`** — verificado con `git diff v1.1.3 -- custom_components/`,
que solo muestra las cadenas de versión y la corrección de la cola de envío.

### Retirado
- **Entidades de alarma por partición (el cambio de `1.1.4`):** se restaura el código de `1.1.3`. La reescritura introducía dos diferencias de comportamiento que ninguna prueba cubría contra un panel real: se llamaba a `resetPartition(0)` antes de añadir la entidad principal en lugar de después, y se dejaba de pasar `update_before_add=True`, así que `async_update()` —que establece el estado de la entidad y su `device_info`— ya no se ejecutaba antes del primer volcado de estado. Ninguna está confirmada como causa raíz; se retiran ambas y el trabajo se rehará con evidencia del registro de arranque.

### Corregido
- **La cola de envío se rellena de forma síncrona** (`_add_message_to_send_queue`). `loop.call_soon_threadsafe` difería el mensaje a la iteración siguiente mientras que `_reset_global_variables()` sustituye el objeto de la cola, así que un mensaje podía aterrizar en una cola ya reemplazada y no llegar nunca al cable. El sondeo de puente `E1 01 00 43` del estado `LookForPowerlinkBridge` se perdía así. Además hacía que `setPanelBaud` informara de éxito antes de enviar y ocultaba los mensajes pendientes a la deduplicación de `find()`.

### Añadido
- **Arnés del secuenciador** (`tests/test_sequencer_golden.py`) con reloj falso y sleeps virtuales, y **`tests/test_send_queue.py`** (3 pruebas).

## `1.1.4` — 2026-11-28

> **⚠️ Retirada:** esta release rompió la creación de entidades en una instalación real (estado de la alarma perdido,
> zonas sin nombre de dispositivo ni estado). Usa `1.1.3` o `1.1.5`. Las notas se conservan como registro.

Release: [`v1.1.4`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.4)

Corrección de las entidades de alarma por partición, sin cambios en la temporización de las comunicaciones. Solo
afecta a paneles con varias particiones, donde antes las entidades podían perderse.

### Corregido
- **Entidades de alarma por partición:** se registran en `runtime_data.partition_entities` y su creación es idempotente e independiente del orden. Antes, una petición de particiones que llegaba antes de existir la entidad principal era un no-op silencioso, así que las particiones no se añadían nunca, y un segundo disparo habría creado entidades nuevas con el mismo `unique_id`. Ahora las particiones se evalúan cada vez que se crea la principal, un disparo repetido reutiliza las entidades registradas y al descargar la integración la traza se limpia. Se deja de pasar `update_before_add` (en desuso).

### Añadido
- **`tests/ha/test_partition_entities.py`** (7 pruebas): entidad principal más una por partición, petición de particiones antes de existir la principal, disparos repetidos sin duplicados, partición descubierta más tarde, exclusión de la partición 0, panel sin particiones y liberación de la traza al descargar.

### Notas
- La descripción anterior de este problema («entidades huérfanas y colisión de `unique_id` al recargar») **no era reproducible**: `async_unload_platforms` elimina las entidades y el registro las reutiliza por `unique_id`. El defecto real era más pequeño y es el que se corrige aquí.
- Capa de Home Assistant: **14 pruebas** en `2026.5.1` y `2026.10.4`.

## `1.1.3` — 2026-11-28

Release: [`v1.1.3`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.3)

Corrección de defectos de funcionalidad con **la misma temporización** de las comunicaciones con el panel o el proxy,
más la primera capa de pruebas de Home Assistant. Solo cambia el comportamiento observable donde antes había un fallo.

### Corregido
- **Servicio `alarm_panel_zoneinfo` y eventos de comando:** los `entity_id` se construían desde los datos del panel (`binary_sensor.visonic_z01`) en lugar del identificador que genera Home Assistant (`binary_sensor.visonic_z01_zone`), así que todas las entradas publicadas apuntaban a entidades inexistentes. Ahora se resuelven desde las entidades rastreadas (con el registro como respaldo) y respetan los renombrados del usuario; si la entidad aún no existe, se omite.
- **`async_setup_entry`:** deja de devolver `False`, que dejaba la entrada en `SETUP_ERROR` sin reintento ni mensaje. Un número de panel ausente o duplicado termina en `SETUP_ERROR` con un motivo explícito; un panel inalcanzable lanza `ConfigEntryNotReady` para que Home Assistant reintente el alta con retroceso.
- **Guardas del decodificador:** los paquetes `A3`/`A6` con byte de secuencia 0 o payload truncado se rechazan en vez de lanzar `IndexError` dentro del handler (la excepción se silenciaba y el paquete se perdía sin rastro).
- **Entidad de imagen:** expone `available`, de modo que pasa a no disponible cuando se pierde la conexión con el panel.
- **`aioesphomeapi`:** se importa de forma defensiva. Solo hace falta para los proxies serie de ESPHome, y su importación incondicional impedía cargar la integración sin él; además su versión actual exige una `cryptography` más nueva que la que fija Home Assistant.

### Añadido
- **Capa de pruebas de Home Assistant (`tests/ha/`):** flujo de configuración y ciclo de vida de la entrada, ejecutada contra `2026.5.1` (mínimo declarado) y `2026.10.4` (arnés más reciente disponible), más un smoke test de importación sobre `2026.11.3`.
- **Pruebas unitarias:** resolución de `entity_id` (7) y guardas del decodificador (6), ambas verificadas por sabotaje.
- **CI:** workflow `Home Assistant tests`.

### Notas
- **55** pruebas se ejecutan sin Home Assistant (`unittest`) y **7** más dentro de él (`pytest`), 62 en total.
- El riesgo de `KeyError` en `pmZoneTypeKey` que se documentó antes **no era reproducible** y se ha retirado de la lista de problemas conocidos: es una tupla de 17 elementos y el índice se enmascara con `& 0x0F`.

## `1.1.2` — 2026-11-28

Release: [`v1.1.2`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.2)

Release de infraestructura de calidad: **sin cambios de comportamiento** respecto a `1.1.1`. Registra la deuda
técnica que ya existía para que solo pueda bajar, y corrige una dependencia que podía impedir que la integración
cargara en una instalación limpia. Ver [Desarrollo y pruebas](https://github.com/ShaneGooseman/visonic/wiki/Development-and-Testing-ES)
para saber cómo ejecutar las verjas.

### Añadido
- **`pyproject.toml`** con el conjunto de reglas de Ruff (`E9`, `F`, `B`, `I`) y la configuración de Mypy fijados, de modo que las cifras son reproducibles y no dependen de la versión de la herramienta instalada.
- **Verja de calidad con trinquete** (`scripts/quality_gate.py` + `scripts/quality_baseline.json`): falla cuando un fichero gana hallazgos, cuando aparece uno nuevo con hallazgos o cuando una regla que estaba limpia empieza a saltar. Las mejoras se reportan y se consolidan con `--update`.
- **Workflow `Quality gates`** en cada push y pull request, con las versiones de las herramientas fijadas.
- **Guarda de dependencias del manifiesto** (`tests/test_manifest_dependencies.py`), comprobada en ambas direcciones: todo módulo de terceros importado al cargar debe estar declarado, y los módulos que aporta Home Assistant no deben estarlo.

### Corregido
- **`aioesphomeapi` declarado en `manifest.json`:** se importaba al cargar la integración sin figurar como requisito, lo que rompe la importación en una instalación limpia en la que no esté instalada la integración ESPHome. Se deja sin fijar a propósito; `requests` sigue sin declararse porque es una dependencia de Home Assistant y hassfest rechaza declararla.

### Notas
- Nuevas líneas base: **Ruff 263**, **Mypy 367**, tier de tolerancia cero **0**, **42 tests**. Las cifras anteriores (670/399) se midieron sin conjunto de reglas fijado y contando `examples/`, así que no eran reproducibles.

## `1.1.1` — 2026-11-28

Release: [`v1.1.1`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.1)

Release de coherencia de versión: **sin cambios de código ni de comportamiento** respecto a `1.1.0`. La versión
declarada en `manifest.json` y `CLIENT_VERSION` vuelve a coincidir con el tag y la release publicados, de modo que la
versión que muestran Home Assistant y HACS es la misma que la de la release.

### Corregido
- `manifest.json` y `CLIENT_VERSION` alineados con el tag publicado (`v1.1.1`).
- Las portadas de la wiki muestran la versión actual y la tabla de releases incluye todas las versiones publicadas.

## `1.1.0` — 2026-11-28

Release: [`v1.1.0`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.0)

Release de rendimiento e infraestructura de pruebas: **sin cambios de comportamiento observables** (verificado byte a
byte con el nuevo arnés de tramas doradas, ver [Desarrollo y pruebas](https://github.com/ShaneGooseman/visonic/wiki/Development-and-Testing-ES)).

### Añadido
- **Arnés de regresión de tramas doradas (`tests/test_protocol_golden.py`) y snapshots (`tests/golden/`):** ejecuta el protocolo real sin Home Assistant y bloquea los bytes exactos que se escriben al panel/proxy, la ruta de despacho de los 27 tipos de mensaje con su texto de log, los eventos emitidos y el estado decodificado, en los modos `POWERLINK` y `POWERLINK_BRIDGED`.
- **Micro-banco del camino de recepción (`tests/bench_protocol_rx.py`).**
- **Página de wiki "Desarrollo y pruebas"** con el procedimiento de verificación y la lista de hallazgos pendientes.

### Rendimiento
- Se eliminan las tres funciones anidadas que se creaban por **cada byte** recibido y la tabla de despacho deja de reconstruirse (junto con tres `toString()` del PDU completo) en cada paquete.
- Logging perezoso en el camino de recepción: no se hex-dumpea el PDU ni se reconstruye la lista de respuestas esperadas con el log desactivado; el CRC que solo servía para logs ya no se calcula al fallar un PDU.
- `VisonicClient.strlog` pasa a `deque(maxlen=1000)` en lugar de lista con `pop(0)`.
- Se eliminan imports no usados del arranque en `core/client.py` y `translateLanguage` deja de formatear listas grandes en cada arranque.

Medición de referencia: **×3,35** de rendimiento en recepción con nivel `WARNING` y **×2,36** con `DEBUG`.

### Notas
- Un defecto detectado por el arnés queda documentado (validación del byte de secuencia en los mensajes `A3`/`A6`). El riesgo de `KeyError` en la búsqueda del tipo de zona que se citaba aquí se comprobó posteriormente que no era reproducible y se retira de la lista de problemas conocidos.
- Los cambios de comportamiento (reconexión, `reset_vars`, limpieza de entidades, coalescing de eventos) se aplazan a propósito hasta poder validarlos con un panel físico o con `visonic_proxy` en marcha.

## `1.0.1` — 2026-11-28

Release: [`v1.0.1`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.0.1)

### Añadido
- **Descripciones de ayuda en la interfaz (`data_description`):** textos explicativos bajo cada campo de configuración y opciones en español e inglés (incluyendo el comportamiento del armado instantáneo respecto al retardo de entrada).
- **Pruebas unitarias (`tests/test_options_flow.py`):** validación del flujo de opciones sin `entry.options` previo y cobertura de `data_description`.

### Corregido
- **Edición de opciones en cualquier momento:** `VisonicOptionsFlowHandler.async_step_init` ahora combina `entry.data` y `entry.options` al abrir **Configurar**, evitando el fallo `device_error` cuando aún no existían opciones guardadas y manteniendo separados los parámetros de conexión de **Reconfigurar**.
- **`update_listener`:** acceso seguro a `entry.runtime_data`.

## `1.0.0` — 2026-11-27

Primera release versionada del fork, partiendo de `0.12.6.0` de [davesmeghead/visonic](https://github.com/davesmeghead/visonic). La numeración deja las cuatro partes heredadas del linaje upstream (`0.12.6.0`) y pasa a SemVer de tres partes (`1.0.0`); `PLUGIN_VERSION` sigue reflejando la versión del protocolo del panel, no la de la integración.

Release: [`v1.0.0`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.0.0)

### Añadido
- **Arquitectura por capas:** módulos en `core/` (cliente, transporte, coordinador de eventos, registro y esquema) y `protocol/` (protocolo, enums, EPROM y helpers).
- **Entidades nativas por zona:** `Tamper` y `Batería` como sensores binarios, más `Temperatura` (°C) e `Iluminancia` (lx) en detectores PowerMaster compatibles.
- **Reconfiguración en caliente:** flujo `reconfigure` para cambiar parámetros Ethernet/USB sin borrar la integración, además de autodescubrimiento Zeroconf.
- **Traducciones:** inglés, español, francés, italiano y neerlandés.
- **Home Assistant Marketplace/HACS:** assets de marca (`brand/`) en variantes clara y oscura, categorías y acciones v7.
- **Wiki bilingüe (ES/EN)** en `docs/wiki/`, con el autor original referenciado en todas las páginas.
- **Tests unitarios** (`tests/`) y workflows de CI para HACS, hassfest y pruebas.

### Cambiado
- APIs modernas de Home Assistant: `Entity`/`Device` Registry, `has_entity_name`, ciclo de vida de `ConfigEntry` y tareas gestionadas.
- Reconexión con backoff exponencial y re-vinculación de entidades tras reconectar.
- Eliminada la E/S bloqueante: todo el camino de datos es asíncrono.

### Corregido
- Fallos críticos de arranque y borrado de entidades no disponibles.
- Concurrencia de `asyncio`, callbacks, ciclo de tareas y uso de `SensorEntity`.
- Permisos por entidad renombrada.
- `Send.ALIVE` omitido en modo bridge; validación de longitudes de tramas y EPROM.

### Seguridad
- Se rechaza escribir registros de eventos fuera del directorio de configuración de Home Assistant; los campos sensibles de la EPROM se redactan en atributos y diagnósticos.

### Actualización
Instala `1.0.0` desde HACS como de costumbre. Los nombres de entidad siguen el cambio incompatible de `0.12.6.0` del proyecto original, así que las instalaciones que ya usan este fork conservan sus `entity_id`; el salto de versión no introduce migración de datos.

---

*Integración y documentación originales por [@davesmeghead](https://github.com/davesmeghead/visonic). Mantenidas y actualizadas en este fork por [@ShaneGooseman](https://github.com/ShaneGooseman/visonic).*

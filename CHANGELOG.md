# Changelog

Todos los cambios relevantes de este fork. El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado [SemVer](https://semver.org/lang/es/).

All notable changes to this fork. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and [SemVer](https://semver.org/).

## [1.2.0] - 2026-12-03

### Español

#### Cambiado / Compatibilidad

- **Versión mínima de Home Assistant fijada en `2026.12.0` (`hacs.json`).** A partir de este punto la integración **solo es compatible con Home Assistant `2026.12.0` o superior** (Python 3.14+).
- **`core/client.py`:** Eliminado el import de `UNDEFINED` y `UndefinedType` desde `homeassistant.helpers.entity` (retirado en HA 2026.12.0); `suggested_area` se pasa a `device_registry.async_get_or_create` únicamente cuando tiene valor.
- **`alarm_control_panel.py`:** `self._attr_device_info` pasa a construirse con `DeviceInfo(...)` en lugar de un `dict` plano, alineado con el modelo `dataclass` de `DeviceInfo` en HA 2026.11/2026.12.
- **CI (`.github/workflows/ha-tests.yaml`):** Actualizado el *smoke test* de importación (`import-smoke`) a `2026.12.0`.

### English

#### Changed / Compatibility

- **Minimum Home Assistant version bumped to `2026.12.0` (`hacs.json`).** From this point onward, the integration **only supports Home Assistant `2026.12.0` and newer** (Python 3.14+).
- **`core/client.py`:** Removed the `UNDEFINED` and `UndefinedType` import from `homeassistant.helpers.entity` (removed in HA 2026.12.0); `suggested_area` is now passed to `device_registry.async_get_or_create` only when set.
- **`alarm_control_panel.py`:** `self._attr_device_info` is now constructed with `DeviceInfo(...)` instead of a plain `dict`, matching the `DeviceInfo` dataclass model in HA 2026.11/2026.12.
- **CI (`.github/workflows/ha-tests.yaml`):** Updated the `import-smoke` job to `2026.12.0`.

## [1.1.7] - 2026-11-29

Limpieza de deuda acumulada: código muerto retirado, argumentos mutables eliminados y los prototipos fuera del
directorio de la integración. **No cambia el comportamiento**: los snapshots dorados del protocolo y del secuenciador
son idénticos antes y después.

### Español

#### Corregido

- **Argumentos por defecto mutables, eliminados los cinco que quedaban** (`B006`/`B008`): `sendCommand(partitions)`, `requestPanelCommand(partitions)` en la clase abstracta y en la implementación, `sendPanelUpdate(d)` y el constructor de la clase de trama (`chunky(data)`). En los cinco casos el cuerpo **ya trataba `None`** como "todas las particiones" o "sin datos", así que el cambio no altera el comportamiento: los snapshots dorados del protocolo y del secuenciador siguen idénticos.
- **Una expresión de `sendCommand` que llamaba dos veces a `list(partitions)`** y no era segura frente a `None`; ahora calcula la lista una vez y se comporta igual (mypy: `arg-type` 13 → 12 en `alarm_control_panel.py`).

#### Retirado

- **`cleanup_stale_entities` (código muerto con forma peligrosa).** Se ejecutaba al **principio** de `async_setup_entry` y borraba **toda** entidad cuyo `entity_id` casara con `visonic_[zsx]\d\d`, sin comparar contra las entidades que la integración realmente ofrece. El patrón no casa con ningún `entity_id` que genere el código actual (`visonic_z01_zone`, `visonic_z01_tamper`, `visonic_x01_switch`, …), así que era inerte; pero ampliarlo —el "arreglo obvio"— habría borrado **todas las entidades de zona en cada arranque**, antes de que el panel enviara datos, perdiendo las personalizaciones del registro: `entity_id` renombrados, áreas y estado habilitado/deshabilitado.
  
  La limpieza segura ya existe y no se toca: `core.registry.rationalise_panel_devices`, que el cliente invoca en `STARTUP_SUCCESS` **con las listas vivas** de sensores e interruptores y solo elimina lo que el panel ya no reporta.

#### Cambiado

- **`examples/` sale del directorio de la integración.** Los prototipos de línea de comandos, la plantilla Jinja2 y las plantillas ESPHome se mueven a `examples/` en la raíz del repositorio: así dejan de distribuirse con la integración en HACS (son 1,8 kLOC que nadie necesita en su instalación) y el componente queda solo con lo que Home Assistant carga. Actualizadas las ~24 referencias de la documentación (EN/ES) y las reglas por ruta de `pyproject.toml`.
- **Tres de los cuatro ejemplos estaban rotos desde antes y vuelven a funcionar:** `simple_example.py` y `complete_example.py` heredaban de `AlTransport`, una clase que ya no existe (solo necesitan `write()`/`close()`); `MessageDecoder.py` construía el protocolo fuera de una corrutina y fallaba con `no running event loop`, porque `helper.py:1206` toma el bucle con `get_running_loop()`. Verificado ejecutándolos: el decodificador procesa su trama de ejemplo (exit 0) y los otros dos llegan a su lógica.

#### Añadido

- **`tests/ha/test_no_registry_cleanup.py`** (2 pruebas): registra entidades con los IDs del patrón antiguo y con los actuales, ejecuta el alta y comprueba que **ninguna se elimina**. Impide que vuelva un borrado incondicional por nombre.

#### Notas

- **`serialx` se queda sin fijar, y es deliberado:** Home Assistant instala los requisitos de las integraciones personalizadas aplicando su `package_constraints.txt`, que fija `serialx` por versión (HA 2026.5.1 trae 1.7.1; versiones nuevas traen otras). Un pin exacto fuera de ese rango haría fallar la instalación del requisito. Queda documentado en la wiki.
- La tabla de problemas conocidos baja a **3 entradas**: `reset_vars()` sin `nonlocal`, el sondeo a 10 ms del despatcher y la reconstrucción del estado por evento. Las tres son de temporización o rendimiento.

### English

#### Fixed

- **Mutable default arguments, all five remaining ones removed** (`B006`/`B008`): `sendCommand(partitions)`, `requestPanelCommand(partitions)` in both the abstract class and the implementation, `sendPanelUpdate(d)` and the frame class constructor (`chunky(data)`). In all five the body **already treated `None`** as "all partitions" or "no data", so behaviour is unchanged: the protocol and sequencer golden snapshots are identical.
- **A `sendCommand` expression that called `list(partitions)` twice** and was not `None` safe; it now builds the list once with the same result (mypy: `arg-type` 13 → 12 in `alarm_control_panel.py`).

#### Removed

- **`cleanup_stale_entities` (dead code with a dangerous shape).** It ran at the **start** of `async_setup_entry` and deleted **every** entity whose `entity_id` matched `visonic_[zsx]\d\d`, with no comparison against the entities the integration actually provides. The pattern does not match any `entity_id` the current code generates (`visonic_z01_zone`, `visonic_z01_tamper`, `visonic_x01_switch`, …), so it was inert; but widening it — the obvious "fix" — would have deleted **every zone entity on each start-up**, before the panel sent any data, losing the registry customisations: renamed entity_ids, areas and enabled state.
  
  The safe clean-up already exists and is untouched: `core.registry.rationalise_panel_devices`, called by the client on `STARTUP_SUCCESS` **with the live lists** of sensors and switches, removing only what the panel no longer reports.

#### Changed

- **`examples/` moves out of the integration directory.** The command line prototypes, the Jinja2 template and the ESPHome templates move to `examples/` at the root of the repository: they are no longer shipped with the integration through HACS (1.8 kLOC nobody needs on their system) and the component only contains what Home Assistant loads. The ~24 documentation references (EN/ES) and the `pyproject.toml` per-path rules were updated.
- **Three of the four examples had been broken for a while and work again:** `simple_example.py` and `complete_example.py` inherited from `AlTransport`, a class that no longer exists (they only need `write()`/`close()`); `MessageDecoder.py` built the protocol outside a coroutine and failed with `no running event loop`, because `helper.py:1206` takes the loop from `get_running_loop()`. Verified by running them: the decoder processes its sample frame (exit 0) and the other two reach their own logic.

#### Added

- **`tests/ha/test_no_registry_cleanup.py`** (2 tests): registers entities with both the legacy-pattern ids and the current ones, runs the set-up and asserts **none is removed**. It stops an unconditional name-pattern clean-up from coming back.

#### Notes

- **`serialx` is left unpinned, deliberately:** Home Assistant installs custom integration requirements with its `package_constraints.txt` applied, which pins `serialx` per release (HA 2026.5.1 ships 1.7.1; newer builds ship newer ones). An exact pin outside that range would make the requirement install fail. This is documented in the wiki.
- The known-issues table is down to **3 entries**: `reset_vars()` without `nonlocal`, the 10 ms dispatcher polling and the status dictionary rebuild per event. All three are timing or performance related.

## [1.1.6] - 2026-11-28

Soporte de particiones rehecho sobre la base que funciona (1.1.3) y con la prueba de regresión que faltaba.
**Para un panel sin particiones el comportamiento es idéntico al de 1.1.5 por construcción:** el código nuevo solo se
ejecuta si el panel reporta más de una partición en uso.

### Español

#### Corregido

- **Causa raíz de la rotura de 1.1.4, identificada.** Con el registro de depuración de una instalación real se comprobó que el panel **no reporta particiones** (`Partitions in use None`), así que el código de particiones que se reescribió en 1.1.4 **nunca se ejecutaba** ahí. El único cambio efectivo era dejar de pasar `update_before_add=True`. El log muestra además que la entidad de alarma se crea **~16 s antes de que el panel envíe ningún dato** (conecta a las 21:20:34 y el DOWNLOAD empieza a las 21:20:40), y `VisonicAlarm.async_update()` es quien fija `_attr_device_info` y `_attr_alarm_state`. Sin `update_before_add`, la entidad se añadía **sin dispositivo y sin estado**.

#### Añadido

- **Entidades por partición, rehecho de forma mínima:** se conserva la estructura de 1.1.3 (entidad principal con `partition=None` y `resetPartition(0)` en el despacho posterior) y `update_before_add=True`; lo único nuevo es el registro de las entidades por partición en `runtime_data.partition_entities` y el salto de las ya creadas, para que un despacho repetido no añada duplicados. **Para un panel sin particiones ese código es inalcanzable**: el comportamiento es idéntico a 1.1.3 por construcción.
- **`tests/ha/test_alarm_entity_creation.py`** (5 pruebas), incluida la que habría evitado la regresión: que se pase `update_before_add=True`, y que `async_update()` produzca el `device_info` y el estado. Más: panel sin particiones → una sola entidad; una entidad por partición sin duplicados; y la partición 0 excluida.

### English

#### Fixed

- **Root cause of the 1.1.4 breakage, identified.** The debug log of a real installation showed that the panel **does not report partitions** (`Partitions in use None`), so the partition code rewritten in 1.1.4 **never ran** there. The only effective change was dropping `update_before_add=True`. The log also shows the alarm entity is created **~16 s before the panel sends any data** (connects at 21:20:34, the DOWNLOAD starts at 21:20:40), and `VisonicAlarm.async_update()` is what sets `_attr_device_info` and `_attr_alarm_state`. Without `update_before_add` the entity was added **with no device and no state**.

#### Added

- **Per-partition entities, redone minimally:** the 1.1.3 structure is kept (main entity with `partition=None`, `resetPartition(0)` on the later dispatch) together with `update_before_add=True`; the only new part is tracking the per-partition entities in `runtime_data.partition_entities` and skipping the ones already created, so a repeated dispatch does not add duplicates. **For a panel without partitions that code is unreachable**: the behaviour is identical to 1.1.3 by construction.
- **`tests/ha/test_alarm_entity_creation.py`** (5 tests), including the one that would have prevented the regression: `update_before_add=True` must be passed, and `async_update()` must produce the `device_info` and the state. Plus: a panel without partitions gets one entity; one entity per partition without duplicates; and partition 0 excluded.

## [1.1.5] - 2026-11-28

**Retira el cambio de 1.1.4.** Esa versión rompió la creación de entidades en una instalación real: el estado de la
alarma desapareció y las zonas se mostraron sin su nombre de dispositivo ni su estado. Volver a 1.1.3 lo arreglaba.

El código de la integración queda **idéntico al de 1.1.3** (verificado con `git diff v1.1.3 -- custom_components/`) y se
mantiene únicamente la corrección de la cola de envío, que es independiente y está cubierta por pruebas.

### Español

#### Retirado

- **Entidades de alarma por partición (el cambio de 1.1.4):** se restaura el código de 1.1.3. La reescritura de `async_add_alarm` introducía dos diferencias de comportamiento que no estaban cubiertas por ninguna prueba contra un panel real:
  - llamaba a `resetPartition(0)` **antes** de añadir la entidad principal, en lugar de después (en 1.1.3 la entidad se añade con `partition=None` y el cambio a la partición agregada ocurre en un despacho posterior);
  - dejaba de pasar `update_before_add=True` al dar de alta las entidades, así que `async_update()` ya no se ejecuta antes del primer volcado de estado. `VisonicAlarm.async_update` es quien establece el estado y el `device_info` de la entidad.

  Ninguna de las dos está confirmada como causa raíz; se retiran ambas y se rehará el trabajo con evidencia.

#### Corregido

- **La cola de envío se rellena de forma síncrona** (`_add_message_to_send_queue`). Usaba `loop.call_soon_threadsafe` desde dentro del propio bucle de eventos, así que el mensaje aparecía en la cola en la iteración siguiente. Consecuencias: `_reset_global_variables()` **sustituye el objeto de la cola**, por lo que un mensaje encolado de forma diferida podía aterrizar en una cola ya reemplazada y no llegar nunca al cable (el sondeo `E1 01 00 43` del estado `LookForPowerlinkBridge`, que detecta el puente `visonic_proxy`, no se enviaba); `setPanelBaud` comprobaba la cola justo después de encolar, la veía vacía y devolvía `SUCCESS` sin esperar; y la deduplicación de `find()` no veía los pendientes.
- **Argumento por defecto mutable** en `_add_message_to_send_queue` (`options: list = []` → `None`).

#### Añadido

- **Arnés de tramas doradas para el secuenciador** (`tests/test_sequencer_golden.py`): reloj falso que solo avanza con los `sleep` que pide el código y `asyncio.sleep` sustituido por salto virtual, de modo que una hora virtual cuesta milisegundos. Bloquea la conversación con el panel, los eventos, el problema reportado y el estado final.
- **`tests/test_send_queue.py`** (3 pruebas).

#### Notas

- Ambas baterías se verificaron por sabotaje: reintroduciendo `call_soon_threadsafe` fallan 4 pruebas.
- **Pendiente:** la causa raíz de la rotura de 1.1.4 no está identificada. Para retomar el trabajo de particiones hace falta el registro de arranque de una instalación con varias particiones (las líneas `[VisonicAlarm] Setting ...`, `[async_setup_entry] adding ...` y el conjunto de particiones que reporta el panel), y repetirlo contra un panel real antes de publicar.

### English

**Withdraws the 1.1.4 change.** That version broke entity creation on a real installation: the alarm state disappeared
and the zones were shown without their device name or their state. Going back to 1.1.3 fixed it.

The integration code is **identical to 1.1.3** (verified with `git diff v1.1.3 -- custom_components/`) and only the send
queue fix is kept, which is independent and covered by tests.

#### Reverted

- **Per-partition alarm entities (the 1.1.4 change):** the 1.1.3 code is restored. The `async_add_alarm` rewrite introduced two behaviour differences that no test covered against a real panel:
  - it called `resetPartition(0)` **before** adding the main entity instead of afterwards (in 1.1.3 the entity is added with `partition=None` and the switch to the aggregate partition happens on a later dispatch);
  - it stopped passing `update_before_add=True`, so `async_update()` no longer runs before the first state write. `VisonicAlarm.async_update` is what sets the entity state and its `device_info`.

  Neither is confirmed as the root cause; both are removed and the work will be redone with evidence.

#### Fixed

- **The send queue is filled synchronously** (`_add_message_to_send_queue`). It used `loop.call_soon_threadsafe` from inside the event loop, so the message only reached the queue on the next iteration. Consequences: `_reset_global_variables()` **replaces the queue object**, so a deferred message could land in an already replaced queue and never reach the wire (the `E1 01 00 43` probe of the `LookForPowerlinkBridge` state, which detects the `visonic_proxy` bridge, was never sent); `setPanelBaud` checked the queue right after enqueueing, saw it empty and returned `SUCCESS` without waiting; and the `find()` deduplication could not see pending messages.
- **Mutable default argument** in `_add_message_to_send_queue` (`options: list = []` → `None`).

#### Added

- **Golden-frame harness for the sequencer** (`tests/test_sequencer_golden.py`): a fake clock that only advances with the sleeps the code asks for and `asyncio.sleep` replaced by a virtual jump, so a virtual hour costs milliseconds. It locks the conversation with the panel, the events, the reported problem and the final state.
- **`tests/test_send_queue.py`** (3 tests).

#### Notes

- Both suites were verified by sabotage: restoring `call_soon_threadsafe` makes 4 tests fail.
- **Pending:** the root cause of the 1.1.4 breakage is not identified. Resuming the partition work needs the start-up log of an installation with several partitions (the `[VisonicAlarm] Setting ...` and `[async_setup_entry] adding ...` lines and the partition set the panel reports), and it has to be repeated against a real panel before publishing.

## [1.1.4] - 2026-11-28

Corrección de las entidades de alarma por partición, sin cambios en la temporización de las comunicaciones. Solo
cambia el comportamiento en paneles con varias particiones, donde antes las entidades podían perderse.

### Español

#### Corregido

- **Entidades de alarma por partición:** se registran en `runtime_data.partition_entities` y su creación es idempotente e independiente del orden. Antes, una petición de particiones que llegaba antes de existir la entidad principal era un no-op silencioso (las particiones se perdían) y un segundo disparo habría creado entidades nuevas con el mismo `unique_id`. Ahora las particiones se evalúan cada vez que se crea o actualiza la principal, un disparo repetido reutiliza las entidades registradas y al descargar la integración la traza se limpia. Se deja de pasar `update_before_add` (en desuso) al dar de alta entidades.

#### Añadido

- **`tests/ha/test_partition_entities.py`** (7 pruebas): entidad principal más una por partición, petición de particiones antes de existir la principal, disparos repetidos sin duplicados, partición descubierta más tarde, exclusión de la partición 0, panel sin particiones y limpieza de la traza al descargar. Ejercitan el callback del dispatcher con un `async_add_entities` falso, así que las aserciones son sobre la contabilidad del módulo y no sobre el andamiaje de Home Assistant.

#### Corrección de documentación

- La nota anterior describía este problema como «entidades huérfanas y colisión de `unique_id` al recargar». **No era reproducible**: `async_unload_platforms` elimina las entidades y el registro las reutiliza por `unique_id`. El defecto real era más pequeño y es el que se corrige aquí.

### English

#### Fixed

- **Per-partition alarm entities:** they are tracked in `runtime_data.partition_entities` and their creation is idempotent and order independent. Previously a partition request that arrived before the main entity existed was a silent no-op (the partitions were lost) and a second dispatch would have created new entities with the same `unique_id`. Partitions are now evaluated whenever the main entity is created or updated, a repeated dispatch reuses the tracked entities, and unloading the integration clears the tracking. `update_before_add` (deprecated) is no longer passed when adding entities.

#### Added

- **`tests/ha/test_partition_entities.py`** (7 tests): main entity plus one per partition, partition request before the main entity exists, repeated dispatches without duplicates, a partition discovered later, partition 0 excluded, a panel without partitions and the tracking being cleared on unload. They drive the dispatcher callback with a fake `async_add_entities`, so the assertions are about this module's bookkeeping rather than Home Assistant's platform machinery.

#### Documentation correction

- The earlier note described this as "orphan entities and a `unique_id` collision on reload". It was **not reproducible**: `async_unload_platforms` removes the entities and the registry reuses them by `unique_id`. The real defect was smaller and is the one fixed here.

## [1.1.3] - 2026-11-28

Corrección de defectos de funcionalidad **sin tocar la temporización** de las comunicaciones con el panel o el proxy,
más la primera capa de pruebas de Home Assistant y las comprobaciones continuas que la acompañan. El comportamiento
observable cambia solo donde antes había un fallo (servicio de zonas, ciclo de vida de la entrada, entidad de imagen).

### Español

#### Corregido

- **Servicio `alarm_panel_zoneinfo` y eventos de comando:** los `entity_id` se construían concatenando datos del panel (`binary_sensor.visonic_z01`), que no es el identificador que genera Home Assistant (`binary_sensor.visonic_z01_zone`), así que todas las entradas publicadas apuntaban a entidades inexistentes. Ahora se resuelven desde las entidades que el cliente ya tiene registradas, con el `entity_registry` como respaldo, lo que además respeta los renombrados del usuario. Si una entidad todavía no existe, se omite la entrada en lugar de publicar un identificador falso.
- **`async_setup_entry`:** deja de devolver `False`, que dejaba la entrada en `SETUP_ERROR` sin reintento ni mensaje. La falta de número de panel o un número duplicado lanzan `ConfigEntryError` (problema permanente, requiere acción del usuario) y un panel inalcanzable lanza `ConfigEntryNotReady`, de modo que Home Assistant reintenta el alta con retroceso exponencial. La opción `retry_connection_count` sigue gobernando solo las reconexiones internas de la integración.
- **Guardas del decodificador:** `_handle_msgtypeA3` y `_handle_msgtypeA6` rechazan los paquetes con byte de secuencia 0 o truncados, en lugar de calcular un desplazamiento negativo y lanzar `IndexError` dentro del handler (la excepción se silenciaba en `data_received` y el paquete se perdía sin más rastro).
- **Entidad de imagen:** expone `available`, de modo que pasa a no disponible cuando se pierde el panel; el estado se inicializa en el constructor, donde antes solo lo hacían `mark_disconnected` y `rebind_device`.
- **`aioesphomeapi` se importa de forma defensiva** en `core/transport.py`: se usa solo para el proxy serie ESPHome y su importación obligatoria hacía que la integración no cargara sin él. Además, su versión actual exige una `cryptography` más nueva que la que fija Home Assistant, así que declararlo como requisito obligatorio puede entrar en conflicto con el entorno de HA. Ahora, si no está, la integración carga igual y la ruta serie ESPHome registra el error en vez de tirar el arranque.

#### Añadido

- **Capa de pruebas de Home Assistant** (`tests/ha/`, pytest + `pytest-homeassistant-custom-component`): flujo de configuración (formulario inicial, paso Ethernet con la sonda de conexión simulada, adaptador inalcanzable y panel duplicado) y ciclo de vida de la entrada (número de panel ausente o duplicado → `ConfigEntryError`, y la regla de coincidencia de `findClient`). Se ejecuta en un workflow propio contra `homeassistant==2026.5.1`, la versión objetivo.
- **`tests/test_entity_id_lookup.py`** (7 pruebas): fija la resolución de `entity_id` por dominio y sufijo de `unique_id`, incluido el caso de una entidad renombrada por el usuario y el de una entidad todavía no añadida.
- **`tests/test_decoder_guards.py`** (6 pruebas): los fotogramas mal formados se ignoran y los válidos siguen procesándose. Ambas baterías se comprobaron por sabotaje (quitando la corrección, el test falla).

#### Documentación

- Se retira de la documentación la afirmación de que `pmZoneTypeKey[...]` podía lanzar `KeyError`: es una tupla de 17 elementos y el índice se enmascara con `& 0x0F`, así que no puede fallar. La versión "corregida" con `.get()` habría lanzado `AttributeError`, y la detectó el arnés de tramas doradas antes de llegar a ningún sitio.

### English

#### Fixed

- **`alarm_panel_zoneinfo` service and command events:** entity IDs were built from panel data (`binary_sensor.visonic_z01`), which is not the identifier Home Assistant generates (`binary_sensor.visonic_z01_zone`), so every published entry pointed at an entity that does not exist. They are now resolved from the entities the client already tracks, with the entity registry as a fallback, which also respects user renames. When an entity does not exist yet the entry is omitted instead of publishing a fake identifier.
- **`async_setup_entry`:** it no longer returns `False`, which left the entry in `SETUP_ERROR` with no retry and no message. A missing panel number or a duplicate one raise `ConfigEntryError` (permanent, needs user action) and an unreachable panel raises `ConfigEntryNotReady`, so Home Assistant retries the setup with exponential backoff. `retry_connection_count` still governs only the integration's internal reconnections.
- **Decoder guards:** `_handle_msgtypeA3` and `_handle_msgtypeA6` reject packets with a zero sequence byte or a truncated payload instead of computing a negative offset and raising `IndexError` inside the handler (the exception was swallowed in `data_received` and the packet was lost without a trace).
- **Image entity:** it now exposes `available`, so it becomes unavailable when the panel goes away; the state is initialised in the constructor, where only `mark_disconnected` and `rebind_device` used to set it.
- **`aioesphomeapi` is imported defensively** in `core/transport.py`: it is only needed for the ESPHome serial proxy, and importing it unconditionally meant the integration could not load without it. Its current release also requires a newer `cryptography` than Home Assistant pins, so making it a hard requirement can conflict with the HA environment. When it is missing the integration still loads and the ESPHome serial path reports the problem instead of taking start-up down.

#### Added

- **Home Assistant test layer** (`tests/ha/`, pytest + `pytest-homeassistant-custom-component`): config flow (first form, ethernet step with the connection probe stubbed, unreachable adapter and duplicate panel) and config entry lifecycle (missing or duplicate panel number -> `ConfigEntryError`, plus the `findClient` matching rule). It runs in its own workflow against `homeassistant==2026.5.1`, the version the integration targets.
- **`tests/test_entity_id_lookup.py`** (7 tests): pins the entity ID resolution by domain and `unique_id` suffix, including a user-renamed entity and an entity that has not been added yet.
- **`tests/test_decoder_guards.py`** (6 tests): malformed frames are ignored and valid ones are still processed. Both suites were verified by sabotage (removing the fix makes the test fail).

#### Documentation

- The claim that `pmZoneTypeKey[...]` could raise `KeyError` has been removed: it is a 17-element tuple and the index is masked with `& 0x0F`, so it cannot fail. The "fixed" version using `.get()` would have raised `AttributeError`, and the golden-frame harness caught it before it went anywhere.

## [1.1.2] - 2026-11-28

Infraestructura de calidad. **Sin cambios de código de ejecución**: la integración se comporta igual que en `1.1.1`.

### Español

#### Añadido

- **`pyproject.toml`** con los conjuntos de reglas de Ruff (`E9`, `F`, `B`, `I`) y la configuración de Mypy fijados, de modo que los resultados son reproducibles y no dependen de la versión de la herramienta ni de la configuración local. `examples/` queda excluido del análisis.
- **Verja de calidad con trinquete** (`scripts/quality_gate.py` y `scripts/quality_baseline.json`): registra cuántos hallazgos produce cada regla en cada fichero y falla si un fichero gana hallazgos, si aparece un fichero nuevo con hallazgos o si una regla que estaba limpia empieza a saltar. Las mejoras se reportan y se pueden consolidar con `--update`.
- **Tier de tolerancia cero** dentro de la verja (`E9`, `F63`, `F7`, `F82`, `F821`): errores de sintaxis y nombres indefinidos deben ser **cero**; hoy lo son.
- **Workflow `Quality gates`** (`.github/workflows/quality.yaml`): ejecuta la guarda de dependencias y la verja en cada push y pull request, con Ruff y Mypy fijados a las versiones de la línea base.
- **Guarda de dependencias en ambas direcciones** (`tests/test_manifest_dependencies.py`): exige que todo import de módulo e incondicional esté en la biblioteca estándar, lo aporte Home Assistant o figure en `requirements` del manifiesto; y comprueba además que el manifiesto **no** declare módulos que Home Assistant ya aporta, que es lo que hassfest rechaza.

#### Corregido

- **Dependencia no declarada:** `aioesphomeapi` se importa al cargar la integración pero no figuraba en `manifest.json`; en una instalación limpia en la que no estuviera ya presente, la integración no podía importarse. Ahora está declarado y se deja **sin fijar a propósito**: no hay una versión verificada para HA 2026.5.1 y fijar una equivocada podría degradar una dependencia compartida con la integración ESPHome. `requests` también se importa, pero es una dependencia del propio Home Assistant y hassfest prohíbe declararla, así que la guarda la trata como provista por HA.

#### Notas

- Las cifras documentadas cambian de **670 → 263** (Ruff) y **399 → 367** (Mypy) porque antes se medían con el conjunto de reglas por defecto de la versión de Ruff instalada y sin excluir `examples/`. Las nuevas cifras corresponden al conjunto fijado en `pyproject.toml` y son reproducibles.
- La deuda restante no se ha tocado: la verja impide que aumente, no exige limpiarla de golpe.

### English

#### Added

- **`pyproject.toml`** with the Ruff rule set (`E9`, `F`, `B`, `I`) and the Mypy configuration pinned, so results are reproducible instead of depending on the tool version and the local setup. `examples/` is excluded from the analysis.
- **Ratchet quality gate** (`scripts/quality_gate.py` and `scripts/quality_baseline.json`): it records how many findings each rule produces in each file and fails when a file gains findings, when a new file starts reporting, or when a rule that was clean starts firing. Improvements are reported and can be locked in with `--update`.
- **Zero-tolerance tier** inside the gate (`E9`, `F63`, `F7`, `F82`, `F821`): syntax errors and undefined names must be **zero**; they currently are.
- **`Quality gates` workflow** (`.github/workflows/quality.yaml`): runs the dependency guard and the gate on every push and pull request, with Ruff and Mypy pinned to the baseline versions.
- **Dependency guard, both directions** (`tests/test_manifest_dependencies.py`): requires every module-level, unconditional import to be in the standard library, provided by Home Assistant, or listed in the manifest `requirements`; and it also checks that the manifest does **not** declare modules Home Assistant provides, which is what hassfest rejects.

#### Fixed

- **Undeclared dependency:** `aioesphomeapi` was imported at integration load time but missing from `manifest.json`; on a clean installation where it was not already present, the integration could not be imported. It is declared now and deliberately left **unpinned**: there is no verified version for HA 2026.5.1 and pinning a wrong one could downgrade a dependency shared with the ESPHome integration. `requests` is imported as well, but it is a dependency of Home Assistant itself and hassfest forbids declaring it, so the guard treats it as provided by HA.

#### Notes

- The documented numbers move from **670 → 263** (Ruff) and **399 → 367** (Mypy) because they used to be measured with the default rule set of the installed Ruff version and without excluding `examples/`. The new numbers correspond to the rule set pinned in `pyproject.toml` and are reproducible.
- The remaining debt is untouched: the gate stops it from growing, it does not require cleaning it up in one go.

## [1.1.1] - 2026-11-28

Release de coherencia: la versión declarada vuelve a coincidir con el tag y la release publicados. **Sin cambios de
código ni de comportamiento** respecto a `1.1.0`.

### Español

#### Corregido

- `manifest.json` y `CLIENT_VERSION` coinciden de nuevo con el tag publicado (`v1.1.1`), de modo que la versión que muestran Home Assistant y HACS es la misma que la de la release.
- Las portadas de la wiki (`Home.md`, `Home-ES.md`) anuncian la versión actual y la tabla de releases incluye todas las versiones publicadas.

### English

#### Fixed

- `manifest.json` and `CLIENT_VERSION` match the published tag (`v1.1.1`) again, so the version shown by Home Assistant and HACS is the same as the release version.
- The wiki home pages (`Home.md`, `Home-ES.md`) show the current version and the release table lists every published version.

## [1.1.0] - 2026-11-28

Release centrada en **rendimiento del camino de recepción** y en la **red de seguridad de pruebas**, sin cambios de
comportamiento observables. Se sube a `1.1.0` (minor) porque añade el arnés de regresión y su documentación; el
comportamiento frente al panel y frente a `visonic_proxy` es equivalente al de `1.0.1`.

### Español

#### Añadido

- **Arnés de regresión de tramas doradas** (`tests/test_protocol_golden.py`): ejecuta el `VisonicProtocol` real (la capa `protocol/` no importa `homeassistant`) y bloquea contra un snapshot versionado: los **bytes exactos** que el despatcher escribiría al panel o al proxy, la **ruta de despacho de los 27 tipos de mensaje** con su texto de log literal, los **eventos** emitidos al cliente y el **estado decodificado** (modo, particiones, sensores). Cubre los modos `POWERLINK` y `POWERLINK_BRIDGED`.
- **Snapshots dorados** en `tests/golden/` con regeneración deliberada mediante `UPDATE_GOLDEN=1`.
- **Micro-banco** (`tests/bench_protocol_rx.py`) para comparar el rendimiento del camino de recepción entre dos árboles de código.
- **Página de wiki "Desarrollo y pruebas"** (EN/ES) con el procedimiento de verificación, las líneas base de calidad y la relación de hallazgos pendientes.

#### Rendimiento

- Se eliminan las tres funciones anidadas que se creaban por **cada byte** recibido en `_handle_received_byte` (`processCRCFailure`, `processReceivedMessage`, `sendAck`); pasan a ser los métodos `_process_crc_failure`, `_process_received_message` y `_send_ack`.
- La tabla de despacho de `_handle_msgtype` deja de reconstruirse en cada paquete (creaba un `namedtuple` nuevo y formateaba tres `toString()` del PDU completo aunque no se fueran a usar): pasa a la constante de módulo `pmDecodeMessage`, y el mensaje de log se formatea solo si se va a emitir.
- **Logging perezoso en el camino caliente:** ya no se hex-dumpea el PDU ni se reconstruye la lista de respuestas esperadas en cada mensaje `A0/A3/A5/A6/A7/AB/AC/AD` cuando el nivel de log está desactivado, y el CRC que solo servía para construir mensajes de log no se calcula al fallar un PDU.
- `VisonicClient.strlog` pasa a `collections.deque(maxlen=1000)`: descartar la entrada más antigua deja de costar O(n) por línea (`list.pop(0)` movía hasta 1000 punteros).
- Se eliminan imports no usados del arranque de la integración en `core/client.py` (`jinja2`, `aioesphomeapi`, `serialx`, `socket`, `threading`, `functools.partial`).
- `translateLanguage` deja de formatear listas de 90 y 250 elementos en cada arranque y en cada `EVENT_CORE_CONFIG_UPDATE`.

Medición de referencia (flujo de 1.404 B con tráfico representativo, 300 iteraciones, mismo equipo):
**51 → 171 flujos/s con nivel `WARNING` (×3,35)** y **39 → 92 flujos/s con `DEBUG` (×2,36)**.

#### Notas

- **Sin cambios de comportamiento observables:** los cuatro snapshots (bytes hacia el proxy, despacho, eventos y estado decodificado) son idénticos antes y después del refactor.
- Se **documenta sin corregir** un defecto detectado por el arnés: `_handle_msgtypeA3` y `_handle_msgtypeA6` no validan el byte de secuencia (`data[1] == 0` produce `IndexError`). **Corrección posterior:** esta entrada citaba también un `KeyError` en `pmZoneTypeKey[...]`; se comprobó que no es reproducible, porque `pmZoneTypeKey` es una tupla de 17 elementos y el valor se enmascara con `& 0x0F`.
- Cambios de comportamiento **aplazados a propósito** (reconexión y `setPanelBaud`, `reset_vars`, limpieza de entidades, coalescing de eventos) por requerir validación con panel físico o con el proxy en marcha.

### English

#### Added

- **Golden-frame regression harness** (`tests/test_protocol_golden.py`): drives the real `VisonicProtocol` (the `protocol/` layer does not import `homeassistant`) and locks against a versioned snapshot: the **exact bytes** the dispatcher would write to the panel or the proxy, the **dispatch route of all 27 message types** with their literal log text, the **events** raised to the client and the **decoded state** (mode, partitions, sensors). Covers both `POWERLINK` and `POWERLINK_BRIDGED`.
- **Golden snapshots** under `tests/golden/`, refreshed deliberately with `UPDATE_GOLDEN=1`.
- **Micro-benchmark** (`tests/bench_protocol_rx.py`) to compare receive-path throughput between two code trees.
- **"Development and testing" wiki page** (EN/ES) with the verification procedure, the quality baselines and the list of pending findings.

#### Performance

- The three nested functions created for **every received byte** in `_handle_received_byte` (`processCRCFailure`, `processReceivedMessage`, `sendAck`) are gone; they are now the `_process_crc_failure`, `_process_received_message` and `_send_ack` methods.
- The `_handle_msgtype` dispatch table is no longer rebuilt on every packet (it created a fresh `namedtuple` and eagerly formatted three `toString()` of the whole PDU even when unused): it is now the module-level `pmDecodeMessage` constant, and the log message is formatted only when it is going to be emitted.
- **Lazy logging in the hot path:** the PDU is no longer hex-dumped nor the expected-response list rebuilt on every `A0/A3/A5/A6/A7/AB/AC/AD` message when debug logging is off, and the checksum that only fed log messages is no longer calculated on a failed PDU.
- `VisonicClient.strlog` now uses `collections.deque(maxlen=1000)`: dropping the oldest entry is no longer O(n) per line (`list.pop(0)` shifted up to 1000 pointers).
- Unused imports removed from the integration start-up path in `core/client.py` (`jinja2`, `aioesphomeapi`, `serialx`, `socket`, `threading`, `functools.partial`).
- `translateLanguage` no longer formats 90- and 250-element lists on every start-up and on every `EVENT_CORE_CONFIG_UPDATE`.

Reference measurement (a 1,404 B stream of representative traffic, 300 iterations, same machine):
**51 → 171 streams/s at `WARNING` level (×3.35)** and **39 → 92 streams/s at `DEBUG` (×2.36)**.

#### Notes

- **No observable behaviour change:** all four snapshots (bytes towards the proxy, dispatch, events and decoded state) are identical before and after the refactor.
- One defect found by the harness is **documented but not fixed**: `_handle_msgtypeA3` and `_handle_msgtypeA6` do not validate the sequence byte (`data[1] == 0` raises `IndexError`). **Later correction:** this entry also mentioned a `KeyError` from `pmZoneTypeKey[...]`; it was verified not to be reproducible, because `pmZoneTypeKey` is a 17-element tuple and the value is masked with `& 0x0F`.
- Behaviour-changing work is **deliberately deferred** (reconnection and `setPanelBaud`, `reset_vars`, entity clean-up, event coalescing) because it needs validation against a physical panel or a running proxy.

## [1.0.1] - 2026-11-28

### Español

#### Añadido

- Descripciones explicativas (`data_description` y `description`) en todos los pasos de configuración y opciones de la interfaz en español (`es.json`) e inglés (`en.json`).
- Pruebas unitarias en `tests/test_options_flow.py` para verificar el flujo de opciones con `entry.options` vacío y la cobertura de `data_description`.
- Documentación actualizada en `docs/wiki/Home-ES.md`, `docs/wiki/Home.md`, `docs/wiki/Version-History-ES.md` y `docs/wiki/Version-History.md`.

#### Corregido

- `VisonicOptionsFlowHandler.async_step_init` ahora combina `entry.data` y `entry.options` al validar el tipo de dispositivo y modo de emulación, permitiendo editar la configuración desde **Configurar** en cualquier momento (antes abortaba con `device_error` si `entry.options` estaba vacío), sin arrastrar parámetros de conexión a `entry.options` para no interferir con **Reconfigurar**.
- `update_listener` comprueba de forma segura `entry.runtime_data` mediante `getattr`.

### English

#### Added

- Explanatory field descriptions (`data_description` and `description`) across all UI config and options steps in English (`en.json`) and Spanish (`es.json`).
- Unit tests in `tests/test_options_flow.py` covering `OptionsFlow` with empty `entry.options` and `data_description` key coverage.
- Updated documentation in `docs/wiki/Home.md`, `docs/wiki/Home-ES.md`, `docs/wiki/Version-History.md`, and `docs/wiki/Version-History-ES.md`.

#### Fixed

- `VisonicOptionsFlowHandler.async_step_init` now merges `entry.data` and `entry.options` when checking device type and emulation mode, allowing users to edit options via **Configure** at any time (previously aborted with `device_error` when `entry.options` was empty), without copying connection fields into `entry.options` so **Reconfigure** continues to work cleanly.
- `update_listener` safely guards `entry.runtime_data` lookup with `getattr`.

## [1.0.0] - 2026-11-27

Primera release versionada del fork, partiendo de `0.12.6.0` de
[davesmeghead/visonic](https://github.com/davesmeghead/visonic). La numeración deja las cuatro partes heredadas del
linaje upstream (`0.12.6.0`) y pasa a SemVer de tres partes (`1.0.0`); `PLUGIN_VERSION` sigue reflejando la versión del
protocolo del panel, no la de la integración.

First versioned release of the fork, starting from `0.12.6.0` by
[davesmeghead/visonic](https://github.com/davesmeghead/visonic). The version leaves the four-part upstream lineage
(`0.12.6.0`) and moves to three-part SemVer (`1.0.0`); `PLUGIN_VERSION` keeps tracking the panel protocol version, not
the integration version.

### Español

#### Añadido

- Arquitectura por capas: módulos reorganizados en `core/` (cliente, transporte, coordinador de eventos, registro y
  esquema) y `protocol/` (protocolo, enums, EPROM y helpers).
- Entidades nativas de diagnóstico y medición por zona: `Tamper` y `Batería` como sensores binarios, y `Temperatura`
  (°C) e `Iluminancia` (lx) en detectores PowerMaster compatibles.
- Flujo de reconfiguración (`reconfigure`) para cambiar los parámetros de conexión Ethernet/USB sin borrar la
  integración.
- Traducciones de la interfaz al inglés, español, francés, italiano y neerlandés.
- Assets de marca (`brand/`) con icono y logo en variantes clara y oscura, categorías y acciones v7 para Home Assistant
  Marketplace/HACS.
- Wiki bilingüe (ES/EN) en `docs/wiki/`, con referencia explícita al autor original en todas las páginas.
- Tests unitarios (`tests/`, `unittest`) y workflows de CI para HACS, hassfest y pruebas.

#### Cambiado

- APIs modernas de Home Assistant: `Entity`/`Device` Registry, `has_entity_name`, ciclo de vida de `ConfigEntry` y
  tareas gestionadas.
- Reconexión con backoff exponencial y re-vinculación de entidades tras reconectar.
- Eliminada la E/S bloqueante: todo el camino de datos es asíncrono.

#### Corregido

- Fallos críticos de arranque y borrado de entidades no disponibles.
- Concurrencia de `asyncio`, callbacks, ciclo de tareas y uso de `SensorEntity`.
- Permisos por entidad renombrada (extracción de `registry_helper`).
- Se omite `Send.ALIVE` en modo bridge.
- Validación de longitudes de tramas y de EPROM.

#### Seguridad

- Endurecimiento del manejo de rutas del registro de eventos: se rechaza escribir fuera del directorio de
  configuración de Home Assistant.

### English

#### Added

- Layered architecture: modules split into `core/` (client, transport, event coordinator, registry and schema) and
  `protocol/` (protocol, enums, EPROM and helpers).
- Native per-zone diagnostic and measurement entities: `Tamper` and `Battery` binary sensors, plus `Temperature` (°C)
  and `Illuminance` (lx) on supported PowerMaster detectors.
- `reconfigure` flow to change Ethernet/USB connection parameters without removing the integration.
- UI translations for English, Spanish, French, Italian and Dutch.
- Brand assets (`brand/`) with light and dark icon/logo variants, categories and v7 actions for Home Assistant
  Marketplace/HACS.
- Bilingual wiki (EN/ES) under `docs/wiki/`, crediting the original author on every page.
- Unit tests (`tests/`, `unittest`) and CI workflows for HACS, hassfest and tests.

#### Changed

- Modern Home Assistant APIs: `Entity`/`Device` Registry, `has_entity_name`, `ConfigEntry` lifecycle and managed tasks.
- Reconnection with exponential backoff and entity re-linking after reconnect.
- Blocking I/O removed: the whole data path is asynchronous.

#### Fixed

- Critical startup failures and deletion of unavailable entities.
- `asyncio` concurrency, callbacks, task lifecycle and `SensorEntity` usage.
- Permissions for renamed entities (`registry_helper` extraction).
- `Send.ALIVE` is skipped in bridge mode.
- Frame and EPROM length validation.

#### Security

- Hardened event log path handling: writes outside the Home Assistant configuration directory are refused.

[1.0.0]: https://github.com/ShaneGooseman/visonic/releases/tag/v1.0.0

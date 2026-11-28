# Changelog

Todos los cambios relevantes de este fork. El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado [SemVer](https://semver.org/lang/es/).

All notable changes to this fork. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and [SemVer](https://semver.org/).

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
- Se **documentan sin corregir** dos defectos detectados por el arnés: `_handle_msgtypeA3` y `_handle_msgtypeA6` no validan el byte de secuencia (`data[1] == 0` produce `IndexError`) y `pmZoneTypeKey[...]` con índice directo puede lanzar `KeyError`.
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
- Two defects found by the harness are **documented but not fixed**: `_handle_msgtypeA3` and `_handle_msgtypeA6` do not validate the sequence byte (`data[1] == 0` raises `IndexError`) and `pmZoneTypeKey[...]` with a direct index can raise `KeyError`.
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

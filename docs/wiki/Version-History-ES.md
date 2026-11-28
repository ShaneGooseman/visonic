> **Idioma / Language:** [Read in English](https://github.com/ShaneGooseman/visonic/wiki/Version-History) | **Español**

# Versiones e historial

Este fork se versiona de forma independiente del proyecto original. La versión que muestran Home Assistant y HACS es la declarada en [`manifest.json`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/manifest.json) (`"version"`), y cada release se publica como tag de Git más una [release de GitHub](https://github.com/ShaneGooseman/visonic/releases).

- Historial canónico de cambios: [`CHANGELOG.md`](https://github.com/ShaneGooseman/visonic/blob/master/CHANGELOG.md)
- Todas las releases: [Releases](https://github.com/ShaneGooseman/visonic/releases)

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

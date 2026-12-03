> **Language / Idioma:** **English** | [Leer en Español](https://github.com/ShaneGooseman/visonic/wiki/Version-History-ES)

# Version History & Releases

This fork is versioned independently from the upstream project. The version that Home Assistant and HACS display is the one declared in [`manifest.json`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/manifest.json) (`"version"`), and every release is published as a Git tag plus a [GitHub release](https://github.com/ShaneGooseman/visonic/releases).

- Canonical change history: [`CHANGELOG.md`](https://github.com/ShaneGooseman/visonic/blob/master/CHANGELOG.md)
- All releases: [Releases](https://github.com/ShaneGooseman/visonic/releases)

## `1.2.0` — 2026-12-03

Release: [`v1.2.0`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.2.0)

**Minimum Home Assistant version bumped to `2026.12.0`.** From this release onward, the integration only supports Home Assistant `2026.12.0` and newer (Python 3.14+).

### Changed / Compatibility
- **`core/client.py`:** Removed the `UNDEFINED` and `UndefinedType` import from `homeassistant.helpers.entity` (removed in HA 2026.12.0); `suggested_area` is now passed to `device_registry.async_get_or_create` only when set.
- **`alarm_control_panel.py`:** `self._attr_device_info` now uses `DeviceInfo(...)` instead of a plain `dict`, matching the `DeviceInfo` dataclass model in HA 2026.11/2026.12.
- **`hacs.json` & CI:** Minimum HA version set to `2026.12.0` and `.github/workflows/ha-tests.yaml` (`import-smoke`) updated to `2026.12.0`.

## `1.1.7` — 2026-11-29

Release: [`v1.1.7`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.7)

Debt clean-up: dead code removed, mutable defaults eliminated and the prototypes moved out of the integration
directory. **Behaviour is unchanged**: the protocol and sequencer golden snapshots are identical before and after.

### Removed
- **`cleanup_stale_entities`**: it deleted every entity whose `entity_id` matched `visonic_[zsx]\d\d`, with no comparison against what the integration provides, and at the start of the set-up. The pattern matches nothing the current code generates, so it was inert, but widening it would have wiped every zone entity on each start-up. The safe clean-up (`core.registry.rationalise_panel_devices`, on `STARTUP_SUCCESS` with the live lists) is untouched.

### Changed
- **`examples/` moved to the root of the repository**, so the command line prototypes, the Jinja2 template and the ESPHome templates are no longer shipped through HACS. The component now only contains what Home Assistant loads. ~24 documentation references and the `pyproject.toml` per-path rules updated.
- **Three of the four examples had been broken and work again**: `simple_example.py` and `complete_example.py` inherited from `AlTransport`, which no longer exists, and `MessageDecoder.py` built the protocol outside a coroutine.

### Fixed
- **All five remaining mutable default arguments** (`B006`/`B008`): `sendCommand(partitions)`, `requestPanelCommand(partitions)` (abstract and implementation), `sendPanelUpdate(d)` and `chunky(data)`. In every case the body already treated `None` as "all partitions" or "no data".
- **A `sendCommand` expression that called `list(partitions)` twice** and was not `None` safe.

### Notes
- **`serialx` stays unpinned on purpose:** Home Assistant installs custom integration requirements with its `package_constraints.txt` applied, which pins `serialx` per release, so an exact pin outside that range would make the requirement install fail.
- Quality floors improved: Ruff 263 → 257, mypy 367 → 366. Known issues: 6 → 3, all timing or performance related.
- New test: `tests/ha/test_no_registry_cleanup.py` (2 tests) keeps an unconditional registry clean-up from coming back.

## `1.1.6` — 2026-11-28

Release: [`v1.1.6`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.6)

Partition support redone on top of the code that works (`1.1.3`), with the regression test that was missing. **For a
panel without partitions the behaviour is identical to `1.1.5` by construction:** the new code only runs when the panel
reports more than one partition in use.

### Fixed
- **Root cause of the `1.1.4` breakage, identified:** the debug log of a real installation showed `Partitions in use None`, so the partition code rewritten in `1.1.4` never ran there. The only effective change was dropping `update_before_add=True`, and the log also shows the alarm entity is created **~16 s before the panel sends any data**; `VisonicAlarm.async_update()` is what sets its `device_info` and its state, so without the flag the entity was added with no device and no state.

### Added
- **Per-partition entities, redone minimally:** the `1.1.3` structure is kept (main entity with `partition=None`, `resetPartition(0)` on the later dispatch) together with `update_before_add=True`. The only new part is tracking the per-partition entities in `runtime_data.partition_entities` and skipping the ones already created, so a repeated dispatch does not add duplicates.
- **`tests/ha/test_alarm_entity_creation.py`** (5 tests), including the one that would have prevented the regression: `update_before_add=True` must be passed and `async_update()` must produce the `device_info` and the state.
- **Home Assistant layer: 12 tests** on `2026.5.1` and `2026.10.4`, plus the import smoke test on `2026.11.3`.

## `1.1.5` — 2026-11-28

Release: [`v1.1.5`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.5)

**Withdraws `1.1.4`.** That version broke entity creation on a real installation: the alarm state disappeared and the
zones were shown without their device name or their state. Rolling back to `1.1.3` fixed it.

The integration code is **identical to `1.1.3`** - verified with `git diff v1.1.3 -- custom_components/`, which only
shows the version strings and the send queue fix below.

### Reverted
- **Per-partition alarm entities (the `1.1.4` change):** the `1.1.3` code is restored. The rewrite introduced two behaviour differences that no test covered against a real panel: `resetPartition(0)` was called before adding the main entity instead of afterwards, and `update_before_add=True` was dropped so `async_update()` - which sets the entity state and its `device_info` - no longer ran before the first state write. Neither is confirmed as the root cause; both are removed and the work will be redone with evidence from a start-up log.

### Fixed
- **The send queue is filled synchronously** (`_add_message_to_send_queue`). `loop.call_soon_threadsafe` deferred the item to the next loop iteration while `_reset_global_variables()` replaces the queue object, so a message could land in an already replaced queue and never reach the wire. The `E1 01 00 43` bridge probe of the `LookForPowerlinkBridge` state was lost this way. It also made `setPanelBaud` report success before sending and hid pending messages from the `find()` deduplication.

### Added
- **Sequencer golden-frame harness** (`tests/test_sequencer_golden.py`) with a fake clock and virtual sleeps, and **`tests/test_send_queue.py`** (3 tests).

## `1.1.4` — 2026-11-28

> **⚠️ Withdrawn:** this release broke entity creation on a real installation (alarm state gone, zones without their
> device name or state). Use `1.1.3` or `1.1.5` instead. The release notes are kept for the record.

Release: [`v1.1.4`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.4)

Fix for the per-partition alarm entities, with no change to the communication timing. It only affects panels with
several partitions, where the entities could previously be lost.

### Fixed
- **Per-partition alarm entities:** they are tracked in `runtime_data.partition_entities` and their creation is idempotent and order independent. Previously a partition request that arrived before the main entity existed was a silent no-op, so the partitions were never added, and a second dispatch would have created new entities with the same `unique_id`. Partitions are now evaluated whenever the main entity is created, a repeated dispatch reuses the tracked entities, and unloading the integration clears the tracking. `update_before_add` (deprecated) is no longer passed.

### Added
- **`tests/ha/test_partition_entities.py`** (7 tests): main entity plus one per partition, a partition request before the main entity exists, repeated dispatches without duplicates, a partition discovered later, partition 0 excluded, a panel without partitions, and the tracking released on unload.

### Notes
- The earlier description of this issue ("orphan entities and a `unique_id` collision on reload") was **not reproducible**: `async_unload_platforms` removes the entities and the registry reuses them by `unique_id`. The real defect was smaller and is the one fixed here.
- Home Assistant layer: **14 tests** on `2026.5.1` and `2026.10.4`.

## `1.1.3` — 2026-11-28

Release: [`v1.1.3`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.3)

Functional fixes with **no change to the timing** of the panel or proxy communication, plus the first Home Assistant
test layer. The only observable behaviour changes are where something was broken before.

### Fixed
- **`alarm_panel_zoneinfo` service and command events:** entity IDs were built from panel data (`binary_sensor.visonic_z01`) instead of the identifier Home Assistant generates (`binary_sensor.visonic_z01_zone`), so every published entry pointed at an entity that does not exist. They are resolved from the tracked entities (registry as fallback) and respect user renames; an entry is omitted when the entity does not exist yet.
- **`async_setup_entry`:** no longer returns `False`, which left the entry in `SETUP_ERROR` with no retry and no message. A missing or duplicate panel number ends in `SETUP_ERROR` with an explicit reason; an unreachable panel raises `ConfigEntryNotReady` so Home Assistant retries the setup with a backoff.
- **Decoder guards:** `A3`/`A6` packets with a zero sequence byte or a truncated payload are rejected instead of raising `IndexError` inside the handler (the exception was swallowed and the packet silently lost).
- **Image entity:** exposes `available`, so it becomes unavailable when the panel connection is down.
- **`aioesphomeapi`:** imported defensively. It is only needed for ESPHome serial proxies, and its unconditional import meant the integration could not load without it; its current release also requires a newer `cryptography` than Home Assistant pins.

### Added
- **Home Assistant test layer (`tests/ha/`):** config flow and config entry lifecycle, run against `2026.5.1` (declared minimum) and `2026.10.4` (newest available harness), plus an import smoke test on `2026.11.3`.
- **Unit tests:** entity ID resolution (7) and decoder guards (6), both verified by sabotage.
- **CI:** `Home Assistant tests` workflow.

### Notes
- **55** tests run without Home Assistant (`unittest`) and **7** more run inside it (`pytest`), 62 in total.
- A previously documented `KeyError` risk in `pmZoneTypeKey` was **not reproducible** and has been removed from the known-issues list: it is a 17-element tuple and the index is masked with `& 0x0F`.

## `1.1.2` — 2026-11-28

Release: [`v1.1.2`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.2)

Quality-infrastructure release: **no behaviour change** with respect to `1.1.1`. It records the technical debt that
already existed so that it can only go down, and fixes one dependency that could stop the integration from loading on
a clean installation. See [Development and testing](https://github.com/ShaneGooseman/visonic/wiki/Development-and-Testing)
for how to run the gates.

### Added
- **`pyproject.toml`** with the Ruff rule set (`E9`, `F`, `B`, `I`) and the Mypy configuration pinned, so the numbers are reproducible instead of depending on the installed tool version.
- **Ratchet quality gate** (`scripts/quality_gate.py` + `scripts/quality_baseline.json`): fails when a file gains findings, when a new file starts reporting, or when a rule code that was clean starts firing. Improvements are reported and locked in with `--update`.
- **`Quality gates` CI workflow** on every push and pull request, with pinned tool versions.
- **Manifest dependency guard** (`tests/test_manifest_dependencies.py`), checked in both directions: every import-time third-party module must be declared, and modules provided by Home Assistant must not be.

### Fixed
- **`aioesphomeapi` declared in `manifest.json`:** it was imported at integration load time without being a requirement, which breaks the import on a clean installation where the ESPHome integration is not installed. Left unpinned on purpose; `requests` stays undeclared because it is a Home Assistant dependency and hassfest rejects declaring it.

### Notes
- New baselines: **Ruff 263**, **Mypy 367**, zero-tolerance tier **0**, **42 tests**. The previously documented 670/399 were measured with no rule set pinned and counting `examples/`, so they were not reproducible.

## `1.1.1` — 2026-11-28

Release: [`v1.1.1`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.1)

Version-alignment release: **no code or behaviour change** with respect to `1.1.0`. The version declared in
`manifest.json` and `CLIENT_VERSION` matches the published tag and release again, so the version shown by Home
Assistant and HACS is the same as the release version.

### Fixed
- `manifest.json` and `CLIENT_VERSION` aligned with the published tag (`v1.1.1`).
- Wiki home pages show the current version and the release table lists every published version.

## `1.1.0` — 2026-11-28

Release: [`v1.1.0`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.1.0)

Performance and test-infrastructure release: **no observable behaviour change** (verified byte-by-byte with the new
golden-frame harness, see [Development and testing](https://github.com/ShaneGooseman/visonic/wiki/Development-and-Testing)).

### Added
- **Golden-frame regression harness (`tests/test_protocol_golden.py`) + snapshots (`tests/golden/`):** runs the real protocol layer without Home Assistant and locks the exact bytes written to the panel/proxy, the dispatch route of all 27 message types with their log text, the emitted events and the decoded state, in both `POWERLINK` and `POWERLINK_BRIDGED` modes.
- **Receive-path micro-benchmark (`tests/bench_protocol_rx.py`).**
- **"Development and testing" wiki page** with the verification procedure and the pending findings list.

### Performance
- Removed the three closures created for **every received byte** and stopped rebuilding the dispatch table (plus three eager `toString()` of the whole PDU) on every packet.
- Lazy logging in the receive path: no hex-dump of the PDU nor expected-response rebuild when debug logging is off; the log-only checksum is no longer computed on a failed PDU.
- `VisonicClient.strlog` is now a `deque(maxlen=1000)` instead of a list with `pop(0)`.
- Unused start-up imports removed from `core/client.py`; `translateLanguage` no longer formats large lists on every start-up.

Reference measurement: **×3.35** receive throughput at `WARNING` level and **×2.36** at `DEBUG`.

### Notes
- One defect found by the harness is documented (message `A3`/`A6` sequence-byte validation). The `KeyError` risk in the zone-type lookup mentioned here was later verified not to be reproducible and is removed from the known-issues list.
- Behaviour-changing work (reconnection, `reset_vars`, entity clean-up, event coalescing) is deliberately deferred until it can be validated against a physical panel or a running `visonic_proxy`.

## `1.0.1` — 2026-11-28

Release: [`v1.0.1`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.0.1)

### Added
- **UI field descriptions (`data_description`):** explanatory helper text beneath every config and options field in English and Spanish (including how instant arming affects the entry delay countdown).
- **Unit tests (`tests/test_options_flow.py`):** verifies `OptionsFlow` when `entry.options` is empty and checks `data_description` coverage.

### Fixed
- **Edit options at any time:** `VisonicOptionsFlowHandler.async_step_init` now merges `entry.data` and `entry.options` when opening **Configure**, preventing the `device_error` abort when no options were saved yet while keeping connection fields isolated for **Reconfigure**.
- **`update_listener`:** safely guards `entry.runtime_data` access.

## `1.0.0` — 2026-11-27

First versioned release of the fork, based on `0.12.6.0` by [davesmeghead/visonic](https://github.com/davesmeghead/visonic). The version leaves the four-part numbering inherited from upstream (`0.12.6.0`) and moves to three-part SemVer (`1.0.0`); `PLUGIN_VERSION` keeps tracking the panel protocol version, not the integration version.

Release: [`v1.0.0`](https://github.com/ShaneGooseman/visonic/releases/tag/v1.0.0)

### Added
- **Layered architecture:** modules split into `core/` (client, transport, event coordinator, registry and schema) and `protocol/` (protocol, enums, EPROM and helpers).
- **Native per-zone entities:** `Tamper` and `Battery` binary sensors, plus `Temperature` (°C) and `Illuminance` (lx) on supported PowerMaster detectors.
- **In-place reconfiguration:** `reconfigure` flow to change Ethernet/USB parameters without removing the integration, plus Zeroconf auto-discovery.
- **Translations:** English, Spanish, French, Italian and Dutch.
- **Home Assistant Marketplace/HACS:** brand assets (`brand/`) with light and dark variants, categories and v7 actions.
- **Bilingual wiki (EN/ES)** under `docs/wiki/`, crediting the original author on every page.
- **Unit tests** (`tests/`) and CI workflows for HACS, hassfest and tests.

### Changed
- Modern Home Assistant APIs: `Entity`/`Device` Registry, `has_entity_name`, `ConfigEntry` lifecycle and managed tasks.
- Reconnection with exponential backoff and entity re-linking after reconnect.
- Blocking I/O removed: the whole data path is asynchronous.

### Fixed
- Critical startup failures and deletion of unavailable entities.
- `asyncio` concurrency, callbacks, task lifecycle and `SensorEntity` usage.
- Permissions for renamed entities.
- `Send.ALIVE` skipped in bridge mode; frame and EPROM length validation.

### Security
- Event log writes outside the Home Assistant configuration directory are refused; sensitive EPROM fields are redacted from attributes and diagnostics.

### Upgrading
Install `1.0.0` from HACS as usual. Entity names follow the `0.12.6.0` upstream breaking change, so installations already running this fork keep their entity IDs; the version bump itself introduces no data migration.

---

*Original integration and documentation by [@davesmeghead](https://github.com/davesmeghead/visonic). Maintained and updated in this fork by [@ShaneGooseman](https://github.com/ShaneGooseman/visonic).*

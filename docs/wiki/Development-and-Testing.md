> **Language / Idioma:** **English** | [Leer en Español](https://github.com/ShaneGooseman/visonic/wiki/Development-and-Testing-ES)

# Development and testing

This page describes how the integration is verified, what the current quality baselines are, and which known
issues are still open. It is aimed at anyone changing the code, not at end users.

- Canonical change history: [`CHANGELOG.md`](https://github.com/ShaneGooseman/visonic/blob/master/CHANGELOG.md)
- Local mirror of the wiki: [`docs/wiki/`](https://github.com/ShaneGooseman/visonic/tree/master/docs/wiki)

## Layering: what can be tested without Home Assistant

```
custom_components/visonic/
  __init__.py      set-up / unload, services, migrations      -> needs Home Assistant
  config_flow.py   config, options, zeroconf, reconfigure      -> needs Home Assistant
  core/            client, transport, coordinators, registry   -> needs Home Assistant
  protocol/        framing, CRC, dispatcher, sequencer, decode -> pure Python
```

`protocol/` imports only the standard library and its sibling modules, so it can be driven directly from the test
suite. That is what makes the golden-frame harness below possible: **the protocol can be exercised without a panel,
without Home Assistant and without network access.**

## Quality gates

Run these from the repository root before opening a change:

```bash
python -m unittest discover -s tests -v     # unit + regression tests
python -m ruff check custom_components/visonic
python -m mypy custom_components/visonic --ignore-missing-imports
```

Current baselines (release `1.1.1`):

| Gate | Baseline | Notes |
| --- | --- | --- |
| `unittest` | **38 tests, all passing** | 32 functional + 6 golden-frame |
| `ruff` | 670 findings | Mostly style; the repository has no `ruff.toml` yet, so the rule set depends on the local configuration |
| `mypy` | 399 errors in 17 files | `protocol/visonic.py` (249) and `core/client.py` (83) dominate |
| CI | `.github/workflows/tests.yaml` runs `unittest` only | `hassfest` and HACS validation also run on every push |

The Ruff and Mypy counts are **not** a target to reach in one go; they are recorded so that future changes do not
make the numbers worse.

## The golden-frame harness

`tests/test_protocol_golden.py` drives the real `VisonicProtocol` object and compares everything it can observe
against versioned snapshots in `tests/golden/`:

| Snapshot | What it locks |
| --- | --- |
| `protocol_rx_powerlink.json` | Bytes stream in → emitted events, queued replies (priority, command, options, expected responses), decoded state and **every log line**, in `POWERLINK` mode |
| `protocol_rx_bridged.json` | Same stream in `POWERLINK_BRIDGED` mode, i.e. the mode used together with `visonic_proxy` |
| `protocol_dispatch.json` | For all 27 receive types: which handler runs, the `condition`/`pushchange` outcome and the literal log text of the dispatch layer |
| `protocol_tx_queue.json` | The exact messages and priorities queued for a fixed command set (including the `E1 …` bridge commands) |

Two additional tests cover the wire format end to end: a raw PDU must be written verbatim, and a command entry must
get header, checksum and footer added by the dispatcher.

Run them with:

```bash
python -m unittest tests.test_protocol_golden -v
```

If a snapshot differs, the test writes `<name>.json.actual` next to the stored file and fails, so the difference can
be reviewed line by line.

### When to refresh the snapshots

Only when the change is **intended** to alter behaviour, and reviewing the diff first:

```bash
UPDATE_GOLDEN=1 python -m unittest tests.test_protocol_golden -v   # bash
$env:UPDATE_GOLDEN="1"; python -m unittest tests.test_protocol_golden   # PowerShell
```

For purely internal work (refactors, logging, performance) the snapshots must stay untouched: that is the proof that
the change is behaviour preserving.

### What the harness does not cover

- `_handle_msgtypeA7` is not executed because it does `from .. import …`, which only resolves when the module is
  imported as `custom_components.visonic.protocol.visonic` (inside Home Assistant). Its routing is covered by the
  dispatch snapshot.
- `B0` and `F4` payloads are only exercised with synthetic content; deep EPROM and image decoding is not covered.
- The Home Assistant layer (`core/`, entities, config flow) is not covered at all: there are no integration tests
  with `pytest-homeassistant-custom-component` yet.

## Receive-path benchmark

`tests/bench_protocol_rx.py` measures how many times a representative 1,404 B burst can be decoded per second. Point
it at two different trees to compare them:

```bash
python tests/bench_protocol_rx.py ../visonic_baseline/custom_components/visonic 300
python tests/bench_protocol_rx.py custom_components/visonic 300
```

Reference result of the `1.1.0` work (same machine, 300 iterations):

| Log level | Before | After | Gain |
| --- | --- | --- | --- |
| `WARNING` (production) | 51 streams/s | **171 streams/s** | **×3.35** |
| `DEBUG` | 39 streams/s | **92 streams/s** | **×2.36** |

The gain comes from removing the three closures that were created for **every received byte**, from no longer
rebuilding the dispatch table (and eagerly formatting three `toString()` of the whole PDU) on every packet, and from
skipping the log-only checksum calculation on a failed PDU.

## Rule for safe changes

1. Run the tests and the benchmark **before** touching anything and keep the numbers.
2. Make the change.
3. Re-run the tests. If a golden snapshot differs and the change was not meant to alter behaviour, **revert**.
4. Re-run the benchmark and record the delta in the pull request.

## Known issues (not fixed as of `1.1.1`)

These were found while auditing the receive path and are documented here so they are not lost. Severities reflect
impact on stability or functionality.

| Severity | Issue | Location |
| --- | --- | --- |
| Critical | Partition alarm entities are created but not tracked in `runtime_data`, so a reload leaves orphan entities and can collide on `unique_id` | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_add_alarm` |
| High | `_add_message_to_send_queue` enqueues with `loop.call_soon_threadsafe` from the event loop itself, so the message is not in the queue when the caller checks it; `setPanelBaud` therefore reports success before the command was sent | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_add_message_to_send_queue`, `setPanelBaud` |
| High | `reset_vars()` assigns to sequencer variables without `nonlocal`, so the sequencer state is not actually reset | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `reset_vars` |
| High | Entity IDs for the zone-info service response and command events are built by hand (`binary_sensor.visonic_z01`) and do not match the real entity IDs (`binary_sensor.visonic_z01_zone`) | [`core/client.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/core/client.py) `_populateSensorDictionary`, `async_service_panel_zoneinfo` |
| High | `cleanup_stale_entities` matches a pattern that real entity IDs never satisfy, so it never removes anything | [`__init__.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/__init__.py) |
| High | `async_setup_entry` returns `False` instead of raising `ConfigEntryError`/`ConfigEntryNotReady`, so failures do not retry and carry no message | [`__init__.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/__init__.py) |
| Medium | `A3`/`A6` handlers do not validate the sequence byte; `data[1] == 0` produces `IndexError` inside the handler | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_handle_msgtypeA3`, `_handle_msgtypeA6` |
| Medium | Direct index into `pmZoneTypeKey` can raise `KeyError` before the mode check | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_handle_msgtypeA6` |
| Medium | The dispatcher polls every 10 ms while waiting for a response (up to 10 s per exchange) | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_despatcher` |
| Medium | The alarm panel rebuilds its whole status dictionary (`merge` + `deepcopy`) on every event, with forced state refresh | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_update` |
| Medium | `aioesphomeapi` and `requests` are imported but not declared in `manifest.json`, and `serialx` is unpinned | [`manifest.json`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/manifest.json) |
| Medium | `VisonicSchema.getConfig()` returns `str()` of the voluptuous markers, so zeroconf-created entries carry junk keys | [`core/schema.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/core/schema.py) |
| Medium | The image entity never becomes unavailable when the panel goes away | [`image.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/image.py) |
| Low | `examples/` (1.8 kLOC) ships inside the integration directory | [`examples/`](https://github.com/ShaneGooseman/visonic/tree/master/custom_components/visonic/examples) |
| Low | Mutable default arguments (`partitions={1,2,3}`, `options=[]`, `d={}`) | several modules |
| Low | No `pyproject.toml`/`ruff.toml`/`mypy.ini`, so static-analysis results are not reproducible | repository root |

Anything that changes **when** or **what** is sent to the panel must be validated against a physical panel or a
running [`visonic_proxy`](https://github.com/ShaneGooseman/visonic_proxy) before release. The golden snapshots prove
the protocol does the same thing for the same input; they cannot prove that a new timing is safe for real hardware.

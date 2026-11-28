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

Static analysis is configured in [`pyproject.toml`](https://github.com/ShaneGooseman/visonic/blob/master/pyproject.toml).
Every change must pass:

```bash
python -m unittest discover -s tests -v      # unit, regression and guard tests
python scripts/quality_gate.py               # Ruff + Mypy against the recorded baseline
```

| Gate | Baseline | Notes |
| --- | --- | --- |
| `unittest` | **55 tests, all passing** | 32 functional + 6 golden-frame + 4 manifest dependency + 7 entity resolution + 6 decoder guards |
| `Home Assistant tests` | **7 tests on two versions** | matrix `2026.5.1` / `2026.10.4`, plus an import smoke test on `2026.11.3` |
| `ruff` (`E9`, `F`, `B`, `I`) | 263 findings | Whole repository; rule set pinned in `pyproject.toml`, `examples/` excluded |
| `mypy` | 367 errors in 13 files | `protocol/visonic.py` and `core/client.py` dominate |
| Zero-tolerance tier | **0 findings** | `E9`, `F63`, `F7`, `F82`, `F821`: syntax errors and undefined names |
| CI | `Quality gates` and `Run Tests` workflows | `hassfest` and HACS validation also run on every push |

Ruff and Mypy are **not** expected to be clean. The gate is a ratchet:
[`scripts/quality_baseline.json`](https://github.com/ShaneGooseman/visonic/blob/master/scripts/quality_baseline.json)
records how many findings each rule produces in each file, and
`python scripts/quality_gate.py` fails when a file gains findings, when a new file starts reporting, or when a rule
code that was clean starts firing. Improvements are reported but never fail, and they can be locked in with
`--update`.

Both tools are pinned (`ruff 0.17.6`, `mypy 2.4.1`) and the gate refuses to run with a different version, so the
numbers stay comparable between machines and CI runs.

### Dependency guard

`tests/test_manifest_dependencies.py` parses every **module-level, unconditional** import and checks the rule in both
directions:

* a third-party module that is imported must be listed in `manifest.json` `requirements`;
* a module that Home Assistant itself provides (`homeassistant`, `voluptuous`, `requests`) must **not** be listed.

That is the only set of imports that can break `async_setup_entry` before it runs, and both mistakes are easy to make.
The integration used to import `aioesphomeapi` without declaring it, which fails on a clean installation with a
traceback the user cannot act on; and declaring `requests` (an HA dependency) makes `hassfest` reject the build with
`[REQUIREMENTS] Requirement requests is a dependency of Home Assistant itself and must not be listed in the manifest
of a custom integration`, which is exactly what happened while adding this guard. Imports inside functions (lazy),
inside `if` (the MicroPython branches) and inside `try` (the standalone fallbacks) are deliberately ignored.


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

## Home Assistant level tests

`tests/ha/` runs the integration inside a real (test) Home Assistant instance. That is the layer the dependency-free
`unittest` suite cannot reach, and the one that made it possible to change the config entry lifecycle safely:

| File | What it covers |
| --- | --- |
| `tests/ha/test_config_flow.py` | first form, ethernet step with the connection probe stubbed (success and refusal) and a duplicate panel number aborting with `already_configured` |
| `tests/ha/test_setup_entry.py` | config entry lifecycle: a missing or duplicate panel number ends in `SETUP_ERROR` with the message in `entry.reason`, plus the `findClient` matching rule |

To run them (Linux/macOS):

```bash
python -m pip install pytest-homeassistant-custom-component==0.13.330
python -m pip install \
  -c "$(python -c 'import pathlib, homeassistant; print(pathlib.Path(homeassistant.__file__).parent / "package_constraints.txt")')" \
  serialx
python -m pytest tests/ha -q
```

`aioesphomeapi` is not installed there on purpose: the transport imports it defensively because it is only needed for
ESPHome serial proxies, and its current release requires a newer `cryptography` than Home Assistant pins.

Two environment notes worth knowing before trying to run this locally:

* **Windows is not supported.** `homeassistant.runner` imports `fcntl` and `resource`, and the harness blocks the
  sockets the event loop needs.
* **Python 3.14 is required.** On Python 3.13 the newest available harness build pins Home Assistant 2026.2.3, which
  predates the `SerialPortSelector` that `config_flow` imports, so the integration cannot even be imported.

### Which Home Assistant versions are covered

`homeassistant` in `hacs.json` is the *minimum* (`2026.5.1`), inherited from the fork. It was never verified until this
test layer existed; now each end of the range is exercised on every push:

| Job | Home Assistant | What it proves |
| --- | --- | --- |
| `HA 2026.5.1` | declared minimum | the full test layer passes on the oldest supported version |
| `HA 2026.10.4` | newest harness available | the full test layer passes on a current release |
| `Import on HA 2026.11.3` | newest Home Assistant | the integration and **every platform module** import cleanly |

The last one exists because `pytest-homeassistant-custom-component` is published shortly *after* each Home Assistant
release: at the time of writing the newest harness pins `2026.10.4`, while the version this integration is actually
run against is `2026.11.3`. A missing or renamed Home Assistant API is the most likely breakage and it shows up at
import time, so importing the integration and all of its platforms against that exact version already catches it
(that is how the missing `SerialPortSelector` was found). When the harness catches up, the matrix entry can simply be
bumped.

The `unittest` suite stays free of third-party dependencies, so it keeps running on every Python 3.13 setup.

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

The golden harness covers the protocol layer, and `tests/ha` covers the Home Assistant plumbing with mocks. **Neither can prove that an entity is created correctly against a real panel.** A change in that area (`async_add_alarm`, the entity naming, `update_before_add`) needs a start-up log from the affected installation before and after, not only a green test run: the 1.1.4 regression passed every test and still broke a working installation.

## Known issues (not fixed as of `1.1.5`)

These were found while auditing the receive path and are documented here so they are not lost. Severities reflect
impact on stability or functionality.

| Severity | Issue | Location |
| --- | --- | --- |
| High | `_add_message_to_send_queue` enqueues with `loop.call_soon_threadsafe` from the event loop itself, so the message is not in the queue when the caller checks it; `setPanelBaud` therefore reports success before the command was sent | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_add_message_to_send_queue`, `setPanelBaud` |
| High | Per-partition alarm entities: the 1.1.4 attempt to make their creation idempotent broke entity creation on a real installation (alarm state gone, zones without device name or state) and was reverted in 1.1.5. The root cause is **not identified**, so it needs a start-up log from a multi-partition panel before it is touched again | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_add_alarm` |
| High | `reset_vars()` assigns to sequencer variables without `nonlocal`, so the sequencer state is not actually reset | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `reset_vars` |
| High | `cleanup_stale_entities` matches a pattern that real entity IDs never satisfy, so it never removes anything | [`__init__.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/__init__.py) |
| Medium | The dispatcher polls every 10 ms while waiting for a response (up to 10 s per exchange) | [`protocol/visonic.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/protocol/visonic.py) `_despatcher` |
| Medium | The alarm panel rebuilds its whole status dictionary (`merge` + `deepcopy`) on every event, with forced state refresh | [`alarm_control_panel.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/alarm_control_panel.py) `async_update` |
| Low | `serialx` is not pinned in `manifest.json`; the version shipped with HA 2026.5.1 has not been verified for pinning yet | [`manifest.json`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/manifest.json) |
| Medium | `VisonicSchema.getConfig()` returns `str()` of the voluptuous markers, so zeroconf-created entries carry junk keys | [`core/schema.py`](https://github.com/ShaneGooseman/visonic/blob/master/custom_components/visonic/core/schema.py) |
| Low | `examples/` (1.8 kLOC) ships inside the integration directory | [`examples/`](https://github.com/ShaneGooseman/visonic/tree/master/custom_components/visonic/examples) |
| Low | Mutable default arguments (`partitions={1,2,3}`, `options=[]`, `d={}`) | several modules |

Anything that changes **when** or **what** is sent to the panel must be validated against a physical panel or a
running [`visonic_proxy`](https://github.com/ShaneGooseman/visonic_proxy) before release. The golden snapshots prove
the protocol does the same thing for the same input; they cannot prove that a new timing is safe for real hardware.

"""Regression tests for the per-partition alarm entities.

A panel with several partitions gets one aggregate alarm entity plus one entity per
partition. That path had three problems:

* the partition entities were not tracked anywhere, so nothing could reuse or
  release them;
* a request for the partitions that arrived before the main entity existed was a
  silent no-op and the partitions were never added;
* repeated dispatcher calls would have created a second entity with the same
  ``unique_id``.

These tests drive the dispatcher callback directly with a fake ``async_add_entities``
so the assertions are about this module's bookkeeping, not about Home Assistant's
platform machinery. They need ``homeassistant`` installed; see ``tests/ha/conftest.py``.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.components.alarm_control_panel import DOMAIN as ALARM_PANEL_DOMAIN
from homeassistant.helpers.dispatcher import async_dispatcher_send
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.visonic import alarm_control_panel as alarm_module
from custom_components.visonic.const import DOMAIN, VisonicConfigData


def _fake_client(partitions):
    """Client stub: only what VisonicAlarm touches during construction."""
    client = MagicMock()
    client.getPanelID.return_value = 0
    client.getAlarmPanelUniqueIdent.return_value = "Visonic Alarm"
    client.onChange.return_value = lambda: None
    client.getPartitionsInUse.return_value = partitions

    def _set_partitions(value):
        client.getPartitionsInUse.return_value = value

    client.set_partitions = _set_partitions
    return client


def _entry() -> MockConfigEntry:
    return MockConfigEntry(domain=DOMAIN, version=5, data={}, options={})


def _signal(entry: MockConfigEntry) -> str:
    return f"{DOMAIN}_{entry.entry_id}_add_{ALARM_PANEL_DOMAIN}"


class _Recorder:
    """Stand-in for ``async_add_entities``."""

    def __init__(self) -> None:
        self.batches: list[list[object]] = []

    @property
    def added(self) -> list[object]:
        return [entity for batch in self.batches for entity in batch]

    def __call__(self, entities, *args, **kwargs) -> None:
        self.batches.append(list(entities))


async def _setup_platform(hass, entry, client) -> _Recorder:
    """Register the dispatcher exactly as the platform does, with a fake adder."""
    entry.add_to_hass(hass)
    entry.runtime_data = VisonicConfigData(client=client)
    recorder = _Recorder()
    await alarm_module.async_setup_entry(hass, entry, recorder)
    return recorder


async def test_main_entity_and_one_per_partition(hass):
    """Two partitions mean three entities, each with its own unique id."""
    client = _fake_client({1, 2})
    entry = _entry()
    recorder = await _setup_platform(hass, entry, client)

    async_dispatcher_send(hass, _signal(entry), True)
    await hass.async_block_till_done()

    assert len(recorder.added) == 3
    assert sorted(entry.runtime_data.partition_entities) == [1, 2]
    unique_ids = [entity.unique_id for entity in recorder.added]
    assert len(set(unique_ids)) == 3, "the partition entities must not share a unique id"


async def test_partition_request_before_the_main_entity_is_not_lost(hass):
    """The dispatcher may fire for the partitions before the main entity exists."""
    client = _fake_client({1, 2})
    entry = _entry()
    recorder = await _setup_platform(hass, entry, client)

    async_dispatcher_send(hass, _signal(entry), False)
    await hass.async_block_till_done()
    assert recorder.added == []
    assert entry.runtime_data.alarm_entity is None

    # The main entity request must create it *and* the partitions.
    async_dispatcher_send(hass, _signal(entry), True)
    await hass.async_block_till_done()

    assert len(recorder.added) == 3
    assert sorted(entry.runtime_data.partition_entities) == [1, 2]


async def test_repeated_dispatch_does_not_duplicate_entities(hass):
    """A second dispatch must reuse the tracked entities."""
    client = _fake_client({1, 2})
    entry = _entry()
    recorder = await _setup_platform(hass, entry, client)

    async_dispatcher_send(hass, _signal(entry), True)
    async_dispatcher_send(hass, _signal(entry), False)
    async_dispatcher_send(hass, _signal(entry), True)
    await hass.async_block_till_done()

    assert len(recorder.added) == 3
    assert sorted(entry.runtime_data.partition_entities) == [1, 2]
    unique_ids = [entity.unique_id for entity in recorder.added]
    assert len(set(unique_ids)) == len(unique_ids)


async def test_partitions_discovered_later_are_created(hass):
    """Partitions are read on every dispatch, so a late one is still honoured.

    With a single partition the panel needs no per-partition entity. When a second
    one is reported later, both get their own entity: the first one did not have one
    yet.
    """
    client = _fake_client({1})
    entry = _entry()
    recorder = await _setup_platform(hass, entry, client)

    async_dispatcher_send(hass, _signal(entry), True)
    await hass.async_block_till_done()
    # A single partition does not need extra entities.
    assert len(recorder.added) == 1
    assert entry.runtime_data.partition_entities == {}

    client.set_partitions({1, 2})
    async_dispatcher_send(hass, _signal(entry), False)
    await hass.async_block_till_done()

    assert len(recorder.added) == 3  # main + partition 1 + partition 2
    assert sorted(entry.runtime_data.partition_entities) == [1, 2]

    # And a further dispatch adds nothing.
    async_dispatcher_send(hass, _signal(entry), False)
    await hass.async_block_till_done()
    assert len(recorder.added) == 3


async def test_partition_zero_is_never_used_for_an_entity(hass):
    """Partition 0 is the aggregate view, not a real partition."""
    client = _fake_client({0, 1, 2})
    entry = _entry()
    recorder = await _setup_platform(hass, entry, client)

    async_dispatcher_send(hass, _signal(entry), True)
    await hass.async_block_till_done()

    assert sorted(entry.runtime_data.partition_entities) == [1, 2]
    assert len(recorder.added) == 3


async def test_no_partition_entities_when_partitions_are_not_in_use(hass):
    """A panel without partitions keeps the single main entity."""
    client = _fake_client(None)
    entry = _entry()
    recorder = await _setup_platform(hass, entry, client)

    async_dispatcher_send(hass, _signal(entry), True)
    await hass.async_block_till_done()

    assert len(recorder.added) == 1
    assert entry.runtime_data.partition_entities == {}


async def test_kill_dispatchers_releases_the_partition_tracking(hass):
    """Unloading must forget the tracked entities, not keep stale references."""
    from custom_components.visonic.core.client import VisonicClient

    client = _fake_client({1, 2})
    entry = _entry()
    await _setup_platform(hass, entry, client)
    async_dispatcher_send(hass, _signal(entry), True)
    await hass.async_block_till_done()
    assert entry.runtime_data.partition_entities

    # ``killMyDispatchers`` only touches bookkeeping, so a bare object is enough.
    VisonicClient.killMyDispatchers(MagicMock(), entry)

    assert entry.runtime_data.partition_entities == {}
    assert entry.runtime_data.alarm_entity is None


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))

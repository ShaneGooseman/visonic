"""Home Assistant level tests for the config entry lifecycle.

These cover the error paths added when the integration stopped returning ``False``
from ``async_setup_entry``: a configuration problem is permanent and must raise
``ConfigEntryError`` (no retry, the user has to act), while an unreachable panel
raises ``ConfigEntryNotReady`` so Home Assistant retries with a backoff.

They need ``homeassistant`` installed; see ``tests/ha/conftest.py``.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ConfigEntryError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.visonic.const import (
    CONF_DEVICE_TYPE,
    CONF_PANEL_NUMBER,
    DEVICE_TYPE_ETHERNET,
    DOMAIN,
    VisonicConfigData,
)


def _entry(**data) -> MockConfigEntry:
    """Build a config entry with the version the config flow writes today."""
    return MockConfigEntry(
        domain=DOMAIN,
        version=5,
        data=data,
        options={},
        entry_id=f"entry_{abs(hash(tuple(sorted(data.items())))):x}",
    )


@pytest.fixture(autouse=True)
def _no_translation_lookup(monkeypatch):
    """``translateLanguage`` asks Home Assistant for 160+ translated states.

    It is not what these tests are about, and the translation cache is not
    populated in a unit test, so it is replaced by a no-op.
    """
    monkeypatch.setattr("custom_components.visonic.translateLanguage", lambda _hass: None)


async def test_missing_panel_number_raises_config_entry_error(hass):
    """A configuration without a panel number can never work: no retry."""
    entry = _entry(**{CONF_DEVICE_TYPE: DEVICE_TYPE_ETHERNET})
    entry.add_to_hass(hass)

    with pytest.raises(ConfigEntryError):
        await hass.config_entries.async_setup(entry.entry_id)

    assert entry.state is ConfigEntryState.SETUP_ERROR


async def test_duplicate_panel_number_raises_config_entry_error(hass):
    """Two entries with the same panel number would fight over the same zones."""
    first = _entry(**{CONF_PANEL_NUMBER: 1, CONF_DEVICE_TYPE: DEVICE_TYPE_ETHERNET})
    first.add_to_hass(hass)
    # ``findClient`` walks the loaded entries and asks the client for its panel id;
    # a mock is enough, it must not be set up (that would need a real panel).
    first.runtime_data = VisonicConfigData(
        client=MagicMock(getPanelID=MagicMock(return_value=1))
    )

    second = _entry(**{CONF_PANEL_NUMBER: 1, CONF_DEVICE_TYPE: DEVICE_TYPE_ETHERNET})
    second.add_to_hass(hass)

    with pytest.raises(ConfigEntryError) as error:
        await hass.config_entries.async_setup(second.entry_id)

    assert "already used" in str(error.value)
    assert second.state is ConfigEntryState.SETUP_ERROR


async def test_find_client_only_matches_the_same_panel_number(hass):
    """The duplicate guard is driven by ``findClient``; pin its matching rule."""
    from custom_components.visonic import findClient

    first = _entry(**{CONF_PANEL_NUMBER: 1, CONF_DEVICE_TYPE: DEVICE_TYPE_ETHERNET})
    first.add_to_hass(hass)
    first.runtime_data = VisonicConfigData(
        client=MagicMock(getPanelID=MagicMock(return_value=1))
    )

    assert findClient(hass, 1) is first.runtime_data.client
    assert findClient(hass, 2) is None

"""pytest configuration for the Home Assistant integration tests.

Everything here needs the ``homeassistant`` package, so these tests live apart from
the ``unittest`` suite under ``tests/`` (which runs with the standard library only)
and are executed by pytest from ``tests/ha``:

    python -m pytest tests/ha -q

``tests/ha`` deliberately has no ``__init__.py`` so that
``python -m unittest discover -s tests`` does not try to collect these modules.

Environment notes
-----------------
* Home Assistant and ``pytest-homeassistant-custom-component`` do not run on
  Windows: ``homeassistant.runner`` imports ``fcntl`` and ``resource`` (POSIX only)
  and the harness blocks the sockets the event loop needs. These tests are meant to
  run on Linux; the ``Home Assistant tests`` CI workflow does it against
  ``homeassistant==2026.5.1``, the version this integration targets.
* That harness build requires Python 3.14. On Python 3.13 the newest available
  build pins Home Assistant 2026.2.3, which predates ``SerialPortSelector`` used by
  ``config_flow``, so the integration cannot even be imported there.
"""

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load ``custom_components.*`` in every test."""
    yield

import os

import pytest

from exchange_simulator.feed import generate_feed


@pytest.fixture
def spec_version():
    """Which spec the gateway runs: SPEC_VERSION=v1|v2 (CI matrix sets it)."""
    return os.environ.get("SPEC_VERSION", "v1")


@pytest.fixture
def feed():
    return generate_feed(50, seed=42)

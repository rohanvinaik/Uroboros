"""The transfer-20261113 instruments are archived: their archive recorded the 4B profile's own reply allowance, so
every test here holds the profile without the production output-headroom policy (``experiments/conftest.py``). The
pin is this instrument's, by directory; it does not reach any other experiment."""

import pytest


@pytest.fixture(autouse=True)
def _archived_instrument_profile(historic_4b_profile):
    return historic_4b_profile

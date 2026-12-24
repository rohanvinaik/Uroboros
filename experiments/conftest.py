"""Fixtures for experiment tests.

The production 4B output-headroom policy (``budget.reply_allowance``) applies to every experiment test by default, so
a current or future campaign is tested under the policy it will run with. An archived instrument that reproduces a
request its archive recorded under the profile as it stood then asks for ``historic_4b_profile`` explicitly (a
module's ``pytestmark = pytest.mark.usefixtures("historic_4b_profile")``). Nothing here is selected by a path or a
date, and a driver that pins its own budget removes the policy from its own record (``probe_writer.requests``).
The policy itself is pinned by ``tests/test_output_headroom.py``."""

import pytest

from uroboros.harness import contract


@pytest.fixture
def historic_4b_profile(monkeypatch):
    """The 4B profile without the production output-headroom policy: its own reply allowance, as archived."""
    record = {key: value for key, value in contract.MODELS[contract.LINE_MODEL].items() if key != "output_headroom"}
    monkeypatch.setitem(contract.MODELS, contract.LINE_MODEL, record)
    return record

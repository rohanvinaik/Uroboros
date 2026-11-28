"""Shared fixtures."""

import pytest

from uroboros.harness import contract


@pytest.fixture
def historic_4b_profile(monkeypatch):
    """The 4B profile as an archived experiment recorded it: the profile's own reply allowance, with no
    production output-headroom policy (``budget.reply_allowance``).

    A historic replay is an experiment with its specific profile. It must reproduce the request its archive
    recorded, so it holds the profile without the policy; the production policy is pinned by its own tests."""
    record = {key: value for key, value in contract.MODELS[contract.LINE_MODEL].items() if key != "output_headroom"}
    monkeypatch.setitem(contract.MODELS, contract.LINE_MODEL, record)
    return record

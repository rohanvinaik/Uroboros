"""Shared fixtures."""

import ast
import json

import pytest


@pytest.fixture
def archived_receiver_wire(monkeypatch):
    """Opt-in for pre-AST transcript fixtures; production tests never use this."""
    from uroboros.harness import interface_build

    monkeypatch.setattr(interface_build, "run", interface_build.run_archived)


@pytest.fixture
def typed_receiver_reply():
    """Encode trusted fixture definitions before handing them to production transport."""
    from uroboros.harness import contract

    def encode(definitions):
        nodes = ast.parse(definitions).body if isinstance(definitions, str) else definitions
        bodies, imports = {}, []
        for node in nodes:
            if isinstance(node, ast.FunctionDef):
                status, body = contract.json_from_ast(node.body)
                assert status == "ok"
                bodies[node.name] = body
            else:
                assert isinstance(node, (ast.Import, ast.ImportFrom))
                status, value = contract.json_from_ast(node)
                assert status == "ok"
                imports.append(value)
        return json.dumps({"bodies": bodies, "imports": imports}), {}

    return encode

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

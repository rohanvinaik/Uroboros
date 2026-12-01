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
def archived_v5_receiver_wire(monkeypatch):
    """Use the v5 compiler and current policy for recorded v5 wire fixtures."""
    from uroboros.harness import interface_build, receiver_ast

    def replay(*args):
        return interface_build.run_archived_ast(*args, wire_version=receiver_ast.COMPACT_VERSION, current_policy=True)

    monkeypatch.setattr(interface_build, "run", replay)


@pytest.fixture
def archived_v6_receiver_wire(monkeypatch):
    """Reproduce the v6 policy when a fixture supplies its old authoring replies."""
    from uroboros.harness import interface_build, model, receiver_ast

    def replay(folder, result, model_key, chat, attempts, python):
        return interface_build.run_archived_ast(folder, result, model_key, chat or model.chat, attempts, python,
                                                wire_version=receiver_ast.PYTHON_VERSION, current_policy=True)

    monkeypatch.setattr(interface_build, "run", replay)


@pytest.fixture
def typed_receiver_reply(archived_v5_receiver_wire):
    """Encode fixture definitions for the explicitly selected v5 replay."""
    from uroboros.harness import receiver_constituents

    def encode(definitions):
        nodes = ast.parse(definitions).body if isinstance(definitions, str) else definitions
        bodies, imports = {}, []
        for node in nodes:
            if isinstance(node, ast.FunctionDef):
                bodies[node.name] = list(map(receiver_constituents.encode_statement, node.body))
            else:
                assert isinstance(node, (ast.Import, ast.ImportFrom))
                imports.append(ast.unparse(node))
        return json.dumps({"bodies": bodies, "imports": imports}), {}

    return encode


@pytest.fixture
def python_receiver_reply():
    """Hand trusted fixture Python through the stock proposal transport."""
    def reply(definitions, payload=None):
        text = definitions if isinstance(definitions, str) else ast.unparse(ast.Module(definitions, []))
        if payload is not None and (schema := payload.get("format")) is not None:
            properties = schema["properties"]
            assert all(field.get("type") == "string" for field in properties.values())
            bodies = {node.name: ast.unparse(ast.Module(node.body, [])) for node in ast.parse(text).body}
            if set(properties) == {"body"}:
                body, = bodies.values()
                return json.dumps({"body": body}), {}
            assert bodies.keys() <= properties.keys()
            return json.dumps(bodies), {}
        return text, {}

    return reply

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

"""Public source questions precede complete receiver attribution."""

import ast
import json
import runpy

import pytest

from scripts import record_run
from uroboros.harness import (
    build,
    detective,
    receiver_constituents,
    receiver_history,
    receiver_roles,
)

SOURCE = '''\
class Box:
    def __init__(self): self.weights = {}
    def load(self, label: str, weight: int) -> None: self.weights[label] = weight
    def weight(self, label: str) -> int: return self.weights.get(label, 0)
    def count(self) -> int: return len(self.weights)
    def total(self) -> int: return sum(self.weights.values())
    def clear(self, label: str) -> bool: return label in self.weights
'''
PROSE = '''\
A new box starts with no entries.
Loading assigns the supplied weight to its label. Reading a label gives its weight or zero if it is absent.
Counting gives the number of labels and totaling gives the combined weight.
Clearing removes only the named entry and reports whether it existed before that operation.
Worked example:
load('map', 7) returns None
load('fern', 3) returns None
weight('map') returns 7
count() returns 2
weight('fern') returns 3
total() returns 10
'''


def _pack(raw, tmp_path):
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "public-first", "project_id": "receiver", "family_id": "public-history",
                                "split": "development", "mode": "scripted", "entrypoint": "build", "inputs": ["box.py", "brief.txt"],
                                "provenance": "provenance.json", "execution_roots": ["run"]}))
    (raw / "provenance.json").write_text(json.dumps({"argv": ["uroboros", "build", "brief.txt", "--interface", "box.py"]}))
    packed = record_run.pack(raw, case, tmp_path / "bundle")
    assert record_run.verify(tmp_path / "bundle") == packed


@pytest.mark.parametrize("decided", [True, False])
def test_public_history_gains_scoped_repair_and_retains_full_source_residual(tmp_path, decided):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "box.py").write_text(SOURCE)
    (raw / "brief.txt").write_text(PROSE)
    sent = []

    def chat(_endpoint, payload, _timeout, _api):
        sent.append(payload)
        prompt = payload["messages"][-1]["content"]
        if len(sent) == 1:
            sheet = json.loads(prompt)
            assert "customer_request" in sheet and "requirement" not in sheet
            test = sheet["history"]["probe"]
            assert [row["call"]["method"] for row in test.values()] == ["clear", "weight", "count", "weight"]
            assert test["P4"]["call"]["args"] == ["fern"]
            return json.dumps({"answer": {"answers": {"P1": {"return": True} if decided else {"open": "The result is unsettled."},
                                                       "P2": {"return": 0}, "P3": {"return": 1}, "P4": {"return": 3}}}}), {}
        if len(sent) == 2:
            sheet = json.loads(prompt)
            assert [step["expect"] for step in sheet["history"]["test"]] == [
                {"return": True}, {"return": 0}, {"return": 1}, {"return": 3},
            ]
            return json.dumps({"answer": {"decision": "confirm", "reason": "Only the removed label changes."}}), {}
        assert len(sent) == 3
        bodies = payload["format"]["properties"]["bodies"]["properties"]
        assert set(bodies) == {"clear", "weight"}
        code = {"clear": "return self.weights.pop(label, None) is not None", "weight": "return self.weights.get(label, 0)"}
        return json.dumps({"bodies": {name: [receiver_constituents.encode_statement(statement)
                                              for statement in ast.parse(code[name]).body] for name in bodies}}), {}

    result = build.build({"path": "box.py", "prose": PROSE, "interface": {
        "source": SOURCE, "starter": SOURCE, "module": None,
    }}, raw / "run", "qwen3.5-4b", chat=chat, interface_attempts=1)
    assert result["outcome"] == "refused", result
    if decided:
        assert result["residuals"][0]["code"] == "interface:receiver_source_coverage_open", result["residuals"]
        selected = result["receiver_partial_source"]
        box = runpy.run_path(selected["path"])["Box"]()
        box.load("map", 7)
        box.load("fern", 3)
        assert (box.clear("map"), box.weight("map"), box.count(), box.weight("fern")) == (True, 0, 1, 3)
        assert selected["observations_passed"] > 5
        _pack(raw, tmp_path)
    else:
        assert result["residuals"][0]["code"] == "receiver_roles:intake_open"
        assert len(sent) == 1 and "receiver_partial_source" not in result


def test_nullary_fallback_schema_has_no_empty_operand_enum():
    signatures = {"__init__": "def __init__(self):", "read": "def read(self) -> int:", "move": "def move(self) -> int:"}
    catalog = {"clauses": [{"line": 1, "text": "The move returns the stored value.", "method": "move"}]}
    form = receiver_roles._schema(catalog, signatures, sourced_guards=True)

    def check(node):
        if isinstance(node, dict):
            if "enum" in node:
                assert node["enum"]
            for item in node.values():
                check(item)
        elif isinstance(node, list):
            for item in node:
                check(item)

    check(form)
    empty = receiver_roles._schema({"clauses": []}, signatures, sourced_guards=True)
    assert empty["properties"]["decision"]["enum"] == ["abstain"]


def test_atomic_question_asks_for_effect_and_derives_later_numeric_result():
    signatures = {"__init__": "def __init__(self):", "load": "def load(self, amount: int) -> None:",
                  "clear": "def clear(self) -> bool:", "read": "def read(self) -> int:"}
    lines = ["Start at zero.", "Load the supplied amount.", "Clearing reports success.", "Read the current amount."]
    rows = [{"line": n, "text": text, "method": method, "required": True}
            for n, (method, text) in enumerate(zip(signatures, lines, strict=True), 1)]
    catalog = {"clauses": rows}

    def branch(line, effect, value):
        return {"lines": [line], "when": {"op": "always"}, "effect": effect, "outcome": {"op": "return", "value": value}}

    def program(effect):
        return {"decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [1]},
                "non_normative": [], "open": [], "operations": {
                    "load": [branch(2, {"op": "assign", "value": {"op": "arg", "arg": "amount"}}, {"op": "literal", "value": None})],
                    "clear": [branch(3, effect, {"op": "literal", "value": True})],
                    "read": [branch(4, {"op": "identity"}, {"op": "current"})],
                }}

    basis = {"candidates": {
        "preserve": {"proposal": program({"op": "identity"})},
        "clear": {"proposal": program({"op": "assign", "value": {"op": "literal", "value": 0}})},
    }}
    given = [{"method": "load", "args": [5], "expect": {"return": None}}, {"method": "read", "args": [], "expect": {"return": 5}}]
    question = {"construct": {"args": []}, "given": given,
                "probe": {"P1": {"call": {"method": "clear", "args": []}}, "P2": {"call": {"method": "read", "args": []}}}}
    question["effects"] = receiver_history._atomic_effect(catalog, signatures, basis, question)
    sheet = receiver_history._question("Clearing resets the stored value to zero and reports success.", question)
    assert set(sheet["effects"]) == {"A", "B"} and all(isinstance(text, str) for text in sheet["effects"].values())
    assert "probe" not in sheet["history"]
    assert [step["expect"] for step in receiver_history._history(question, {"effect": "A"})] == [{"return": True}, {"return": 5}]
    assert [step["expect"] for step in receiver_history._history(question, {"effect": "B"})] == [{"return": True}, {"return": 0}]


@pytest.mark.parametrize("singleton", [True, False])
def test_authored_observations_do_not_require_a_rival(tmp_path, singleton):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    source = """\
class Meter:
    def __init__(self): self.value = 0
    def load(self, amount: int) -> None: self.value = amount
    def read(self) -> int: return self.value
"""
    prose = "load(9) returns None\nread() returns 9"

    def probe(value):
        return {"id": f"load_{value}", "mode": "receiver", "bind": {}, "output": f"seen_{value}",
                "execution": {"history": {"steps": [{"method": "load", "args": [value], "expect": {"return": None}},
                                                    {"method": "read", "args": []}]}, "point": 1}}

    def obligation(value):
        predicate = {"op": "eq", "args": [{"ref": f"seen_{value}"}, {"literal": value}]}
        if value == 2 and not singleton:
            predicate = {"op": "or", "args": [predicate, {"op": "eq", "args": [{"ref": "seen_2"}, {"literal": 3}]}]}
        return {"id": f"required_{value}", "predicate": predicate, "source": "The authorized reading on this public prefix."}

    semantic = {
        "authority": {"kind": "authored", "source": "Authorized phase readings"},
        "contract": {"format": "semantic.contract/1", "id": "phase_readings", "definitions": {},
                     "roles": {f"seen_{n}": {"sort": "int", "domain": [n, n + 1]} for n in (2, 4)},
                     "obligations": [obligation(n) for n in (2, 4)]},
        "policy": {"format": "semantic.policy/1", "sites": []},
        "probes": [probe(n) for n in (2, 4)],
    }

    def no_writer(*_args):
        pytest.fail("No authoring or writer call is warranted.")

    report = build.build({"path": "meter.py", "prose": prose, "interface": {
        "source": source, "starter": source, "module": None, "semantic": semantic,
    }}, tmp_path / "run", "qwen3.5-4b", chat=no_writer, interface_attempts=1)
    if singleton:
        assert report["outcome"] == "checked_histories", report["residuals"]
        assert report["observations_passed"] == 6
        checked = json.loads((tmp_path / "run" / "receiver_opening_checked.json").read_text())
        assert len(checked["obligations"]) == 4
    else:
        assert report["outcome"] == "refused"
        assert report["residuals"][0]["code"] == "receiver_semantic:authored_observation_open"


@pytest.mark.parametrize("given", [False, True])
def test_authored_observation_can_start_at_constructor_state(tmp_path, given):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    source = """\
class Meter:
    def __init__(self, initial: int): self.value = initial
    def tune(self, next_value: int) -> int:
        before = self.value
        self.value = next_value
        return before
    def read(self) -> int: return self.value
"""
    construct = {"args": [6]}
    semantic = {
        "authority": {"kind": "authored", "source": "The first tune returns the initial value."},
        "contract": {"format": "semantic.contract/1", "id": "initial_phase", "definitions": {},
                     "roles": {"result": {"sort": "int", "domain": [1, 6]}},
                     "obligations": [{"id": "initial_result", "source": "The initial value is 6.",
                                      "predicate": {"op": "eq", "args": [{"ref": "result"}, {"literal": 6}]}}]},
        "policy": {"format": "semantic.policy/1", "sites": []},
        "probes": [{"id": "first_tune", "mode": "receiver", "bind": {}, "output": "result", "execution": {
            "history": {"construct": construct, "steps": [{"method": "tune", "args": [1]}]}, "point": 0,
        }}],
    }
    interface = {"source": source, "starter": source, "module": None, "semantic": semantic}
    if given:
        interface["histories"] = [{"construct": construct, "steps": [{"method": "read", "args": [], "expect": {"return": 6}}]}]

    def no_writer(*_args):
        pytest.fail("The checked first tune needs no writer.")

    report = build.build({"path": "meter.py", "prose": "Build the saved setting.", "interface": interface},
                         tmp_path / "run", "qwen3.5-4b", chat=no_writer, interface_attempts=1)
    assert report["outcome"] == "checked_histories", report["residuals"]
    assert report["observations_passed"] == (2 if given else 1)
    checked = json.loads((tmp_path / "run" / "receiver_opening_checked.json").read_text())
    assert checked["obligations"] == [f"history:{int(given)}:0"]


def test_supplied_test_load_is_checked_before_optional_source_history(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")

    def no_transport(*_args):
        pytest.fail("The supplied test loader failed before semantic authoring.")

    report = build.build({"path": "box.py", "prose": PROSE, "interface": {
        "source": SOURCE, "starter": SOURCE, "module": None, "tests": {"supplied.py": "from unittest import MissingAttribute"},
    }}, tmp_path / "run", "qwen3.5-4b", chat=no_transport, interface_attempts=1)
    fault, = report["residuals"]
    assert fault["code"] == "interface:test_load" and "ImportError" in fault["detail"]
    assert report["attempts"] == []

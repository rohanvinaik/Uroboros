"""Selected stdlib members survive writing, while neighbouring imports stay closed."""
import pytest

from tests.test_harness import _holds, _open_contract
from tests.test_writer_stdlib import DECLARATION, import_schema, statement_node
from uroboros.harness import build, contract, detective, interface_shape

MEMBER_CASES = [
    pytest.param(
        "from datetime import timedelta as Duration",
        "Duration(minutes=value).total_seconds()",
        [(2, 120.0), (-1, -60.0)],
        id="duration",
    ),
    pytest.param(
        "from enum import IntEnum",
        "IntEnum('Stage', {'pending': 1, 'ready': 2})(value).name",
        [(2, "ready"), (1, "pending")],
        id="enum-name",
    ),
    pytest.param(
        "from json import dumps as encode, loads as decode",
        "encode(decode(value), sort_keys=True, separators=(',', ':'))",
        [('{"z":1, "a":true}', '{"a":true,"z":1}'), (' ["x", null] ', '["x",null]')],
        id="json-roundtrip",
    ),
    pytest.param(
        "from operator import itemgetter as field",
        "field('title')(value)",
        [({"title": "A", "group": 7}, "A"), ({"title": "B"}, "B")],
        id="record-field",
    ),
    pytest.param(
        "from string import ascii_lowercase",
        "ascii_lowercase[value]",
        [(0, "a"), (-1, "z")],
        id="alphabet-index",
    ),
]


def test_named_imports_contribute_the_actual_binding_and_class_attributes():
    declarations = {"imports": ["from datetime import timedelta as Span", "from string import digits as numerals"]}
    names, callables, attributes = contract._imported_scope(declarations)
    assert names == {"Span", "numerals"} and callables == {"Span"}
    assert "total_seconds" in attributes and "get_type_hints" not in attributes


@pytest.mark.parametrize(("statement", "expression", "examples"), MEMBER_CASES)
def test_selected_members_reach_schema_classic_fill_and_sandboxed_class_run(statement, expression, examples, tmp_path, python_receiver_reply):
    opened, reply = _open_contract()
    proposed = statement_node(statement)
    assert _holds([proposed], import_schema(opened)) == ""
    status, filled = contract.fill(opened, "polarity", {**reply, "imports": [proposed]})
    assert status == "filled"
    status, source = contract.render_module(filled)
    assert status == "ok" and statement in source

    declaration = "class Adapter:\n    def convert(self, value): pass"
    edit = f"{statement}\n\ndef convert(self, value):\n    return {expression}"
    assert interface_shape.apply_patch(declaration, declaration, None, edit)["outcome"] == "written"
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("class execution requires the candidate sandbox")
    spec = {
        "path": "adapter.py",
        "prose": "\n".join(f"convert({value!r}) returns {expected!r}" for value, expected in examples),
        "interface": {"module": None, "source": declaration, "starter": declaration},
    }
    result = build.build(spec, tmp_path / "run", "qwen3.5-4b", interface_attempts=1, chat=lambda *args: python_receiver_reply(edit))
    assert result["outcome"] == "checked_histories", result
    assert result["attempts"][0]["selected"] and result["observations_passed"] == len(examples)


@pytest.mark.parametrize(
    ("statement", "refused"),
    [
        ("from datetime import datetime", "datetime.datetime"),
        ("from enum import EnumMeta", "enum.EnumMeta"),
        ("from json import loads, load as read_stream", "json.load"),
        ("from operator import attrgetter as read_attr", "operator.attrgetter"),
        ("from string import Formatter", "string.Formatter"),
        ("from typing import get_type_hints", "typing.get_type_hints"),
        *((f"import {module} as selected", module) for module in ("datetime", "enum", "json", "operator", "string", "typing")),
    ],
)
def test_restricted_imports_refuse_atomically_in_both_writers(statement, refused):
    opened, reply = _open_contract()
    proposed = statement_node(statement)
    assert _holds([proposed], import_schema(opened)) != ""
    code, unchanged = contract.fill(opened, "polarity", {**reply, "imports": [proposed]})
    assert code == f"bad_reply:imports[0]:unlisted:{refused}"
    assert unchanged == opened
    refused_edit = interface_shape.apply_patch(DECLARATION, DECLARATION, None, statement + "\ndef value(self): return 1")
    assert refused_edit["code"] == "interface:import" and "source" not in refused_edit

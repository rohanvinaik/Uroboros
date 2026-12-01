"""Writer-generated standard imports reach both Python implementation paths."""

import ast

import pytest

from tests.test_harness import _holds, _open_contract
from uroboros.harness import build, contract, detective, interface_shape

LIBRARY_EXAMPLES = {
    "copy": ("library.deepcopy(value)", [({"pages": [[1]]}, {"pages": [[1]]}), (["a", []], ["a", []])]),
    "binascii": ("library.hexlify(value.encode()).decode()", [("A", "41"), ("?", "3f")]),
    "struct": ("library.pack('>H', value).hex()", [(258, "0102"), (255, "00ff")]),
    "array": ("library.array('i', value).count(3)", [([3, 2, 3], 2), ([], 0)]),
    "difflib": ("library.get_close_matches(value, ['red', 'blue'], n=1)", [("reed", ["red"]), ("xyz", [])]),
    "fnmatch": ("library.fnmatchcase(value, 'a*')", [("apple", True), ("Apple", False)]),
    "graphlib": (
        "list(library.TopologicalSorter(value).static_order())",
        [({"end": ["start"]}, ["start", "end"]), ({"middle": ["before"], "after": ["middle"]}, ["before", "middle", "after"])],
    ),
    "heapq": ("library.nsmallest(2, value)", [([5, 3, 1], [1, 3]), ([], [])]),
    "ipaddress": ("library.ip_network(value).num_addresses", [("192.0.2.0/30", 4), ("2001:db8::/127", 2)]),
    "numbers": ("isinstance(value, library.Integral)", [(3, True), (3.5, False)]),
    "textwrap": ("library.wrap(value, width=5)", [("one two", ["one", "two"]), ("short", ["short"])]),
    "colorsys": (
        "list(library.rgb_to_hsv(*value))",
        [([1.0, 0.0, 0.0], [0.0, 1.0, 1.0]), ([1.0, 1.0, 1.0], [0.0, 0.0, 1.0])],
    ),
}
DECLARATION = "class Record:\n    def value(self): pass"


def statement_node(statement):
    status, node = contract.json_from_ast(ast.parse(statement).body[0])
    assert status == "ok"
    return node


def import_schema(opened):
    schema = contract.call_schema(opened, "polarity")
    assert isinstance(schema, dict)
    return schema["properties"]["imports"]


@pytest.mark.parametrize(
    ("statement", "expected"),
    [
        ("from typing import Optional as Maybe, Union", "filled"),
        ("from typing import List, Literal", "filled"),
        ("from typing import get_type_hints", "unlisted:typing.get_type_hints"),
        ("from typing import Optional, get_type_hints", "unlisted:typing.get_type_hints"),
        ("import typing as hints", "unlisted:typing"),
        ("from .typing import Optional", "unlisted:."),
    ],
)
def test_typing_member_policy_agrees_at_decode_and_fill(statement, expected):
    opened, reply = _open_contract()
    proposed = statement_node(statement)
    code, result = contract.fill(opened, "polarity", {**reply, "imports": [proposed]})
    assert (_holds([proposed], import_schema(opened)) == "") == (expected == "filled")
    if expected == "filled":
        assert code == expected
    else:
        assert code == f"bad_reply:imports[0]:{expected}" and result == opened


@pytest.mark.parametrize("module", LIBRARY_EXAMPLES)
def test_generated_imports_survive_both_writers(module):
    opened, reply = _open_contract()
    proposal = statement_node(f"import {module} as library")
    assert _holds([proposal], import_schema(opened)) == ""
    assert contract.fill(opened, "polarity", {**reply, "imports": [proposal]})[0] == "filled"
    edit = f"import {module} as library\ndef value(self): return 1"
    assert interface_shape.apply_patch(DECLARATION, DECLARATION, None, edit)["outcome"] == "written"


@pytest.mark.parametrize("module", LIBRARY_EXAMPLES)
def test_stock_build_executes_each_library_against_witnessed_values(module, tmp_path, python_receiver_reply):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    expression, examples = LIBRARY_EXAMPLES[module]
    declaration = "class Transform:\n    def apply(self, value): pass"
    spec = {
        "path": "transform.py",
        "prose": "\n".join(f"apply({value!r}) returns {expected!r}" for value, expected in examples),
        "interface": {"module": None, "source": declaration, "starter": declaration},
    }
    edit = f"import {module} as library\ndef apply(self, value): return {expression}"
    result = build.build(spec, tmp_path / "run", "qwen3.5-4b", interface_attempts=1, chat=lambda *args: python_receiver_reply(edit))
    assert result["outcome"] == "checked_histories", result
    assert result["attempts"][0]["selected"] and result["observations_passed"] == len(examples)


@pytest.mark.parametrize("statement", ["import pathlib", "from os import remove as discard"])
def test_filesystem_imports_still_refused_at_each_boundary(statement):
    opened, reply = _open_contract()
    proposal = statement_node(statement)
    assert _holds([proposal], import_schema(opened)) != ""
    code, unchanged = contract.fill(opened, "polarity", {**reply, "imports": [proposal]})
    assert code.startswith("bad_reply:imports[0]:unlisted:")
    assert unchanged == opened
    result = interface_shape.apply_patch(DECLARATION, DECLARATION, None, statement + "\ndef value(self): return 1")
    assert result["code"] == "interface:import" and "source" not in result


@pytest.mark.parametrize(
    ("imports", "expression", "examples"),
    [
        ("from csv import DictReader\nfrom io import StringIO", "list(DictReader(StringIO(value)))",
         [("name,age\nJoe,25\n", [{"name": "Joe", "age": "25"}]), ("name,age\n", [])]),
        ("from io import BytesIO", "BytesIO(value.encode()).getvalue().hex()", [("hello", "68656c6c6f"), ("", "")]),
        ("from base64 import urlsafe_b64encode", "urlsafe_b64encode(value.encode()).decode()",
         [("hello", "aGVsbG8="), ("", "")]),
        ("from hashlib import sha256", "sha256(value.encode()).hexdigest()[:8]", [("abc", "ba7816bf"), ("", "e3b0c442")]),
        ("from urllib.parse import parse_qs", "parse_qs(value)",
         [("q=hello+world", {"q": ["hello world"]}), ("q=%E2%98%83", {"q": ["☃"]})]),
    ],
)
def test_named_in_memory_imports_reach_both_writers(imports, expression, examples, tmp_path, python_receiver_reply):
    opened, reply = _open_contract()
    additions = [statement_node(statement) for statement in imports.splitlines()]
    assert _holds(additions, import_schema(opened)) == ""
    assert contract.fill(opened, "polarity", {**reply, "imports": additions})[0] == "filled"

    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    declaration = "class Transform:\n    def apply(self, value): pass"
    spec = {
        "path": "transform.py",
        "prose": "\n".join(f"apply({given!r}) returns {expected!r}" for given, expected in examples),
        "interface": {"module": None, "source": declaration, "starter": declaration},
    }
    edit = f"{imports}\ndef apply(self, value): return {expression}"
    result = build.build(spec, tmp_path / "run", "qwen3.5-4b", interface_attempts=1, chat=lambda *args: python_receiver_reply(edit))
    assert result["outcome"] == "checked_histories", result
    assert result["observations_passed"] == len(examples)


@pytest.mark.parametrize(
    "statement",
    [
        "import io", "from io import FileIO", "from csv import register_dialect",
        "from hashlib import file_digest", "from base64 import encode",
        "import urllib.parse", "from urllib import request",
    ],
)
def test_adjacent_stdlib_imports_stay_outside_the_named_subset(statement):
    opened, reply = _open_contract()
    node = statement_node(statement)
    assert _holds([node], import_schema(opened)) != ""
    assert contract.fill(opened, "polarity", {**reply, "imports": [node]})[0].startswith(
        "bad_reply:imports[0]:unlisted:"
    )
    result = interface_shape.apply_patch(DECLARATION, DECLARATION, None, statement + "\ndef value(self): return 1")
    assert result["code"] == "interface:import" and result["reason"].startswith("unlisted:")


def test_used_deepcopy_alias_survives_generation_and_classic_render():
    opened, reply = _open_contract()
    import_alias = statement_node("from copy import deepcopy as detach")
    assert _holds([import_alias], import_schema(opened)) == ""
    code = [statement_node("return detach(prefix_code)")]
    status, filled = contract.fill(opened, "polarity", {**reply, "code": code, "imports": [import_alias]})
    assert status == "filled"
    status, source = contract.render_module(filled)
    assert status == "ok"
    assert "from copy import deepcopy as detach" in source and "return detach(prefix_code)" in source


def test_build_observes_a_detached_nested_snapshot(tmp_path, python_receiver_reply):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    declaration = """class Archive:
    def __init__(self): self.pages = [[]]
    def save(self): pass
    def write(self, text): self.pages[0].append(text)
    def saved(self): pass
"""
    spec = {
        "path": "archive.py",
        "prose": """The saved pages keep the contents they had at the last save.
write('first') returns None
save() returns None
write('second') returns None
saved() returns [['first']]""",
        "interface": {"module": None, "source": declaration, "starter": declaration},
    }
    method_edit = """from copy import deepcopy as detach
def save(self): self.snapshot = detach(self.pages)
def saved(self): return self.snapshot"""
    result = build.build(
        spec, tmp_path / "run", "qwen3.5-4b", interface_attempts=1, chat=lambda *args: python_receiver_reply(method_edit)
    )
    assert result["outcome"] == "checked_histories", result
    assert result["attempts"][0]["selected"] and result["observations_passed"] == 4

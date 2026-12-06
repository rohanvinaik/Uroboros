"""Tests for uroboros/python_compiler.py: the writer reply's AST checks (L5, unit 1). Each case is a reply, a slot and the
excluded realizations; the check order is the one in the module docstring."""

import ast

import pytest

from uroboros import codes, python_compiler
from uroboros.python_compiler import SYNTHETIC_INIT_HEADER, Slot, compile_reply, realization_key

FUNCTION = Slot(("docs", "size"), "def size(xs: list[int]) -> int: ...")
METHOD = Slot(("docs", "Store", "get"), "def get(self, key: str) -> int: ...")
NONE = frozenset()


def key_of(source: str) -> str:
    """The realization key of the one def the source holds."""
    node = ast.parse(source).body[0]
    assert isinstance(node, ast.FunctionDef)
    return realization_key(node)


def admitted(reply, slot=FUNCTION, excluded=NONE):
    result = compile_reply(reply, slot, excluded)
    assert result.code == "admitted", result.detail
    return result


def refused(reply, slot=FUNCTION, excluded=NONE):
    result = compile_reply(reply, slot, excluded)
    assert result.code != "admitted"
    assert result.source is None and result.realization is None
    return result


def test_a_matching_def_is_admitted_with_its_text_and_realization():
    reply = "def size(xs: list[int]) -> int:\n    return len(xs)\n"
    result = admitted(reply)
    assert result.source == reply
    assert result.detail == ""
    assert result.realization == key_of(reply)


def test_a_method_slot_takes_the_method_def_with_self():
    reply = "def get(self, key: str) -> int:\n    return 1\n"
    assert admitted(reply, METHOD).source == reply


def test_an_async_def_is_admitted_only_against_an_async_header():
    slot = Slot(("docs", "fetch"), "async def fetch(url: str) -> bytes: ...")
    assert admitted("async def fetch(url: str) -> bytes:\n    return b''\n", slot).code == "admitted"
    result = refused("def fetch(url: str) -> bytes:\n    return b''\n", slot)
    assert result.code == "declaration"
    assert "kind" in result.detail


def test_a_syntax_error_is_refused_as_syntax():
    result = refused("def size(xs: list[int]) -> int\n    return 1\n")
    assert result.code == "syntax"
    assert "does not parse" in result.detail


def test_two_top_level_statements_are_refused_as_scope():
    result = refused("import math\ndef size(xs: list[int]) -> int:\n    return len(xs)\n")
    assert result.code == "scope"
    assert "2 top-level statements" in result.detail


def test_a_top_level_assignment_is_refused_as_scope():
    result = refused("TOTAL = 1\n")
    assert result.code == "scope"
    assert "Assign" in result.detail


def test_a_non_stdlib_import_in_the_body_is_refused_as_scope():
    reply = "def size(xs: list[int]) -> int:\n    import numpy\n    return len(xs)\n"
    result = refused(reply)
    assert result.code == "scope"
    assert "numpy" in result.detail


def test_a_relative_import_in_the_body_is_refused_as_scope():
    reply = "def size(xs: list[int]) -> int:\n    from . import helper\n    return helper(xs)\n"
    result = refused(reply)
    assert result.code == "scope"
    assert "." in result.detail


def test_a_standard_library_import_in_the_body_is_admitted():
    reply = "def size(xs: list[int]) -> int:\n    import math\n    from collections import Counter\n    return math.floor(len(xs))\n"
    assert admitted(reply).code == "admitted"


@pytest.mark.parametrize("reply, fragment", [
    ("def count(xs: list[int]) -> int:\n    return len(xs)\n", "name"),
    ("def size(ys: list[int]) -> int:\n    return len(ys)\n", "positional argument ys"),
    ("def size(xs: list[str]) -> int:\n    return len(xs)\n", "positional argument xs"),
    ("def size(xs) -> int:\n    return len(xs)\n", "positional argument xs"),
    ("def size(xs: list[int], extra: int) -> int:\n    return len(xs)\n", "positional argument extra"),
    ("def size(xs: list[int]) -> str:\n    return str(len(xs))\n", "return annotation"),
    ("def size(xs: list[int], *, flag: bool = False) -> int:\n    return len(xs)\n", "keyword-only"),
])
def test_a_declaration_that_differs_is_refused_naming_the_difference(reply, fragment):
    result = refused(reply)
    assert result.code == "declaration"
    assert fragment in result.detail


def test_a_default_count_that_differs_is_refused():
    slot = Slot(("docs", "size"), "def size(xs: list[int], n: int = 0) -> int: ...")
    result = refused("def size(xs: list[int], n: int) -> int:\n    return n\n", slot)
    assert result.code == "declaration"
    assert "defaults count" in result.detail


def test_a_keyword_default_count_that_differs_is_refused():
    slot = Slot(("docs", "size"), "def size(xs: list[int], *, n: int = 0) -> int: ...")
    result = refused("def size(xs: list[int], *, n: int) -> int:\n    return n\n", slot)
    assert result.code == "declaration"
    assert "keyword defaults count" in result.detail


def test_an_excluded_realization_is_refused_with_its_name():
    reply = "def size(xs: list[int]) -> int:\n    return len(xs)\n"
    key = key_of(reply)
    result = refused(reply, excluded=frozenset({key}))
    assert result.code == "excluded_realization"
    assert "size" in result.detail


def test_a_docstring_does_not_change_the_realization():
    plain = "def size(xs: list[int]) -> int:\n    return len(xs)\n"
    documented = 'def size(xs: list[int]) -> int:\n    """Count the items."""\n    return len(xs)\n'
    assert key_of(plain) == key_of(documented)
    result = refused(documented, excluded=frozenset({key_of(plain)}))
    assert result.code == "excluded_realization"


def test_a_changed_body_is_a_different_realization():
    first = "def size(xs: list[int]) -> int:\n    return len(xs)\n"
    second = "def size(xs: list[int]) -> int:\n    return sum(1 for _ in xs)\n"
    assert key_of(first) != key_of(second)
    assert admitted(second, excluded=frozenset({key_of(first)})).code == "admitted"


def test_every_code_emitted_is_in_the_compiler_table():
    emitted = {
        refused("def (").code,
        refused("TOTAL = 1\n").code,
        refused("def size(ys: list[int]) -> int:\n    return 1\n").code,
        refused("def size(xs: list[int]) -> int:\n    return 1\n",
                excluded=frozenset({key_of("def size(xs: list[int]) -> int:\n    return 1\n")})).code,
        admitted("def size(xs: list[int]) -> int:\n    return 2\n").code,
    }
    assert emitted == set(codes.codes_of("compiler"))


def test_an_unknown_code_is_refused_by_the_record():
    with pytest.raises(ValueError):
        python_compiler.Compiled("unknown", None, None, "", ())


def test_every_result_carries_the_path_of_the_slot_it_was_compiled_for():
    good = "def get(self, key: str) -> int:\n    return 1\n"
    assert compile_reply(good, METHOD, NONE).path == METHOD.path
    for reply in ("def broken(", "x = 1", "def other() -> int:\n    return 1\n"):
        result = compile_reply(reply, METHOD, NONE)
        assert result.code != "admitted" and result.path == METHOD.path
    key = key_of(good)
    assert compile_reply(good, METHOD, frozenset({key})).path == METHOD.path


def test_the_synthetic_init_slot_fixes_only_the_parameters_so_a_return_annotation_is_optional():
    slot = Slot(("m", "K", "__init__"), SYNTHETIC_INIT_HEADER)
    for text in ("def __init__(self):\n    self.items = []", "def __init__(self) -> None:\n    self.items = []"):
        assert compile_reply(text, slot, frozenset()).code == "admitted", text
    for text in ("def __init__(self, n):\n    self.n = n", "def __init__(self) -> int:\n    return 1",
                 "def __init__(self, *, n=1):\n    self.n = n"):
        assert compile_reply(text, slot, frozenset()).code == "declaration", text


def test_a_declared_init_still_needs_its_own_return_annotation():
    declared = Slot(("m", "K", "__init__"), "def __init__(self, n: int) -> None: ...")
    assert compile_reply("def __init__(self, n: int):\n    self.n = n", declared, frozenset()).code == "declaration"


# The reply outside its slot defs (the lead's decision; Rohan, 2026-12-05: "anything that the small agent does should be checked").

from uroboros.python_compiler import Outside, compile_slots  # noqa: E402

SIZE = "def size(xs: list[int]) -> int:\n    return len(xs)\n"
FIRST = Slot(("docs", "first"), "def first(xs: list[int]) -> int: ...")
FIRST_DEF = "def first(xs: list[int]) -> int:\n    return _head(xs)\n"


def code(label, names, source="", owner=None):
    return Outside("code", label, names, source or label, owner)


def judged(defs, slots, outside=(), duplicates=()):
    return compile_slots(dict(defs), slots, NONE, duplicates, outside)


def test_a_slot_def_that_uses_a_name_defined_outside_the_slot_is_refused_as_scope_naming_it_and_the_other_slot_is_admitted():
    outside = (code("def _head", ("_head",), "def _head(xs):\n    return xs[0]"),)
    found, judgement = judged({FUNCTION.path: SIZE, FIRST.path: FIRST_DEF}, (FUNCTION, FIRST), outside)
    assert [c.code for c in found] == ["admitted", "scope"]
    assert found[1].detail == "`_head` is defined outside the slot" and found[1].path == FIRST.path
    assert found[1].source is None and judgement.dropped == ()


def test_a_name_the_def_binds_itself_is_not_a_use_of_the_outside_name():
    outside = (code("assignment n", ("n",)),)
    own = "def size(xs: list[int]) -> int:\n    n = 0\n    for _ in xs:\n        n += 1\n    return n\n"
    found, judgement = judged({FUNCTION.path: own}, (FUNCTION,), outside)
    assert found[0].code == "admitted" and [d[0] for d in judgement.dropped] == ["assignment n"]


def test_outside_code_no_slot_def_uses_is_dropped_and_recorded_with_its_text():
    outside = (code("def helper", ("helper",), "def helper():\n    return 1"), code("expression", (), "print('hi')"))
    found, judgement = judged({FUNCTION.path: SIZE}, (FUNCTION,), outside)
    assert found[0].code == "admitted"
    assert judgement.dropped == (("def helper", "def helper():\n    return 1"), ("expression", "print('hi')"))
    assert judgement.imports == ()


def test_a_standard_library_import_is_kept_and_recorded_and_it_is_not_a_name_outside_the_slot():
    outside = (Outside("import", "import math", ("math",), "import math"),)
    use = "def size(xs: list[int]) -> int:\n    return math.floor(len(xs))\n"
    found, judgement = judged({FUNCTION.path: use}, (FUNCTION,), outside)
    assert found[0].code == "admitted" and judgement.imports == ("import math",) and judgement.dropped == ()


def test_two_defs_for_one_slot_are_refused_as_scope_naming_the_slot():
    found, _ = judged({FUNCTION.path: SIZE}, (FUNCTION,), duplicates=(FUNCTION.path,))
    assert found[0].code == "scope" and found[0].detail == "two definitions of docs.size"


def test_a_method_slot_that_uses_a_member_of_its_class_defined_outside_the_slot_through_self_is_refused():
    outside = (code("def _h", ("_h",), "def _h(self):\n    return 1", "Store"),)
    use = "def get(self, key: str) -> int:\n    return self._h()\n"
    found, _ = judged({METHOD.path: use}, (METHOD,), outside)
    assert found[0].code == "scope" and found[0].detail == "`_h` is defined outside the slot"
    other = "def get(self, key: str) -> int:\n    return _h()\n"  # a bare name is not the class member
    assert judged({METHOD.path: other}, (METHOD,), outside)[0][0].code == "admitted"


def test_a_slot_with_no_def_is_compiled_as_before_and_an_empty_reply_is_a_syntax_or_scope_refusal():
    found, _ = judged({}, (FUNCTION,))
    assert found[0].code != "admitted" and found[0].path == FUNCTION.path

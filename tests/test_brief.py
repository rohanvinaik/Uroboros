"""Tests for uroboros/brief.py: spans cut deterministically, and declared callables with their sorts."""

import pytest

from uroboros.brief import (
    AuthoredBound,
    Span,
    cut_example_blocks,
    cut_prose_spans,
    cut_spans,
    line_of,
    read_brief,
    read_declarations,
    roles_for,
)
from uroboros.brief import Brief, Declarations

DOC_SOURCE = '''
from typing import List

class DocStore:
    def __init__(self, capacity: int, name=None):
        self.capacity = capacity

    def put(self, key: str, value: int) -> None:
        pass

    def size(self) -> int:
        return 0

    def _hidden(self) -> int:
        return 0

    def get(self, key: str):
        return None

def total(xs: List[int], scale: float = 1.0) -> float:
    return 0.0

def _private(x):
    return x
'''


def _texts(spans):
    return [span.text for span in spans]


def test_offsets_match_text():
    text = "First one. Second one.\n- a bullet item\n2. numbered item\n\nLast line"
    for span in cut_spans(text):
        assert text[span.start:span.end] == span.text
        assert span.text == span.text.strip()


def test_span_ids_are_in_order():
    spans = cut_spans("One. Two. Three.")
    assert [span.id for span in spans] == ["s1", "s2", "s3"]


def test_two_sentences_on_one_line_are_two_spans():
    assert _texts(cut_spans("The store keeps keys. A key maps to one value.")) == [
        "The store keeps keys.",
        "A key maps to one value.",
    ]


def test_bullets_are_not_part_of_the_span():
    assert _texts(cut_spans("- put a key\n* get a key\n• remove a key")) == [
        "put a key",
        "get a key",
        "remove a key",
    ]


def test_numbered_items_are_not_part_of_the_span():
    assert _texts(cut_spans("1. first item\n12. second item")) == ["first item", "second item"]


def test_decimal_is_not_split():
    assert _texts(cut_spans("The rate is 3.5 per cent. Done.")) == ["The rate is 3.5 per cent.", "Done."]


def test_line_breaks_split_and_empty_pieces_are_dropped():
    assert _texts(cut_spans("alpha\n\n   \nbeta")) == ["alpha", "beta"]


def test_question_and_exclamation_split():
    assert _texts(cut_spans("Is it full? Yes!")) == ["Is it full?", "Yes!"]


def test_bullet_marker_needs_a_following_space():
    # "-5 degrees" is not a bullet, and a dash inside a line is not a bullet marker.
    assert _texts(cut_spans("-5 degrees is cold")) == ["-5 degrees is cold"]


def test_span_is_a_frozen_dataclass():
    span = cut_spans("One.")[0]
    assert span == Span("s1", 0, 4, "One.")
    with pytest.raises(AttributeError):
        span.text = "other"  # type: ignore[misc]


def test_read_declarations_skips_bodies_and_private_names():
    decl = read_declarations("store", DOC_SOURCE)
    paths = [callable_.path for callable_ in decl.callables]
    assert ("store", "DocStore") in paths
    assert ("store", "DocStore", "put") in paths
    assert ("store", "DocStore", "size") in paths
    assert ("store", "DocStore", "get") in paths
    assert ("store", "total") in paths
    assert ("store", "DocStore", "_hidden") not in paths
    assert ("store", "_private") not in paths
    assert all(path[-1] != "__init__" for path in paths)


def test_constructor_params_come_from_init_without_self():
    decl = read_declarations("store", DOC_SOURCE)
    constructor = next(c for c in decl.callables if c.path == ("store", "DocStore"))
    assert constructor.kind == "class"
    assert constructor.returns == "DocStore"
    assert [(p.name, p.sort, p.has_default) for p in constructor.params] == [
        ("capacity", "int", False),
        ("name", "", True),
    ]


def test_roles_for_a_function_include_its_result():
    decl = read_declarations("store", DOC_SOURCE)
    assert roles_for(decl, ("store", "total")) == {"xs": "list", "scale": "float", "result": "float"}


def test_roles_for_a_method_drop_self_and_map_none_return():
    decl = read_declarations("store", DOC_SOURCE)
    assert roles_for(decl, ("store", "DocStore", "put")) == {"key": "str", "value": "int", "result": "none"}


def test_roles_for_a_method_with_no_return_annotation_has_no_result():
    decl = read_declarations("store", DOC_SOURCE)
    assert roles_for(decl, ("store", "DocStore", "get")) == {"key": "str"}


def test_roles_for_a_class_has_no_result_role():
    decl = read_declarations("store", DOC_SOURCE)
    assert roles_for(decl, ("store", "DocStore")) == {"capacity": "int", "name": ""}


def test_unannotated_param_has_empty_sort():
    decl = read_declarations("store", "def f(x, y: int):\n    return x\n")
    assert roles_for(decl, ("store", "f")) == {"x": "", "y": "int"}


def test_syntax_error_in_declarations_is_value_error():
    with pytest.raises(ValueError):
        read_declarations("m", "def broken(:\n")


def test_read_brief_bundles_text_spans_and_declarations():
    brief = read_brief("Keep a key. Read it back.", "store", DOC_SOURCE)
    assert brief.text == "Keep a key. Read it back."
    assert _texts(brief.spans) == ["Keep a key.", "Read it back."]
    assert brief.declarations.module == "store"
    assert any(c.path == ("store", "DocStore", "put") for c in brief.declarations.callables)


def test_return_role_is_renamed_when_a_param_is_named_result():
    decl = read_declarations("store", "def f(result: int, result_: str) -> float:\n    return 0.0\n")
    assert roles_for(decl, ("store", "f")) == {"result": "int", "result_": "str", "result__": "float"}


def test_return_role_is_result_when_no_param_is_named_result():
    decl = read_declarations("store", "def f(x: int) -> float:\n    return 0.0\n")
    assert roles_for(decl, ("store", "f")) == {"x": "int", "result": "float"}


def test_a_parameter_records_its_kind_from_the_declaration():
    decl = read_declarations("m", "def f(a, /, b, *, c): ...\n")
    kinds = [param.kind for param in decl.callables[0].params]
    assert kinds == ["positional_only", "positional_or_keyword", "keyword_only"]


def test_a_callable_header_is_the_exact_def_text_with_an_ellipsis():
    source = (
        "from typing import List, Optional\n\n@deco\ndef keep(xs: List[int], n: int = 3, s: Optional[str] = None)"
        " -> Optional[int]:\n    return None\n\nclass K:\n    def get(self, key: str = 'a'): ...\n"
    )
    decl = read_declarations("m", source)
    headers = {c.path: c.header for c in decl.callables}
    assert headers[("m", "keep")] == "def keep(xs: List[int], n: int = 3, s: Optional[str] = None) -> Optional[int]: ..."
    assert headers[("m", "K", "get")] == "def get(self, key: str = 'a'): ..."
    assert headers[("m", "K")] is None


# Authored performance bounds: `# bound: <class>` directly above a def.

BOUNDED = """
# bound: linear
@staticmethod
@property
def total(xs: list) -> int: ...

class Store:
    def __init__(self) -> None: ...
    @staticmethod
    @property
    def size(self) -> int: ...
    def put(self, key: str) -> None: ...
"""


def test_a_bound_comment_above_a_def_or_its_decorators_declares_a_bound_for_that_callable():
    declared = read_declarations("m", BOUNDED)
    assert declared.bounds == (AuthoredBound(("m", "total"), "linear"),)
    assert [c.path for c in declared.callables] == [("m", "total"), ("m", "Store"), ("m", "Store", "size"), ("m", "Store", "put")]


def test_a_source_with_no_bound_comment_has_no_bounds():
    assert read_declarations("m", "def f(n: int) -> int: ...\n").bounds == ()


def test_the_growth_classes_are_detectives():
    from Detective import budget
    from uroboros import brief as brief_module

    assert brief_module.GROWTH_CLASSES == budget._CLASS_ORDER


def test_an_unknown_growth_class_is_refused_naming_the_line():
    with pytest.raises(ValueError, match=r"line 2: unknown growth class 'fast'"):
        read_declarations("m", "\n# bound: fast\ndef f(n: int) -> int: ...\n")
    with pytest.raises(ValueError, match="unknown growth class ''"):
        read_declarations("m", "# bound:\ndef f(n: int) -> int: ...\n")


def test_a_bound_comment_not_directly_above_a_declared_def_is_refused_naming_the_line():
    for source in ("# bound: linear\n\ndef f(n: int) -> int: ...\n",            # a blank line between
                   "def f(n: int) -> int: ...\n# bound: linear\n",                # nothing below
                   "# bound: linear\nx = 1\ndef f(n: int) -> int: ...\n",       # a statement between
                   "# bound: linear\ndef _f(n: int) -> int: ...\n",              # not a declared def
                   "# bound: linear\nclass C:\n    def __init__(self) -> None: ...\n"):  # a class, not a def
        with pytest.raises(ValueError, match=r"line [12]: a bound comment must be directly above a def"):
            read_declarations("m", source)


def test_two_stacked_bound_comments_for_one_def_are_refused_at_the_second():
    with pytest.raises(ValueError, match="line 2: a second bound for m.f"):
        read_declarations("m", "# bound: linear\n# bound: constant\ndef f(n: int) -> int: ...\n")


def test_a_bound_on_a_method_is_refused_naming_the_line_and_the_reason():
    source = "class Store:\n    def __init__(self) -> None: ...\n    # bound: linear\n    def put(self, key: str) -> None: ...\n"
    with pytest.raises(ValueError, match=r"line 3: a bound on a method cannot be measured yet: the budget instrument needs "
                                         "a constructed receiver"):
        read_declarations("m", source)


# Authored fences: `# fence: <family>` directly above a def or a method.

FENCED = """
# fence: rename
# bound: linear
# fence: extract_function
@staticmethod
def total(xs: list) -> int: ...

class Store:
    def __init__(self) -> None: ...
    # fence: memoize
    def size(self) -> int: ...
"""


def test_a_fence_comment_declares_a_fence_against_a_move_family_for_that_callable_and_stacks_with_a_bound():
    declared = read_declarations("m", FENCED)
    assert declared.fences == (
        (("m", "total"), "rename", "declarations line 2: # fence: rename"),
        (("m", "total"), "extract_function", "declarations line 4: # fence: extract_function"),
        (("m", "Store", "size"), "memoize", "declarations line 10: # fence: memoize"),
    )
    assert declared.bounds == (AuthoredBound(("m", "total"), "linear"),)


def test_the_fence_families_are_the_form_controllers():
    from uroboros import brief as brief_module
    from uroboros.form_controller import FAMILY_BANKS

    assert set(brief_module.FENCE_FAMILIES) == set(FAMILY_BANKS) and len(brief_module.FENCE_FAMILIES) == len(FAMILY_BANKS)


def test_a_misplaced_or_unknown_fence_is_refused_naming_the_line():
    with pytest.raises(ValueError, match=r"line 2: unknown move family 'tidy'"):
        read_declarations("m", "\n# fence: tidy\ndef f(n: int) -> int: ...\n")
    with pytest.raises(ValueError, match="line 1: a fence comment must be directly above a def"):
        read_declarations("m", "# fence: rename\n\ndef f(n: int) -> int: ...\n")
    with pytest.raises(ValueError, match="line 2: a second fence against rename for m.f"):
        read_declarations("m", "# fence: rename\n# fence: rename\ndef f(n: int) -> int: ...\n")


# 2C unit 1: the example blocks of a brief, and the prose spans cut around them.

def _kinds(block):
    return [line.kind for line in block.lines]


def test_a_block_is_a_prompt_and_its_expected_line_and_prose_after_a_blank_line_is_prose():
    text = "A.\n\n>>> f(1)\n2\n\nB.\n"
    blocks = cut_example_blocks(text)
    assert len(blocks) == 1
    assert blocks[0].id == "x1"
    assert _kinds(blocks[0]) == ["prompt", "expected"]
    assert [line.text for line in blocks[0].lines] == ["f(1)", "2"]
    assert _texts(read_brief(text, "m", "").spans) == ["A.", "B."]
    assert [span.id for span in read_brief(text, "m", "").spans] == ["s1", "s2"]


def test_a_continuation_line_after_a_prompt_is_part_of_the_block():
    text = ">>> s = S()\n... \n>>> s.get()\n1"
    blocks = cut_example_blocks(text)
    assert len(blocks) == 1
    assert _kinds(blocks[0]) == ["prompt", "continuation", "prompt", "expected"]
    assert blocks[0].lines[1].text == ""


def test_a_second_prompt_is_in_the_same_block():
    blocks = cut_example_blocks(">>> f(1)\n2\n>>> f(2)\n3")
    assert len(blocks) == 1
    assert _kinds(blocks[0]) == ["prompt", "expected", "prompt", "expected"]


def test_an_indented_prompt_has_its_text_after_the_prompt_and_the_block_starts_at_the_prompt():
    text = "  >>> f(1)\n  2"
    blocks = cut_example_blocks(text)
    assert len(blocks) == 1
    prompt = blocks[0].lines[0]
    assert prompt.text == "f(1)"
    assert prompt.start == text.index("f(1)")
    assert prompt.end == prompt.start + len("f(1)")
    assert blocks[0].start == text.index(">>>")
    assert blocks[0].end == len(text)


def test_a_prompt_with_no_space_after_the_marker_is_prose():
    text = ">>>f(1)"
    assert cut_example_blocks(text) == ()
    assert read_brief(text, "m", "").spans == cut_spans(text)


def test_an_expected_line_directly_after_a_block_is_part_of_it_and_no_blank_line_ends_it():
    text = "A.\n>>> f(1)\n2\nB."
    blocks = cut_example_blocks(text)
    assert len(blocks) == 1
    assert _kinds(blocks[0]) == ["prompt", "expected", "expected"]
    assert [line.text for line in blocks[0].lines] == ["f(1)", "2", "B."]
    assert _texts(cut_prose_spans(text, blocks)) == ["A."]


def test_a_brief_with_no_prompt_has_no_examples_and_its_spans_are_cut_spans():
    text = "First one. Second one.\n- a bullet\n\nLast line."
    brief = read_brief(text, "m", "")
    assert brief.examples == ()
    assert brief.spans == cut_spans(text)
    assert cut_prose_spans(text, ()) == cut_spans(text)


def test_every_span_text_is_the_brief_text_at_its_offsets_and_no_span_overlaps_a_block():
    texts = [
        "A.\n\n>>> f(1)\n2\n\nB.\n",
        ">>> s = S()\n... \n>>> s.get()\n1",
        "  >>> f(1)\n  2\nAfter the block.\n\nBefore? Yes.\n>>> g()\n3\nTail.",
        "A.\n>>> f(1)\n2\nB.",
    ]
    for text in texts:
        brief = read_brief(text, "m", "")
        for span in brief.spans:
            assert span.text == text[span.start:span.end]
            for block in brief.examples:
                assert span.end <= block.start or span.start >= block.end
        assert Brief("t", (), Declarations("m", ())).text == "t"


def test_line_of_is_the_one_based_line_number_of_an_offset():
    assert line_of("a\nb\nc", 4) == 3
    assert line_of("a\nb\nc", 0) == 1

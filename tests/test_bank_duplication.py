"""Tests for uroboros/bank_duplication.py: the duplication bank (L6, unit 4). Blocks are alpha-equivalent: locals renamed by
first occurrence, literals reduced to their sort. A block repeated at a non-overlapping place votes −1 with family
"deduplicate"; a block that only overlaps itself does not."""

import ast
from typing import cast

from uroboros import bank_duplication, codes
from uroboros.bank_duplication import block_key

MODULE = "pairs"
TWO_FUNCTIONS = (
    "def f(a, b):\n"
    "    total = a + b\n"
    "    return total * 2\n"
    "def g(x, y):\n"
    "    s = x + y\n"
    "    return s * 3\n"
)
FLOAT_TWIN = (
    "def f(a, b):\n"
    "    total = a + b\n"
    "    return total * 2\n"
    "def g(x, y):\n"
    "    s = x + y\n"
    "    return s * 2.5\n"
)
OPERATOR_CHANGED = (
    "def f(a, b):\n"
    "    total = a + b\n"
    "    return total * 2\n"
    "def g(x, y):\n"
    "    s = x - y\n"
    "    return s * 2\n"
)
REPEATED_IN_ONE = (
    "def k(a):\n"
    "    x = a + 1\n"
    "    y = x * 2\n"
    "    x = a + 1\n"
    "    y = x * 2\n"
    "    return y\n"
)
OVERLAPPING_ONLY = (
    "def h():\n"
    "    x = 1\n"
    "    x = 1\n"
    "    x = 1\n"
)


def _votes_by_region(source):
    return {vote.region: vote for vote in bank_duplication.votes(source, MODULE)}


def test_a_block_with_renamed_locals_and_the_same_literal_sort_is_a_duplicate_across_regions():
    votes = _votes_by_region(TWO_FUNCTIONS)
    assert votes[(MODULE, "f")].code == "-1"
    assert votes[(MODULE, "f")].family == "deduplicate"
    assert votes[(MODULE, "g")].code == "-1"
    assert "pairs.f lines 2–3 repeats pairs.g lines 5–6" in votes[(MODULE, "f")].detail


def test_a_literal_is_reduced_to_its_sort_so_an_int_and_an_int_match():
    assert _votes_by_region(TWO_FUNCTIONS)[(MODULE, "g")].code == "-1"


def test_a_literal_of_another_sort_does_not_match():
    votes = _votes_by_region(FLOAT_TWIN)
    assert votes[(MODULE, "f")].code == "+1"
    assert votes[(MODULE, "g")].code == "+1"


def test_a_changed_operator_is_not_a_duplicate():
    votes = _votes_by_region(OPERATOR_CHANGED)
    assert votes[(MODULE, "f")].code == "+1"


def test_a_block_repeated_at_a_non_overlapping_place_in_the_same_region_votes_minus_one():
    vote = _votes_by_region(REPEATED_IN_ONE)[(MODULE, "k")]
    assert vote.code == "-1"
    assert vote.family == "deduplicate"
    assert "pairs.k lines 2–3 repeats pairs.k lines 4–5" in vote.detail


def test_blocks_that_only_overlap_each_other_are_not_repeats():
    vote = _votes_by_region(OVERLAPPING_ONLY)[(MODULE, "h")]
    assert vote.code == "+1"
    assert vote.family is None


def test_the_key_renames_locals_by_first_occurrence_so_the_names_do_not_matter():
    first = ast.parse("x = a + 1\ny = x * 2").body
    second = ast.parse("p = q + 1\nr = p * 2").body
    names_first = frozenset({"x", "a", "y"})
    names_second = frozenset({"p", "q", "r"})
    assert block_key(first, names_first) == block_key(second, names_second)


def test_a_name_outside_the_region_is_kept_so_a_different_global_is_not_a_duplicate():
    with_len = ast.parse("y = len(a)\nz = y").body
    with_str = ast.parse("y = str(a)\nz = y").body
    names = frozenset({"y", "z", "a"})
    assert block_key(with_len, names) != block_key(with_str, names)


def test_every_vote_code_is_in_the_taste_bank_table():
    for vote in bank_duplication.votes(TWO_FUNCTIONS, MODULE):
        assert codes.is_code("taste_bank", vote.code)


def test_a_region_with_no_block_of_two_statements_is_read_clean():
    vote = _votes_by_region("def one(a):\n    return a\n")[(MODULE, "one")]
    assert vote.code == "+1"


def test_blocks_are_capped_at_detectives_width_bound_of_nineteen_statements():
    body = "".join(f"    v{i} = {i} + a\n" for i in range(30))
    source = f"def wide(a):\n{body}    return a\n"
    node = cast(ast.FunctionDef, ast.parse(source).body[0])
    widths = [len(place.statements) for _key, place in bank_duplication._blocks(("m", "wide"), node, frozenset({"a"}))]
    assert max(widths) == 19
    assert min(widths) == 2


def test_a_lambda_parameter_is_renamed_so_the_same_lambda_under_another_name_matches():
    first = ast.parse("f = lambda a: a + 1\nq = f").body
    second = ast.parse("f = lambda b: b + 1\nq = f").body
    names = frozenset({"f", "q"})
    assert block_key(first, names) == block_key(second, names)


def test_an_except_name_is_renamed_so_the_same_handler_under_another_name_matches():
    first = ast.parse("try:\n    x = 1\nexcept ValueError as e:\n    y = e\n").body
    second = ast.parse("try:\n    x = 1\nexcept ValueError as err:\n    y = err\n").body
    names = frozenset({"x", "y"})
    assert block_key(first, names) == block_key(second, names)

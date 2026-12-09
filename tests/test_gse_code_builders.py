"""Tests for the pure builders by slots and the analysis of a text (docs/BUILD_SPEC.md, Phase 2L, unit 6): one construction of each outcome's
term, shared by the token reader and the neighborhood; no behaviour change."""

import pytest
import state_fixtures as f
from gse_code_fixtures import fixture_lexicon_third
from uroboros import gse_code, gse_code_state as gs
from uroboros.abstract_value import StateRole
from uroboros.gse_code_claims import claims
from uroboros.gse_code_complement import resolve
from uroboros.gse_code_operators import build_compare, build_raise, build_return
from uroboros.gse_code_tokens import frame_for, tokenize
from uroboros.terms import AtEvent, Lit, Op, Role
from uroboros.values import Raised

LEXICON = fixture_lexicon_third()
THIRD = ("first", "third")
MAP = StateRole("quantities", "map", ("str", "int"))
SEQ = StateRole("log", "sequence", ("str",))
SET = StateRole("seen", "set", ("str",))
COUNT = StateRole("total", "counter", ())
NAME, AMOUNT = Role("name", "str"), Role("amount", "int")


def _b(role):
    return AtEvent(role.name, "before")


def _a(role):
    return AtEvent(role.name, "after")


def _eq(left, right):
    return Op("eq", (left, right))


def test_build_store_map():
    assert gs.build_store_map(MAP, NAME, AMOUNT) == _eq(_a(MAP), Op("put", (_b(MAP), NAME, AMOUNT)))


def test_the_other_state_builders():
    assert gs.build_store_sequence(SEQ, NAME) == _eq(_a(SEQ), Op("append", (_b(SEQ), NAME)))
    assert gs.build_remove_map_set(MAP, NAME) == _eq(_a(MAP), Op("delete", (_b(MAP), NAME)))
    assert gs.build_remove_sequence(SEQ) == _eq(_a(SEQ), Op("tail", (_b(SEQ),)))
    assert gs.build_adjoin(SET, NAME) == _eq(_a(SET), Op("adjoin", (_b(SET), NAME)))
    assert gs.build_increment(COUNT, AMOUNT) == _eq(_a(COUNT), Op("add", (_b(COUNT), AMOUNT)))
    assert gs.build_keep(MAP) == _eq(_a(MAP), _b(MAP))


@pytest.mark.parametrize("role,empty", [(MAP, {}), (SET, set()), (SEQ, []), (COUNT, 0)])
def test_build_start_is_the_empty_value_of_the_sort(role, empty):
    assert gs.build_start(role) == _eq(_a(role), Lit(empty))


def test_the_operator_builders():
    result = Role("result", "int")
    assert build_return(result, Lit(1)) == _eq(result, Lit(1))
    assert build_raise(result, "ValueError") == _eq(result, Lit(Raised("ValueError")))
    assert build_compare(Role("n", "int"), Lit(0), "ge") == Op("ge", (Role("n", "int"), Lit(0)))


def test_build_compare_refuses_a_name_outside_the_comparisons():
    with pytest.raises(ValueError):
        build_compare(Role("n", "int"), Lit(0), "zz")


def _frame(path=f.STORE + ("put",)):
    return frame_for(f.store_brief(), path, THIRD)


def test_analyse_gives_the_claims_of_the_text():
    text = "put stores the value under the item key."
    frame = _frame()
    found = gse_code.analyse(text, frame, LEXICON)
    tokens = tokenize(text, frame)
    assert found.tokens == tokens
    assert found.claims == resolve(claims(found.trees, tokens, frame), found.trees, frame)
    assert any(claim.commitment == "unresolved" for claim in found.claims)
    assert len(found.sentences) == len(found.trees)


def test_read_is_as_before_and_builds_through_the_builder():
    frame = _frame()
    refused = gse_code.read("put stores the value under the item key.", frame, LEXICON, span=(0, 40), id_prefix="s")
    assert refused.code == "refused"
    text = "put stores the value under the key."
    read = gse_code.read(text, frame, LEXICON, span=(0, len(text)), id_prefix="s")
    assert read.code == "read"
    assert read.obligations[0].body == gs.build_store_map(f.store_brief().abstract[0].roles[0], f.KEY, f.VALUE)

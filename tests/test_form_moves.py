"""Tests for uroboros/form_moves.py: the candidate moves (L6, unit 2). Only a constructive verdict is listed; each family
names its mechanism and gate; a family with no mechanism is refused."""

import pytest
from Detective.templates import TEMPLATE_GRAMMAR

from uroboros.form_controller import FAMILY_BANKS, Verdict, verdicts
from uroboros.detective_banks import Vote
from uroboros.form_moves import (
    BEHAVIOUR_GATE,
    DECOMPOSE_GATE,
    DETECTIVE_TRANSFORM,
    LINTER_FIX,
    REQUEST_GATE,
    WRITER_REQUEST,
    moves,
)

REGION = ("m", "f")


def constructive(family, region=REGION):
    return Verdict(region, family, "constructive", ("bank",), (), f"detail for {family}")


def only(found):
    (move,) = found
    return move


def test_an_extract_function_move_is_the_detective_transform_gated_by_decompose():
    move = only(moves((constructive("extract_function"),)))
    assert (move.mechanism, move.gate) == (DETECTIVE_TRANSFORM, DECOMPOSE_GATE)
    assert move.gate == "Detective decompose --apply (its preservation proof)"


def test_a_deduplicate_and_a_relocate_move_are_writer_requests_gated_by_receipt_and_verify_rewrite():
    for family in ("deduplicate", "relocate"):
        move = only(moves((constructive(family),)))
        assert (move.mechanism, move.gate) == (WRITER_REQUEST, REQUEST_GATE)
    assert REQUEST_GATE == "Detective receipt + verify-rewrite"


def test_each_template_transform_is_a_writer_request_with_its_grammar_gate():
    for template, (transform, gate) in TEMPLATE_GRAMMAR.items():
        move = only(moves((constructive(transform),)))
        assert move.mechanism == WRITER_REQUEST
        assert move.gate == f"Detective {gate}"
        assert move.gate == "Detective receipt + verify-rewrite + paired budget"


def test_a_fixable_lint_finding_is_a_linter_fix_and_an_unfixable_one_is_a_writer_request():
    fixable = moves((constructive("lint_fix"),), frozenset({REGION}))
    assert (only(fixable).mechanism, only(fixable).gate) == (LINTER_FIX, BEHAVIOUR_GATE)
    unfixable = moves((constructive("lint_fix"),))
    assert (only(unfixable).mechanism, only(unfixable).gate) == (WRITER_REQUEST, BEHAVIOUR_GATE)


def test_a_rename_move_is_a_writer_request_gated_on_unchanged_behaviour():
    move = only(moves((constructive("rename"),)))
    assert (move.mechanism, move.gate) == (WRITER_REQUEST, BEHAVIOUR_GATE)
    assert BEHAVIOUR_GATE == "behaviour unchanged: the observer's tests and Detective's standing"


def test_only_constructive_verdicts_become_moves():
    found = (
        Verdict(REGION, "extract_function", "ambiguous", ("complexity",), (), "one smell"),
        Verdict(REGION, "rename", "destructive", (), ("warrant",), "fenced"),
        Verdict(REGION, None, "silent", (), (), "clean"),
        constructive("deduplicate"),
    )
    assert [move.family for move in moves(found)] == ["deduplicate"]


def test_a_move_carries_its_region_and_the_verdicts_detail():
    move = only(moves((constructive("relocate"),)))
    assert (move.region, move.detail) == (REGION, "detail for relocate")


def test_every_family_in_the_bank_mapping_has_a_mechanism():
    for family in FAMILY_BANKS:
        assert len(moves((constructive(family),), frozenset({REGION}))) == 1


def test_a_family_with_no_mechanism_is_refused_whatever_its_code():
    with pytest.raises(ValueError, match="no move mechanism for family 'unmapped'"):
        moves((Verdict(REGION, "unmapped", "destructive", (), ("w",), "d"),))


def test_a_family_with_no_mechanism_is_refused_for_a_constructive_verdict():
    with pytest.raises(ValueError, match="no move mechanism for family 'unmapped'"):
        moves((constructive("unmapped"),))


def test_moves_from_real_votes_name_the_extract_function_move():
    smells = (
        Vote("complexity", REGION, "-1", "extract_function", "raw", "detail"),
        Vote("cohesion", REGION, "-1", "extract_function", "raw", "detail"),
    )
    move = only(moves(verdicts(smells)))
    assert (move.family, move.mechanism) == ("extract_function", DETECTIVE_TRANSFORM)


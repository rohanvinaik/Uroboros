"""Tests for uroboros/reading_neighborhood.py: the sites of a span and the neighborhood of each (docs/BUILD_SPEC.md, Phase 2L,
unit 7). The sentences are read with the real reader, the seed lexicon and all three registers; the frames are the class Pantry
and the function band of the unit's text, Ledger, and the two-role class Shelf for the KEEP rows. The expected counts are derived
from the rules by hand (the seeds' product); the ring's extra candidates are asserted by property (each differs from every seed
in its key, is a proposed obligation, and vanishes with the ring_families left empty), and their total is pinned (see the unit's
not_as_written note: the stated rules give counts other than the first draft's)."""

import dataclasses

import pytest
from operator_fixtures import history_obligation

from uroboros import gse_code, operators, rivals
from uroboros.brief import Span, read_brief
from uroboros.gse_code_lexicon import seed
from uroboros.gse_code_tokens import frame_for, tokenize
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.proposal_expr import render_term
from uroboros.reading_coordinates import features_of
from uroboros.reading_neighborhood import (
    CONNECTIVE_LABELS,
    OUTCOME_LABELS,
    RING_FAMILIES,
    SIGNS_GENERATED,
    Neighborhood,
    Site,
    neighborhood,
    resolve_obligation,
    sites,
)
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role

PANTRY = '''
class Pantry:
    quantities: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...


def band(n: int, cap: int) -> int:
    ...


def f(x: int, y: int) -> int:
    ...
'''
LEDGER = '''
class Ledger:
    entries: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, label: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...
'''
SHELF = '''
class Shelf:
    stock: dict[str, int]
    tags: set[str]

    def __init__(self) -> None:
        ...

    def count(self, name: str) -> int:
        ...
'''
REGISTERS = ("first", "second", "third")
LEXICON = seed()
CEILING = 100000
P1 = "add stores the amount under the item name."
L1 = "add stores the amount under the item key."
C1 = "count returns the amount stored under the name."
S1 = "Ledger starts empty."
T1 = "Pantry starts totally empty."
B1 = "band returns 0 when n is nearly at least cap."
B2 = "band returns 0 when n is nearly large."
B3 = "band returns the mystery when n is at least cap."
B4 = "band quietly returns 0 when n is at least cap."

N = Role("n", "int")
CAP = Role("cap", "int")
NAME = Role("name", "str")
AMOUNT = Role("amount", "int")
RESULT = Role("result", "int")
TRUE = Lit(True)


def _frame(text, source):
    brief = read_brief(text, "m", source)
    return brief, brief.spans[0]


def _sites(text, source=PANTRY):
    brief, span = _frame(text, source)
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    return brief, span, sites(brief, span, reading, LEXICON, REGISTERS)


def _hood(text, source=PANTRY, ceiling=CEILING, ring_families=RING_FAMILIES, index=0):
    brief, span, found = _sites(text, source)
    return brief, span, found[index], neighborhood(found[index], brief, LEXICON, ceiling, ring_families)


def _generated(hood: Neighborhood):
    return [c for c in hood.candidates if "generated" in c.origins and c.obligation is not None]


def _ring_only(hood: Neighborhood):
    return [c for c in hood.candidates if c.origins == frozenset({"ring"})]


def _ob(candidate) -> Obligation:
    """The candidate's obligation, which the row asserts is one."""
    assert isinstance(candidate.obligation, Obligation)
    return candidate.obligation


def _eq(role, term):
    return Op("eq", (AtEvent(role, "after"), term))


def _put(role, key, value):
    return _eq(role, Op("put", (AtEvent(role, "before"), key, value)))


def _tokens(site, start, end):
    return [t.text for t in site.tokens[start:end]]


# Constants.

def test_constants():
    assert OUTCOME_LABELS == ("RETURN", "RAISE", "STORE", "REMOVE", "ADJOIN", "INCREMENT", "START", "KEEP")
    assert RING_FAMILIES == ("Binding and reference",)
    assert SIGNS_GENERATED == ("required", "forbidden", "permitted")
    assert CONNECTIVE_LABELS == ("AND", "OR")


# sites.

def test_sites_p1_one_open_site_at_the_store_anchor():
    _brief, _span, found = _sites(P1)
    assert len(found) == 1
    site = found[0]
    assert (site.id, site.span_id, site.label, site.reading, site.detail, site.condition) == ("s1.k1", "s1", "STORE", None, "", None)
    assert site.scope == Scope(Unit("method", ("m", "Pantry", "add")))
    assert site.role is None and site.frame is not None


def test_sites_c1_ledger_is_one_read_site_holding_the_reading():
    _brief, _span, found = _sites(C1, LEDGER)
    assert len(found) == 1
    assert found[0].id == "s1.k1"
    reading = found[0].reading
    assert isinstance(reading, Obligation)
    assert reading.body == Op("eq", (RESULT, Op("getitem", (AtEvent("entries", "before"), NAME))))
    assert found[0].scope == reading.scope


def test_sites_s1_read_site_holds_the_constructor_obligation():
    _brief, _span, found = _sites(S1, LEDGER)
    assert len(found) == 1
    reading = found[0].reading
    assert isinstance(reading, Obligation)
    assert reading.scope == Scope(Unit("method", ("m", "Ledger", "__init__")))
    assert reading.body == _eq("entries", Lit({}))


def test_sites_without_an_outcome_anchor_is_one_site_over_the_sentence():
    _brief, _span, found = _sites("Overview of the pantry.")
    assert len(found) == 1
    site = found[0]
    assert (site.label, site.detail, site.reading, site.condition) == (None, "no_anchor", None, None)
    assert site.window == (0, len(site.tokens))


def test_sites_b1_condition_is_the_tokens_after_when():
    _brief, _span, found = _sites(B1)
    assert len(found) == 1
    site = found[0]
    assert site.label == "RETURN"
    assert site.condition is not None
    assert _tokens(site, *site.condition) == ["n", "is", "nearly", "at", "least", "cap"]


def test_sites_two_anchors_have_windows_that_do_not_overlap():
    _brief, _span, found = _sites("add stores X and remove deletes Y.")
    assert [site.id for site in found] == ["s1.k1", "s1.k2"]
    assert [site.label for site in found] == ["STORE", "REMOVE"]
    assert found[0].window[1] <= found[1].window[0]


def test_sites_t1_one_start_site_per_state_role_in_the_constructor():
    _brief, _span, found = _sites(T1)
    assert len(found) == 1
    site = found[0]
    assert site.label == "START"
    assert site.role is not None and site.role.name == "quantities"
    assert site.scope == Scope(Unit("method", ("m", "Pantry", "__init__")))


def _keep_anchor(site):
    """The test finds the KEEP anchor itself: the lexicon's three-token entry at token 1 (does not change)."""
    words = tuple(str(t.value) if t.kind == "WORD" else f"<{t.kind}>" for t in site.tokens)
    found = LEXICON.lookup(words, 1, REGISTERS)
    assert found is not None
    entry, count = found
    assert entry.operator is not None and entry.operator.label == "KEEP"
    assert count == 3


@pytest.mark.parametrize(
    "text, roles",
    [
        ("count does not change stock stuff.", ["stock"]),
        ("count does not change anything stuff.", ["stock", "tags"]),
        ("count does not change stuff.", [None]),
    ],
)
def test_sites_keep_one_site_per_named_role_per_role_for_everything_or_one_without(text, roles):
    _brief, _span, found = _sites(text, SHELF)
    _keep_anchor(found[0])
    assert [site.label for site in found] == ["KEEP"] * len(roles)
    assert [site.role.name if site.role else None for site in found] == roles
    assert all(site.scope == Scope(Unit("method", ("m", "Shelf", "count"))) for site in found)


def test_sites_with_no_callable_is_one_site_whose_scope_is_none():
    brief = read_brief("Overview of the thing.", "m", "")
    span = brief.spans[0]
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    found = sites(brief, span, reading, LEXICON, REGISTERS)
    assert len(found) == 1
    assert (found[0].scope, found[0].frame, found[0].detail, found[0].id) == (None, None, "no_callable", "s1.k1")
    assert neighborhood(found[0], brief, LEXICON, CEILING).candidates[0].obligation is None
    assert len(neighborhood(found[0], brief, LEXICON, CEILING).candidates) == 1


def test_sites_non_bearing_entry_is_a_site_with_its_why():
    brief, span = _frame("Pantry holds quantities under names.", PANTRY)
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    assert reading.code == "non_bearing"
    found = sites(brief, span, reading, LEXICON, REGISTERS)
    assert [site.detail for site in found] == ["non_bearing: declared"]
    assert found[0].reading is None
    hood = neighborhood(found[0], brief, LEXICON, CEILING)
    assert len(hood.candidates) == 1 and hood.detail == "non_bearing: declared"


def test_sites_a_resolved_sentence_of_a_refused_span_is_a_read_site_and_the_open_one_an_anchored_site():
    text = "count returns the mystery. count returns the amount stored under the name."
    brief = read_brief(text, "m", PANTRY)
    span = Span("s1", 0, len(text), text)
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    assert reading.code == "refused"
    found = sites(brief, span, reading, LEXICON, REGISTERS)
    assert [site.id for site in found] == ["s1.k1", "s1.k2"]
    assert found[0].reading is None and found[0].label == "RETURN"
    assert isinstance(found[1].reading, Obligation) and found[1].reading.id == "s1.1"


def test_sites_text_order_ids_numbered_over_the_whole_span():
    _brief, _span, found = _sites("add stores X and remove deletes Y.")
    assert [site.window[0] for site in found] == sorted(site.window[0] for site in found)


# neighborhood: the fills of an unread outcome.

def test_neighborhood_p1_derived_product_of_fills_applicabilities_and_signs():
    # 4 fills of the key and value over name and amount; the window holds `under` (a COMPARE), so the applicabilities are
    # Lit(True) and in/not_in of each input role over before.quantities (no two inputs share a sort, no literal): 5;
    # 4 * 5 * 3 signs + NONE = 61 (the first draft's 13 forgot that `under` bears a condition).
    brief, span, _site, hood = _hood(P1)
    assert len(hood.candidates) == 61 and not hood.bounded and hood.detail == ""
    assert len(_generated(hood)) == 4 * 5 * 3
    assert _ring_only(hood) == []
    key = "required|True|" + render_term(_put("quantities", NAME, AMOUNT))
    chosen = [c for c in hood.candidates if c.key == key]
    assert len(chosen) == 1 and chosen[0].origins == frozenset({"generated"})
    applicabilities = {_ob(c).applicability for c in hood.candidates if c.obligation is not None}
    assert applicabilities == {TRUE} | {Op(name, (key_role, AtEvent("quantities", "before")))
                                        for key_role in (NAME, AMOUNT) for name in ("in", "not_in")}


def test_neighborhood_p1_ids_follow_key_order_and_every_candidate_is_proposed_in_the_span():
    brief, span, _site, hood = _hood(P1)
    first, rest = hood.candidates[0], hood.candidates[1:]
    assert first.id == "s1.k1.c0" and first.obligation is None and first.key == "" and first.size == 0
    assert [c.key for c in rest] == sorted(c.key for c in rest)
    assert [c.id for c in rest] == [f"s1.k1.c{j}" for j in range(1, len(rest) + 1)]
    for c in rest:
        assert _ob(c).status == "proposed" and _ob(c).provenance == Provenance("brief", (0, len(P1)))
        assert _ob(c).id == c.id
    assert {_ob(c).sign for c in rest} == set(SIGNS_GENERATED)


def test_neighborhood_p1_ceiling_five_keeps_none_and_four_in_key_order():
    _brief, _span, _site, full = _hood(P1)
    _brief, _span, _site, hood = _hood(P1, ceiling=5)
    assert hood.bounded and hood.detail == "cut at 5" and len(hood.candidates) == 5
    assert [c.key for c in hood.candidates] == [c.key for c in full.candidates[:5]]


def test_neighborhood_l1_ledger_derived_seeds_and_the_ring():
    # 9 fills (key and value over name, label, amount); applicabilities: Lit(True), the six comparisons of the str pair
    # (name, label) and (label, name) = 12, and in/not_in of the three inputs over before.entries = 6: 19; 9 * 19 * 3 = 513.
    brief, span, _site, hood = _hood(L1, LEDGER)
    assert len(_generated(hood)) == 9 * 19 * 3 == 513
    assert len(hood.candidates) == 1 + 513 + 324
    seed_keys = {c.key for c in _generated(hood)}
    ring = _ring_only(hood)
    assert len(ring) == 324 and not any(c.key in seed_keys for c in ring)
    for key_role in (NAME, Role("label", "str")):
        key = "required|True|" + render_term(_put("entries", key_role, AMOUNT))
        assert [c.origins for c in hood.candidates if c.key == key] == [frozenset({"generated", "ring"})]


def test_neighborhood_the_ring_is_the_only_source_of_extras():
    brief, span, found = _sites(L1, LEDGER)
    with_ring = neighborhood(found[0], brief, LEXICON, CEILING)
    without = neighborhood(found[0], brief, LEXICON, CEILING, ring_families=())
    assert len(without.candidates) == 1 + 513
    assert {c.key for c in without.candidates} <= {c.key for c in with_ring.candidates}
    assert all(c.origins == frozenset({"generated"}) for c in without.candidates[1:])


def test_neighborhood_b1_outcome_read_by_the_parser_and_25_applicabilities_in_three_signs():
    brief, span, site, hood = _hood(B1)
    generated = _generated(hood)
    assert len(generated) == 25 * 3 == 75
    assert {_ob(c).body for c in generated} == {Op("eq", (RESULT, Lit(0)))}
    pairs = [(N, CAP), (CAP, N), (N, Lit(0)), (CAP, Lit(0))]
    expected = {TRUE} | {Op(name, pair) for name in ("lt", "le", "gt", "ge", "eq", "ne") for pair in pairs}
    assert {_ob(c).applicability for c in generated} == expected and len(expected) == 25
    assert len(hood.candidates) == 1 + 75 + 300 and len(_ring_only(hood)) == 300
    assert {_ob(c).sign for c in generated} == set(SIGNS_GENERATED)


def test_neighborhood_b2_has_the_same_seeds_as_b1():
    _b, _s, _site, b1 = _hood(B1)
    _b, _s, _site, b2 = _hood(B2)
    assert {c.key for c in _generated(b2)} == {c.key for c in _generated(b1)}
    assert len(_generated(b2)) == 75 and len(b2.candidates) == 376


def test_neighborhood_b4_both_clauses_read_gives_one_seed_per_sign():
    brief, span, site, hood = _hood(B4)
    generated = _generated(hood)
    assert len(generated) == 3
    assert {(_ob(c).body, _ob(c).applicability) for c in generated} == {
        (Op("eq", (RESULT, Lit(0))), Op("ge", (N, CAP)))}
    assert len(hood.candidates) == 1 + 3 + 21 and len(_ring_only(hood)) == 21


def test_neighborhood_b3_unread_outcome_is_seeded_over_the_leaves_under_the_read_condition():
    brief, span, site, hood = _hood(B3)
    generated = _generated(hood)
    assert len(generated) == 6
    assert {_ob(c).body for c in generated} == {Op("eq", (RESULT, N)), Op("eq", (RESULT, CAP))}
    assert {_ob(c).applicability for c in generated} == {Op("ge", (N, CAP))}
    assert len(hood.candidates) == 1 + 6 + 45


@pytest.mark.parametrize("text", [B1, B2, B3, B4, P1])
def test_neighborhood_every_ring_only_candidate_is_a_proposed_obligation_not_among_the_seeds(text):
    source = PANTRY
    brief, span, site, hood = _hood(text, source)
    seeds = {c.key for c in _generated(hood)}
    ring = _ring_only(hood)
    assert all(c.key not in seeds and _ob(c).status == "proposed" for c in ring)
    assert all(_ob(c).scope == site.scope for c in ring)


def test_neighborhood_t1_none_and_the_empty_start_in_three_signs():
    brief, span, site, hood = _hood(T1)
    assert len(hood.candidates) == 4
    assert {_ob(c).body for c in hood.candidates[1:]} == {_eq("quantities", Lit({}))}
    assert {_ob(c).sign for c in hood.candidates[1:]} == set(SIGNS_GENERATED)
    assert all(_ob(c).applicability == TRUE for c in hood.candidates[1:])
    assert all(_ob(c).scope == site.scope for c in hood.candidates[1:])


def test_neighborhood_return_with_an_add_in_the_window_has_the_arithmetic_seeds():
    brief, span, site, hood = _hood("f returns mystery x plus y.")
    assert site.label == "RETURN"
    result = Role("result", "int")
    x, y = Role("x", "int"), Role("y", "int")
    bodies = {_ob(c).body for c in _generated(hood)}
    assert Op("eq", (result, Op("add", (x, y)))) in bodies
    assert Op("eq", (result, Op("add", (y, x)))) in bodies
    assert Op("eq", (result, x)) in bodies
    assert not any(isinstance(b, Op) and b.args[1] == Op("sub", (x, y)) for b in bodies)
    assert not any(isinstance(b, Op) and isinstance(b.args[1], Op) and b.args[1].name in ("sub", "mul", "truediv") for b in bodies)


def test_neighborhood_no_anchor_is_none_alone():
    _brief, _span, _site, hood = _hood("Overview of the pantry.")
    assert len(hood.candidates) == 1 and hood.candidates[0].obligation is None and hood.detail == "no_anchor"
    assert not hood.bounded


def test_neighborhood_a_raise_with_no_exception_token_is_none_alone():
    brief, span, site, hood = _hood("band raises when n is at least cap.")
    assert site.label == "RAISE"
    assert len(hood.candidates) == 1 and hood.detail == "no_exception"


@pytest.mark.parametrize("text, source", [("band stores X.", PANTRY), ("add starts empty.", PANTRY)])
def test_neighborhood_an_outcome_the_frame_cannot_take_is_none_alone(text, source):
    _brief, _span, _site, hood = _hood(text, source)
    assert len(hood.candidates) == 1 and hood.detail == "no_outcome"


def test_neighborhood_keep_with_no_role_named_has_each_role_as_a_peer():
    brief, span, site, hood = _hood("count does not change stuff.", SHELF)
    assert site.role is None
    bodies = {_ob(c).body for c in hood.candidates[1:]}
    assert bodies == {Op("eq", (AtEvent("stock", "after"), AtEvent("stock", "before"))),
                      Op("eq", (AtEvent("tags", "after"), AtEvent("tags", "before")))}
    assert len(hood.candidates) == 1 + 2 * 3


def _applicabilities(hood):
    return {_ob(c).applicability for c in hood.candidates if c.obligation is not None}


def test_neighborhood_an_unread_condition_over_a_map_role_adds_membership_and_no_connective():
    brief, span, site, hood = _hood("add stores the amount when name is nearly kept.")
    assert site.condition is not None
    found = _applicabilities(hood)
    members = AtEvent("quantities", "before")
    for key in (NAME, AMOUNT):
        assert Op("in", (key, members)) in found and Op("not_in", (key, members)) in found
    assert not any(isinstance(a, Op) and a.name in ("and", "or") for a in found)


def _comparison_singles(brief, site):
    """The single comparisons of the site, as the rule's list: lt..ne over the input roles and the window's literals."""
    found = _applicabilities(neighborhood(site, brief, LEXICON, CEILING, ()))
    return [a for a in found if isinstance(a, Op) and a.name in ("lt", "le", "gt", "ge", "eq", "ne")]


def test_neighborhood_a_connective_in_the_clause_pairs_only_single_comparisons():
    # sites() ends an unread clause before its AND, so the clause that holds the AND is built directly, as the rule reads it
    for word, other in (("and", "or"), ("or", "and")):
        text = f"band returns n when n is nearly big {word} cap is nearly small."
        brief, span, found = _sites(text)
        tokens = found[0].tokens
        wide = dataclasses.replace(found[0], window=(0, len(tokens) - 1), condition=(4, len(tokens) - 1))
        singles = _comparison_singles(brief, wide)
        assert singles
        pairs = {Op(word, (left, right)) for left in singles for right in singles if left != right}
        found_terms = _applicabilities(neighborhood(wide, brief, LEXICON, CEILING, ()))
        joined = {a for a in found_terms if isinstance(a, Op) and a.name == word}
        assert joined == pairs
        assert not any(isinstance(a, Op) and a.name == other for a in found_terms)


def test_neighborhood_a_connective_does_not_pair_the_memberships():
    brief, span, found = _sites("add stores the amount when name is nearly kept and amount is nearly big.")
    tokens = found[0].tokens
    wide = dataclasses.replace(found[0], window=(0, len(tokens) - 1), condition=(4, len(tokens) - 1))
    members = AtEvent("quantities", "before")
    found_terms = _applicabilities(neighborhood(wide, brief, LEXICON, CEILING, ()))
    assert Op("in", (NAME, members)) in found_terms
    assert not any(isinstance(a, Op) and a.name in ("and", "or") for a in found_terms)


def test_neighborhood_a_site_with_a_reading_is_the_reading_its_ring_and_none():
    brief, span, site, hood = _hood("band returns n.")
    assert isinstance(site.reading, Obligation)
    assert hood.candidates[0].obligation is None
    reading = [c for c in hood.candidates if "read" in c.origins]
    assert len(reading) == 1 and reading[0].origins == frozenset({"read"})
    rest = [c for c in hood.candidates[1:] if "read" not in c.origins]
    assert len(rest) >= 3 and all(c.origins == frozenset({"ring"}) for c in rest)
    reference = features_of(site.reading, brief)
    assert all(features_of(c.obligation, brief) != reference for c in rest)
    assert len(hood.candidates) == 1 + 1 + len(rest)


def test_neighborhood_a_ring_rival_equal_to_its_seed_in_every_coordinate_is_dropped_and_counted(monkeypatch):
    brief, span, site, _hood_ = _hood("band returns n.")
    real = rivals.generate

    def generate(obligations, brief_):
        out = list(real(obligations, brief_))
        base = obligations[0]
        twin = dataclasses.replace(base, id=base.id + "~twin")
        rival = operators.Rival("x", "swap_operands", "Binding and reference", base.id, "body", twin, (), "twin")
        return tuple(out) + (operators.Generated("generated", "swap_operands", base.id, rival, ""),)

    monkeypatch.setattr(rivals, "generate", generate)
    hood = neighborhood(site, brief, LEXICON, CEILING)
    assert hood.detail == "not_a_reading: 1"
    assert len({c.key for c in hood.candidates}) == len(hood.candidates)


def test_neighborhood_ring_families_are_named_by_the_caller():
    brief, span, found = _sites("band returns n.")
    plain = neighborhood(found[0], brief, LEXICON, CEILING, ring_families=())
    assert [c.origins for c in plain.candidates[1:]] == [frozenset({"read"})]


def test_neighborhood_run_twice_is_equal():
    brief, span, found = _sites(B1)
    assert neighborhood(found[0], brief, LEXICON, CEILING) == neighborhood(found[0], brief, LEXICON, CEILING)
    assert _sites(B1)[2] == _sites(B1)[2]


def test_neighborhood_a_site_whose_span_is_not_in_the_brief_is_a_value_error():
    brief, span, found = _sites(P1)
    with pytest.raises(ValueError):
        neighborhood(dataclasses.replace(found[0], span_id="s9"), brief, LEXICON, CEILING)


# resolve_obligation.

def test_resolve_obligation_known_has_the_id_the_status_and_the_span():
    brief, span, site, hood = _hood(P1, ceiling=5)
    resolved = resolve_obligation(hood.candidates[1], "known", "s1.1", span)
    assert (resolved.id, resolved.status, resolved.provenance) == ("s1.1", "known", Provenance("brief", (span.start, span.end)))
    assert isinstance(resolved, Obligation) and resolved.body == _ob(hood.candidates[1]).body
    proposed = resolve_obligation(hood.candidates[1], "proposed", "s1.2", span)
    assert proposed.status == "proposed"


def test_resolve_obligation_refuses_interpolated_and_none():
    brief, span, site, hood = _hood(P1, ceiling=5)
    with pytest.raises(ValueError):
        resolve_obligation(hood.candidates[1], "interpolated", "s1.1", span)
    with pytest.raises(ValueError):
        resolve_obligation(hood.candidates[0], "known", "s1.1", span)


def test_resolve_obligation_resolves_a_history_candidate():
    brief, span, site, hood = _hood(P1, ceiling=5)
    history = history_obligation(oid="x")
    candidate = dataclasses.replace(hood.candidates[1], obligation=history)
    resolved = resolve_obligation(candidate, "known", "s1.1", span)
    assert isinstance(resolved, HistoryObligation)
    assert (resolved.id, resolved.status, resolved.provenance) == ("s1.1", "known", Provenance("brief", (span.start, span.end)))
    assert resolved.history == history.history


def test_tokens_of_a_site_are_the_spans_tokens():
    brief, span, found = _sites(B1)
    assert found[0].tokens == tokenize(span.text, frame_for(brief, ("m", "band"), REGISTERS))
    assert isinstance(found[0], Site)

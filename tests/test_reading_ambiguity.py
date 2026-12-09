"""Tests for unit 5a (docs/BUILD_SPEC.md, Phase 2L): an ambiguous token rules only what its entries agree on. A token whose
surface has more than one entry among the registers in force (`under`: the first register's COMPARE lt and the third
register's container word) rules only the coordinates on which all its entries agree, and bears a condition only if every
entry does; a token with one entry rules as before. The last rows are the end-to-end over the built units 1 to 8: the
neighborhood, the rulings, the sort premises, the closure and the ending, for P1 (resolved) and the two-str variant L1 (ask),
with no 4B anywhere."""

from uroboros import gse_code
from uroboros.brief import read_brief
from uroboros.gse_code_lexicon import Entry, Lexicon, Operator, seed
from uroboros.gse_code_tokens import frame_for, tokenize
from uroboros.proposal_expr import render_term
from uroboros.obligations import Obligation
from uroboros.reading_closure import close
from uroboros.reading_endings import ending_of
from uroboros.reading_neighborhood import neighborhood, sites
from uroboros.reading_premises import sort_premise
from uroboros.reading_rulings import rulings_of_tokens
from uroboros.reading_types import Snapshot

PANTRY = '''
class Pantry:
    quantities: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, amount: int) -> None:
        ...


def band(n: int, cap: int) -> int:
    ...
'''
LEDGER = '''
class Ledger:
    entries: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, label: str, amount: int) -> None:
        ...
'''
REGISTERS = ("first", "second", "third")
LEXICON = seed()
P1 = "add stores the amount under the item name."
L1 = "add stores the amount under the item key."
BAND = "band returns 0 when n is at least cap."
CEILING = 100000
READING = "(quantities@after == put(quantities@before, name, amount))"


def _ids(text, source=PANTRY, path=("m", "Pantry", "add"), lexicon=LEXICON):
    frame = frame_for(read_brief("x", "m", source), path, REGISTERS)
    tokens = tokenize(text, frame)
    end = next((i for i, t in enumerate(tokens) if t.kind == "PUNCT"), len(tokens))
    return {str(p.identity) for p in rulings_of_tokens(tokens, (0, end), lexicon, frame, "s")}


def _closed(text, source):
    brief = read_brief(text, "m", source)
    span = brief.spans[0]
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    (site,) = sites(brief, span, reading, LEXICON, REGISTERS)
    hood = neighborhood(site, brief, LEXICON, CEILING)
    assert site.frame is not None
    premises = [*rulings_of_tokens(site.tokens, site.window, LEXICON, site.frame, site.id, site.condition),
                sort_premise(site.id)]
    closed = close(site.id, hood.candidates, premises, Snapshot(brief=brief, examples=(), known=(), ceiling=CEILING))
    return hood, closed


def _body(hood, cid):
    """The rendered body of the candidate's obligation."""
    ob = next(c for c in hood.candidates if c.id == cid).obligation
    assert isinstance(ob, Obligation)
    return render_term(ob.body)


def _third(form, label, role="state_verb"):
    return Entry(form, Operator(label, 1, None, "prefix", role), ("curated:test",), "third")


# The lexicon.

def test_lookup_all_gives_every_entry_of_the_longest_form_in_the_registers():
    found = LEXICON.lookup_all(("under", "x"), 0, REGISTERS)
    assert found is not None
    entries, length = found
    assert length == 1
    assert sorted(e.register for e in entries) == ["first", "third"]


def test_lookup_all_respects_the_registers_and_gives_one_entry_where_there_is_one():
    only_third = LEXICON.lookup_all(("under",), 0, ("third",))
    assert only_third is not None and len(only_third[0]) == 1 and only_third[0][0].register == "third"
    assert LEXICON.lookup_all(("zzz",), 0, REGISTERS) is None
    stores = LEXICON.lookup_all(("stores",), 0, REGISTERS)
    assert stores is not None and len(stores[0]) == 1


# The rulings of tokens.

def test_an_ambiguous_token_rules_no_operator_and_no_binding():
    ids = _ids(P1)
    assert ids == {"channel:in:state", "effect:in:store", "mentions:has:role:amount", "mentions:has:role:name",
                   "sign:in:required"}


def test_p2_rules_the_same_without_the_unnamed_key():
    assert _ids(L1) == {"channel:in:state", "effect:in:store", "mentions:has:role:amount", "sign:in:required"}


def test_a_token_with_one_entry_rules_as_before():
    ids = _ids(BAND, PANTRY, ("m", "band"))
    assert {"operator:in:op:ge", "binding:in:*:ge/0=role:n", "binding:in:*:ge/1=role:cap"} <= ids


def test_the_third_register_alone_makes_under_a_token_with_one_entry_that_rules_nothing_more():
    frame = frame_for(read_brief("x", "m", PANTRY), ("m", "Pantry", "add"), ("third",))
    tokens = tokenize(P1, frame)
    end = next(i for i, t in enumerate(tokens) if t.kind == "PUNCT")
    ids = {str(p.identity) for p in rulings_of_tokens(tokens, (0, end), LEXICON, frame, "s")}
    assert not any(i.startswith(("operator", "binding")) for i in ids)


def test_entries_that_agree_on_a_coordinate_rule_it_and_the_rest_nothing():
    lexicon = Lexicon((_third(("moves",), "STORE"), Entry(("moves",), Operator("REMOVE", 1, None, "prefix", "state_verb"),
                                                         ("curated:test",), "second")))
    ids = _ids("add moves the amount.", lexicon=lexicon)
    assert "channel:in:state" in ids
    assert "sign:in:required" in ids
    assert not any(i.startswith("effect") for i in ids)


# The neighborhood.

def test_p1_neighborhood_has_no_condition_seeds_because_under_bears_none():
    hood, _closed_p1 = _closed(P1, PANTRY)
    assert len(hood.candidates) == 13 and not hood.bounded
    keys = {c.key for c in hood.candidates if c.obligation is not None}
    assert f"required|True|{READING}" in keys
    assert not any("in(" in k or "not_in(" in k for k in keys)


def test_a_token_every_entry_of_which_bears_a_condition_still_adds_the_seeds():
    brief = read_brief("band returns 0 when n is at least cap.", "m", PANTRY)
    span = brief.spans[0]
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    (site,) = sites(brief, span, reading, LEXICON, REGISTERS)
    assert len(neighborhood(site, brief, LEXICON, CEILING).candidates) >= 3


# End to end over units 1 to 8.

def test_p1_ends_resolved_with_the_reading_known_and_no_4b():
    hood, closed = _closed(P1, PANTRY)
    assert len(closed.survivors) == 1
    survivor = next(c for c in hood.candidates if c.id == closed.survivors[0])
    assert isinstance(survivor.obligation, Obligation)
    assert survivor.obligation.sign == "required"
    assert _body(hood, survivor.id) == READING
    assert survivor.origins <= {"generated", "ring", "read"}
    ending = ending_of(closed, {}, hood.bounded)
    assert ending.code == "resolved" and ending.status == "known" and ending.survivors == closed.survivors


def test_l1_with_two_str_parameters_ends_ask_over_the_two_keys():
    hood, closed = _closed(L1, LEDGER)
    bodies = sorted(_body(hood, s) for s in closed.survivors)
    assert bodies == ["(entries@after == put(entries@before, label, amount))", "(entries@after == put(entries@before, name, amount))"]
    ordered = sorted(closed.survivors, key=lambda s: next(c.key for c in hood.candidates if c.id == s))
    ending = ending_of(closed, {ordered[1]: "separating"}, hood.bounded)
    assert ending.code == "ask" and set(ending.survivors) == set(closed.survivors)

"""Tests for the third register's mechanism (docs/BUILD_SPEC.md, Phase 2M, unit 14): a holding sentence reads an abstract value, effect verbs
read obligations over before and after, a selector reads the state, and what is not read is refused, never partly read."""

import dataclasses

import state_fixtures as f
from gse_code_fixtures import fixture_lexicon_third
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.gse_code import read
from uroboros.gse_code_tokens import frame_for
from uroboros.terms import AtEvent, Lit, Op, Role

THIRD = ("first", "third")
LEXICON = fixture_lexicon_third()
STORE = ("m", "Store")


def _read(text, brief, path, registers=THIRD):
    return read(text, frame_for(brief, path, registers), LEXICON, span=(0, len(text)), id_prefix="s1")


def _bodies(reading):
    return [ob.body for ob in reading.obligations]


def _whys(reading):
    return [r.why for r in reading.refused]


STORE_BRIEF = f.store_brief()
BARE_BRIEF = dataclasses.replace(STORE_BRIEF, abstract=())
VALUES, KEY, VALUE = f.AFTER, f.KEY, f.VALUE


def test_put_stores_the_value_under_the_key_is_one_required_proposed_obligation():
    reading = _read("put stores the value under the key.", STORE_BRIEF, STORE + ("put",))
    assert reading.code == "read"
    (ob,) = reading.obligations
    assert ob.body == f.eq(VALUES, Op("put", (f.BEFORE, KEY, VALUE)))
    assert (ob.sign, ob.status, ob.scope.unit.path, ob.provenance.authority) == ("required", "proposed", STORE + ("put",), "brief")


def test_drop_removes_the_key_and_a_key():
    for text in ("drop removes the key.", "drop removes a key."):
        assert _bodies(_read(text, STORE_BRIEF, STORE + ("drop",))) == [f.eq(VALUES, Op("delete", (f.BEFORE, KEY)))]


def test_a_class_that_starts_empty_has_the_constructors_obligation():
    reading = _read("A Store starts empty.", STORE_BRIEF, STORE)
    (ob,) = reading.obligations
    assert ob.body == f.eq(VALUES, Lit({})) and ob.scope.unit.path == STORE + ("__init__",)


def test_a_method_that_does_not_change_anything_keeps_every_role():
    reading = _read("size does not change anything.", STORE_BRIEF, STORE + ("size",))
    assert _bodies(reading) == [f.eq(VALUES, f.BEFORE)] and reading.obligations[0].sign == "required"


def test_a_selector_returns_what_is_stored_under_the_key():
    reading = _read("get returns the value stored under the key.", STORE_BRIEF, STORE + ("get",))
    assert _bodies(reading) == [f.eq(f.RESULT, Op("getitem", (f.BEFORE, KEY)))]


def test_a_holding_sentence_proposes_an_abstract_value_with_the_sorts_of_the_parameters_the_nouns_name():
    reading = _read("A Store holds values under keys.", BARE_BRIEF, STORE)
    (value,) = reading.values
    assert value.roles == (StateRole("values", "map", ("str", "int")),)
    assert (value.status, value.unit, value.provenance.authority, value.provenance.span) == ("proposed", STORE, "brief", (0, 32))
    assert reading.obligations == ()


def test_two_holding_sentences_of_one_noun_are_refused_role_ambiguous():
    reading = _read("A Store holds values under keys. A Store holds values under keys.", BARE_BRIEF, STORE)
    assert reading.code == "refused" and _whys(reading) == ["role_ambiguous"] and reading.values == ()


def test_a_noun_two_parameters_of_the_key_sort_could_be_is_refused_role_ambiguous_and_one_is_bound():
    declarations = ("class Pair:\n    def put(self, key: str, value: int) -> None: ...\n    def drop(self, x: str, y: str) -> None: ...\n"
                    "    def take(self, x: str) -> None: ...\n")
    value = AbstractValue("av", ("m", "Pair"), (StateRole("values", "map", ("str", "int")),), "known", f.SPAN)
    brief = dataclasses.replace(read_brief("A pair.", "m", declarations), abstract=(value,))
    assert _whys(_read("drop removes a key.", brief, ("m", "Pair", "drop"))) == ["role_ambiguous"]
    assert _bodies(_read("take removes a key.", brief, ("m", "Pair", "take"))) == [f.eq(VALUES, Op("delete", (f.BEFORE, Role("x", "str"))))]


def test_a_class_header_annotation_wins_over_a_holding_sentence_with_another_noun():
    declarations = "class Store:\n    values: dict[str, int]\n    def put(self, key: str, value: int) -> None: ...\n"
    brief = read_brief("A store.", "m", declarations)
    (declared,) = brief.abstract
    assert declared.roles == (StateRole("values", "map", ("str", "int")),) and declared.status == "known"
    held = _read("A Store holds entries under keys.", brief, STORE)
    assert held.code == "non_bearing" and held.values == ()
    assert _bodies(_read("put stores the value under the key.", brief, STORE + ("put",))) == [f.eq(VALUES, Op("put", (f.BEFORE, KEY, VALUE)))]


def test_a_sentence_that_needs_a_role_in_a_class_with_no_named_holding_is_refused():
    reading = _read("put stores the value under the key.", BARE_BRIEF, STORE + ("put",))
    assert reading.code == "refused" and reading.obligations == () and _whys(reading) == ["no_outcome"]


def test_the_first_two_registers_alone_refuse_the_sentence_as_before():
    reading = _read("put stores the value under the key.", STORE_BRIEF, STORE + ("put",), registers=("first", "second"))
    assert reading.code == "refused" and reading.obligations == ()


def test_a_noun_that_is_no_parameter_is_refused_never_partly_read():
    reading = _read("put stores a thing under the key.", STORE_BRIEF, STORE + ("put",))
    assert reading.code == "refused" and reading.obligations == () and _whys(reading) == ["unread_token"]


def test_a_value_of_the_wrong_sort_is_a_type_mismatch():
    declarations = "class S:\n    def put(self, key: str, value: str) -> None: ...\n"
    value = AbstractValue("av", ("m", "S"), (StateRole("values", "map", ("str", "int")),), "known", f.SPAN)
    brief = dataclasses.replace(read_brief("A.", "m", declarations), abstract=(value,))
    assert _whys(_read("put stores the value under the key.", brief, ("m", "S", "put"))) == ["type_mismatch"]


def test_a_counter_a_sequence_and_a_set_read_their_verbs():
    declarations = ("class Tally:\n    def add(self, n: int) -> None: ...\n    def value(self) -> int: ...\n"
                    "class Line:\n    def push(self, item: int) -> None: ...\n    def pop(self) -> int: ...\n    def peek(self) -> int: ...\n"
                    "class Bag:\n    def join(self, item: int) -> None: ...\n")
    values = (AbstractValue("a", ("m", "Tally"), (StateRole("count", "counter", ()),), "known", f.SPAN),
              AbstractValue("b", ("m", "Line"), (StateRole("waiting", "sequence", ("int",)),), "known", f.SPAN),
              AbstractValue("c", ("m", "Bag"), (StateRole("members", "set", ("int",)),), "known", f.SPAN))
    brief = dataclasses.replace(read_brief("A.", "m", declarations), abstract=values)
    count_b, count_a = AtEvent("count", "before"), AtEvent("count", "after")
    wait_b, wait_a = AtEvent("waiting", "before"), AtEvent("waiting", "after")
    n, item = Role("n", "int"), Role("item", "int")
    assert _bodies(_read("add adds n to the count.", brief, ("m", "Tally", "add"))) == [f.eq(count_a, Op("add", (count_b, n)))]
    assert _bodies(_read("push appends the item to the line.", brief, ("m", "Line", "push"))) == [f.eq(wait_a, Op("append", (wait_b, item)))]
    assert _bodies(_read("pop removes the first item.", brief, ("m", "Line", "pop"))) == [f.eq(wait_a, Op("tail", (wait_b,)))]
    assert _bodies(_read("peek returns the first item.", brief, ("m", "Line", "peek"))) == [f.eq(Role("result", "int"), Op("getitem", (wait_b, Lit(0))))]
    assert _bodies(_read("join adjoins the item.", brief, ("m", "Bag", "join"))) == [
        f.eq(AtEvent("members", "after"), Op("adjoin", (AtEvent("members", "before"), item)))]
    assert _bodies(_read("value returns the count.", brief, ("m", "Tally", "value"))) == [f.eq(Role("result", "int"), count_b)]
    assert _whys(_read("add stores n under the count.", brief, ("m", "Tally", "add"))) != []


def test_a_lexicon_without_the_structural_words_refuses_the_sentences_that_need_them():
    from uroboros.gse_code_lexicon import Lexicon
    from gse_code_fixtures import FIXTURE_ENTRIES, FIXTURE_ENTRIES_THIRD
    roles = {"container", "destination", "ordinal", "stored", "empty_state", "everything"}
    bare = Lexicon(FIXTURE_ENTRIES + tuple(e for e in FIXTURE_ENTRIES_THIRD if e.operator is None or e.operator.role not in roles))
    cases = (("put stores the value under the key.", STORE_BRIEF, STORE + ("put",)),
             ("get returns the value stored under the key.", STORE_BRIEF, STORE + ("get",)),
             ("A Store starts empty.", STORE_BRIEF, STORE),
             ("size does not change anything.", STORE_BRIEF, STORE + ("size",)),
             ("A Store holds values under keys.", BARE_BRIEF, STORE))
    for text, brief, path in cases:
        reading = read(text, frame_for(brief, path, THIRD), bare, span=(0, len(text)), id_prefix="s1")
        assert reading.code == "refused" and reading.obligations == () and reading.values == (), text

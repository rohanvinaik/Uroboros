"""Tests for uroboros/gse_code_seed_third.py (docs/BUILD_SPEC.md, Phase 2M unit 15): the third register's entries. Every entry has a row in
ENTRY_TESTS: one sentence that uses the form, read by gse_code.read with the seed lexicon and the third register named, and the terms it
gives (the obligations' bodies, or the abstract values it proposes). The rows are written before the entries (the lead's order: tests
first, run failing). The forms the build does not enter are listed in NOT_ENTERED, each with the reason, so that an absence is never
mistaken for an omission. Each of the four state verbs that the first two registers refuse is refused there too (rule 2)."""

import dataclasses

import pytest

import state_fixtures as f
from uroboros.abstract_value import StateRole
from uroboros.brief import read_brief
from uroboros.gse_code import read
from uroboros.gse_code_lexicon import seed
from uroboros.gse_code_tokens import frame_for
from uroboros.terms import AtEvent, Lit, Op, Role
from uroboros.values import Raised

THIRD = ("first", "second", "third")
TWO = ("first", "second")
STORE = ("m", "Store")
BARE_BRIEF = dataclasses.replace(f.store_brief(), abstract=())
STORE_BRIEF = f.store_brief()
TALLY_DECLARATIONS = ("class Tally:\n    def add(self, n: int) -> None: ...\n    def value(self) -> int: ...\n"
                      "class Line:\n    def push(self, item: int) -> None: ...\n    def pop(self) -> int: ...\n")
COUNT_B, COUNT_A = AtEvent("count", "before"), AtEvent("count", "after")
WAIT_B, WAIT_A = AtEvent("waiting", "before"), AtEvent("waiting", "after")
N, ITEM = Role("n", "int"), Role("item", "int")


def _counting_brief():
    from uroboros.abstract_value import AbstractValue
    values = (AbstractValue("a", ("m", "Tally"), (StateRole("count", "counter", ()),), "known", f.SPAN),
              AbstractValue("b", ("m", "Line"), (StateRole("waiting", "sequence", ("int",)),), "known", f.SPAN))
    return dataclasses.replace(read_brief("A.", "m", TALLY_DECLARATIONS), abstract=values)


COUNTING_BRIEF = _counting_brief()
BRIEFS = {"store": STORE_BRIEF, "bare": BARE_BRIEF, "counting": COUNTING_BRIEF}
VALUES, KEY, VALUE, RESULT = f.AFTER, f.KEY, f.VALUE, f.RESULT
BEFORE = f.BEFORE

# ENTRY_TESTS rows: form -> (brief, method path, sentence, expected). expected is a tuple of bodies (the constructor's for "starts" and
# "is created"), or a tuple of StateRole for a holding sentence, which proposes an abstract value and gives no obligation.
ENTRY_TESTS: dict[str, tuple] = {
    "holds": ("bare", STORE, "A Store holds values under keys.", (
        StateRole("values", "map", ("str", "int")),)),
    "contains": ("bare", STORE, "A Store contains values under keys.", (
        StateRole("values", "map", ("str", "int")),)),
    "stores": ("store", STORE + ("put",), "put stores the value under the key.", (
        f.eq(VALUES, Op("put", (BEFORE, KEY, VALUE))),)),
    "puts": ("store", STORE + ("put",), "put puts the value under the key.", (
        f.eq(VALUES, Op("put", (BEFORE, KEY, VALUE))),)),
    "records": ("store", STORE + ("put",), "put records the value under the key.", (
        f.eq(VALUES, Op("put", (BEFORE, KEY, VALUE))),)),
    "removes": ("store", STORE + ("drop",), "drop removes the key.", (
        f.eq(VALUES, Op("delete", (BEFORE, KEY))),)),
    "deletes": ("store", STORE + ("drop",), "drop deletes the key.", (
        f.eq(VALUES, Op("delete", (BEFORE, KEY))),)),
    "drops": ("store", STORE + ("drop",), "drop drops a key.", (
        f.eq(VALUES, Op("delete", (BEFORE, KEY))),)),
    "adds": ("counting", ("m", "Tally", "add"), "add adds n to the count.", (
        f.eq(COUNT_A, Op("add", (COUNT_B, N))),)),
    "appends": ("counting", ("m", "Line", "push"), "push appends the item to the line.", (
        f.eq(WAIT_A, Op("append", (WAIT_B, ITEM))),)),
    "starts": ("store", STORE, "A Store starts empty.", (
        f.eq(VALUES, Lit({})),)),
    "is created": ("store", STORE, "A Store is created empty.", (
        f.eq(VALUES, Lit({})),)),
    "does not change": ("store", STORE + ("size",), "size does not change anything.", (
        f.eq(VALUES, BEFORE),)),
    "under": ("store", STORE + ("put",), "put stores the value under the key.", (
        f.eq(VALUES, Op("put", (BEFORE, KEY, VALUE))),)),
    "to": ("counting", ("m", "Line", "push"), "push appends the item to the line.", (
        f.eq(WAIT_A, Op("append", (WAIT_B, ITEM))),)),
    "onto": ("counting", ("m", "Line", "push"), "push appends the item onto the line.", (
        f.eq(WAIT_A, Op("append", (WAIT_B, ITEM))),)),
    "into": ("counting", ("m", "Tally", "add"), "add adds n into the count.", (
        f.eq(COUNT_A, Op("add", (COUNT_B, N))),)),
    "first": ("counting", ("m", "Line", "pop"), "pop removes the first item.", (
        f.eq(WAIT_A, Op("tail", (WAIT_B,))),)),
    "stored": ("store", STORE + ("get",), "get returns the value stored under the key.", (
        f.eq(RESULT, Op("getitem", (BEFORE, KEY))),)),
    "empty": ("store", STORE, "A Store starts empty.", (
        f.eq(VALUES, Lit({})),)),
    "anything": ("store", STORE + ("size",), "size does not change anything.", (
        f.eq(VALUES, BEFORE),)),
    "is stored": ("store", STORE + ("drop",), "drop removes the key when the key is stored.", (
        f.eq(VALUES, Op("delete", (BEFORE, KEY))),)),
    "is present": ("store", STORE + ("drop",), "drop removes the key when the key is present.", (
        f.eq(VALUES, Op("delete", (BEFORE, KEY))),)),
    "is in": ("store", STORE + ("drop",), "drop removes the key when the key is in the values.", (
        f.eq(VALUES, Op("delete", (BEFORE, KEY))),)),
    "is absent": ("store", STORE + ("get",), "get raises KeyError when the key is absent.", (
        f.eq(RESULT, Lit(Raised("KeyError"))),)),
    "is not stored": ("store", STORE + ("get",), "get raises KeyError when the key is not stored.", (
        f.eq(RESULT, Lit(Raised("KeyError"))),)),
    "is not present": ("store", STORE + ("get",), "get raises KeyError when the key is not present.", (
        f.eq(RESULT, Lit(Raised("KeyError"))),)),
    "is not in": ("store", STORE + ("get",), "get raises KeyError when the key is not in the values.", (
        f.eq(RESULT, Lit(Raised("KeyError"))),)),
    "the number of": ("store", STORE + ("size",), "size returns the number of values.", (
        f.eq(RESULT, Op("len", (BEFORE,))),)),
}

# The applicability each membership form gives its sentence: in(key, before.values), or not_in for the forms of absence.
MEMBERSHIP: dict[str, str] = {"is stored": "in", "is present": "in", "is in": "in", "is absent": "not_in", "is not stored": "not_in",
                              "is not present": "not_in", "is not in": "not_in"}

# The forms of the unit's table that the build does not enter, each with the reason the build gives (the lead's reading is needed for
# these): the state grammar has no reading for them, or their label is not in LABELS. Each is refused under the third register.
NOT_ENTERED: list[tuple[str, str, str]] = [
    ("changes nothing", "size changes nothing.", "no everything word reads 'nothing' (unit 14's list has 'anything' only); left for the held-out evaluation to measure"),
    ("leaves unchanged", "size leaves the value unchanged.", "the form is discontiguous ('leaves ... unchanged'); left for the held-out evaluation"),
    ("without removing it", "push appends the item without removing it.", "the form is not in the verb slot the grammar reads; left for the held-out evaluation"),
    ("by", "put stores the value by the key.", "no reading of 'by' (the table's noun) in the state grammar; left for the held-out evaluation"),
]

# Forms that the first two registers refuse, and that the third register enters (rule 2 of the unit).
THIRD_ONLY: list[tuple[str, str, tuple[str, ...], str]] = [
    ("starts", "A Store starts empty.", STORE, "Store"),
    ("removes", "drop removes the key.", STORE + ("drop",), "Store"),
    ("stores", "put stores the value under the key.", STORE + ("put",), "Store"),
    ("does not change", "size does not change anything.", STORE + ("size",), "Store"),
]


def _brief(name: str):
    return BRIEFS[name]


def _read(text: str, brief, path, registers=THIRD):
    return read(text, frame_for(brief, path, registers), seed(), span=(0, len(text)), id_prefix="s1")


def _forms() -> set[str]:
    return {" ".join(entry.form) for entry in seed().entries if entry.register == "third"}


def test_every_entry_of_the_third_register_has_a_row_and_every_row_has_an_entry():
    assert _forms() == set(ENTRY_TESTS)


def test_every_entry_of_the_third_register_is_in_that_register_with_a_curated_source():
    third = [entry for entry in seed().entries if entry.register == "third"]
    assert third and all(entry.sources and entry.sources[0].startswith("curated:") for entry in third)


def test_no_form_is_entered_twice_in_the_third_register():
    forms = [" ".join(entry.form) for entry in seed().entries if entry.register == "third"]
    assert len(forms) == len(set(forms))


@pytest.mark.parametrize("form", sorted(ENTRY_TESTS))
def test_the_row_sentence_uses_its_form(form):
    _brief_name, _path, sentence, _expected = ENTRY_TESTS[form]
    assert form in sentence.lower(), (form, sentence)


@pytest.mark.parametrize("form", sorted(ENTRY_TESTS))
def test_a_sentence_using_the_form_gives_its_terms(form):
    brief_name, path, sentence, expected = ENTRY_TESTS[form]
    reading = _read(sentence, _brief(brief_name), path)
    assert reading.code == "read", (form, reading.refused)
    assert reading.refused == ()
    if expected and isinstance(expected[0], StateRole):
        assert reading.obligations == (), form
        (value,) = reading.values
        assert value.roles == expected and value.status == "proposed", form
        return
    assert [ob.body for ob in reading.obligations] == list(expected), form
    assert all(ob.sign == "required" and ob.status == "proposed" for ob in reading.obligations), form


def test_a_holding_sentence_names_the_values_role_of_the_map_with_its_key_and_value_sorts():
    reading = _read("A Store holds values under keys.", BARE_BRIEF, STORE)
    (value,) = reading.values
    assert value.roles == (StateRole("values", "map", ("str", "int")),)


@pytest.mark.parametrize("form, sentence, path, _name", THIRD_ONLY)
def test_a_form_the_first_two_registers_refuse_is_read_in_the_third(form, sentence, path, _name):
    assert _read(sentence, STORE_BRIEF, path, registers=TWO).code == "refused", form
    assert _read(sentence, STORE_BRIEF, path).code == "read", form


@pytest.mark.parametrize("word, sentence, reason", NOT_ENTERED)
def test_a_form_not_entered_is_refused_under_the_third_register(word, sentence, reason):
    assert word not in _forms(), (word, reason)
    reading = _read(sentence, STORE_BRIEF, STORE + ("size",))
    assert reading.code == "refused", (word, reason, reading)
    assert reading.obligations == () and reading.values == ()


def test_a_control_holding_sentence_with_no_role_and_no_sort_is_refused():
    reading = _read("A Store holds many things.", BARE_BRIEF, STORE)
    assert reading.code == "refused" and reading.obligations == () and reading.values == ()


@pytest.mark.parametrize("form", sorted(MEMBERSHIP))
def test_a_membership_form_gives_its_sentence_the_applicability(form):
    _name, path, sentence, _expected = ENTRY_TESTS[form]
    (ob,) = _read(sentence, STORE_BRIEF, path).obligations
    assert ob.applicability == Op(MEMBERSHIP[form], (KEY, BEFORE)), form


def test_adds_reads_by_the_abstract_sort_of_the_role_an_adjoin_on_a_set_and_an_increment_on_a_counter():
    from uroboros.abstract_value import AbstractValue
    declarations = "class Bag:\n    def add(self, item: int) -> None: ...\n"
    value = AbstractValue("a", ("m", "Bag"), (StateRole("members", "set", ("int",)),), "known", f.SPAN)
    brief = dataclasses.replace(read_brief("A.", "m", declarations), abstract=(value,))
    (ob,) = _read("add adds the item to the members.", brief, ("m", "Bag", "add")).obligations
    assert ob.body == f.eq(AtEvent("members", "after"), Op("adjoin", (AtEvent("members", "before"), ITEM)))


def test_a_membership_over_a_role_that_has_no_keys_or_members_is_refused():
    reading = _read("drop removes the key when the key is stored.", COUNTING_BRIEF, ("m", "Tally", "add"))
    assert reading.code == "refused" and reading.obligations == ()

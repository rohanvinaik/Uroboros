"""Tests for uroboros/gse_code_lexicon.py (docs/BUILD_SPEC.md, 2C unit 7): forms to entries, longest form first, registers, and a
Merkle root over the canonical entries. The fixture lexicon is gse_code_fixtures; the shipped entries are unit 15a's."""

import hashlib
import json

import pytest

from gse_code_fixtures import FIXTURE_ENTRIES, fixture_lexicon
from uroboros import gse_code_seed
from uroboros.gse_code_lexicon import Entry, Lexicon, Operator, canonical, seed


def _found(result: tuple[Entry, int] | None) -> tuple[Entry, int]:
    assert result is not None
    return result


def _op(entry: Entry) -> Operator:
    assert entry.operator is not None
    return entry.operator

FIRST = ("first",)


def _one(label="COMPARE", role="comparator", signs: frozenset[int] | None = frozenset({-1}), form=("under",), register="first") -> Entry:
    return Entry(form, Operator(label, 2, signs, "prefix", role), ("curated:test",), register)


def test_the_fixture_builds():
    lexicon = fixture_lexicon()
    assert isinstance(lexicon, Lexicon)
    assert len(lexicon.entries) == len(FIXTURE_ENTRIES)


def test_at_least_is_a_two_word_form_with_length_two():
    entry, length = _found(fixture_lexicon().lookup(("at", "least", "13"), 0, FIRST))
    assert entry.form == ("at", "least")
    assert _op(entry).label == "COMPARE"
    assert _op(entry).signs == frozenset({0, 1})
    assert length == 2


def test_a_first_word_alone_that_starts_no_form_is_none():
    assert fixture_lexicon().lookup(("at",), 0, FIRST) is None


def test_the_longest_form_wins_over_a_shorter_one():
    entry, length = _found(fixture_lexicon().lookup(("or", "older"), 0, FIRST))
    assert entry.form == ("or", "older")
    assert length == 2
    entry, length = _found(fixture_lexicon().lookup(("or", "else"), 0, FIRST))
    assert entry.form == ("or",)
    assert length == 1


def test_a_lookup_in_a_register_not_named_is_none():
    assert fixture_lexicon().lookup(("at", "least"), 0, ("second",)) is None


def test_a_lookup_reads_from_the_given_start():
    entry, length = _found(fixture_lexicon().lookup(("if", "age", "is", "under", "13"), 3, FIRST))
    assert entry.form == ("under",)
    assert length == 1


def test_the_raises_form_is_read_with_length_one():
    entry, length = _found(fixture_lexicon().lookup(("raises", "ValueError"), 0, FIRST))
    assert entry.form == ("raises",)
    assert _op(entry).label == "RAISE"
    assert length == 1


def test_the_longest_form_wins_for_the_function_raises():
    entry, length = _found(fixture_lexicon().lookup(("the", "function", "raises"), 0, FIRST))
    assert entry.form == ("the", "function", "raises")
    assert length == 3


def test_two_entries_of_one_form_and_register_are_a_value_error():
    with pytest.raises(ValueError):
        Lexicon((_one(), _one()))


def test_a_label_raise_is_accepted_and_a_label_raises_is_a_value_error():
    Lexicon((_one(label="RAISE", role="outcome", signs=None, form=("raise",)),))
    with pytest.raises(ValueError):
        Lexicon((_one(label="RAISES", role="outcome", signs=None, form=("raises",)),))


def test_a_role_outside_the_roles_is_a_value_error():
    with pytest.raises(ValueError):
        Lexicon((_one(role="comparison"),))


def test_a_sign_outside_minus_one_zero_one_is_a_value_error():
    with pytest.raises(ValueError):
        Lexicon((_one(signs=frozenset({2})),))


def test_a_position_outside_the_positions_is_a_value_error():
    entry = Entry(("under",), Operator("COMPARE", 2, frozenset({-1}), "sideways", "comparator"), ("curated:test",))
    with pytest.raises(ValueError):
        Lexicon((entry,))


def test_a_register_outside_the_registers_is_a_value_error():
    with pytest.raises(ValueError):
        Lexicon((_one(register="second"),))


def test_a_source_with_no_known_prefix_is_a_value_error():
    entry = Entry(("under",), Operator("COMPARE", 2, frozenset({-1}), "prefix", "comparator"), ("wiki:page",))
    with pytest.raises(ValueError):
        Lexicon((entry,))


def test_the_root_is_the_same_for_the_same_entries_in_any_order():
    entries = list(FIXTURE_ENTRIES)
    assert Lexicon(tuple(entries)).root() == Lexicon(tuple(reversed(entries))).root()


def test_the_root_changes_when_one_signs_changes():
    entries = list(FIXTURE_ENTRIES)
    index = next(i for i, e in enumerate(entries) if e.form == ("under",))
    old = entries[index]
    changed = Entry(old.form, Operator(_op(old).label, _op(old).arity, frozenset({0}), _op(old).position,
                                       _op(old).role), old.sources, old.register)
    entries[index] = changed
    assert Lexicon(tuple(entries)).root() != fixture_lexicon().root()


def test_the_root_of_the_empty_lexicon_is_the_hash_of_the_empty_string():
    assert Lexicon(()).root() == hashlib.sha256(b"").hexdigest()


def test_every_fixture_entry_round_trips_through_canonical():
    for entry in FIXTURE_ENTRIES:
        data = json.loads(canonical(entry))
        assert data["form"] == list(entry.form)
        assert data["register"] == entry.register
        assert data["sources"] == list(entry.sources)
        if entry.operator is None:
            assert data["operator"] is None
            continue
        operator = _op(entry)
        assert data["operator"]["label"] == operator.label
        assert data["operator"]["arity"] == operator.arity
        assert data["operator"]["position"] == operator.position
        assert data["operator"]["role"] == operator.role
        if operator.signs is None:
            assert data["operator"]["signs"] is None
        else:
            assert data["operator"]["signs"] == sorted(operator.signs)


def test_canonical_is_sorted_key_json_with_sign_sets_as_sorted_lists():
    text = canonical(_one(signs=frozenset({1, -1, 0})))
    assert text == json.dumps(json.loads(text), sort_keys=True, separators=(",", ":"))
    assert json.loads(text)["operator"]["signs"] == [-1, 0, 1]


def test_a_type_word_has_the_role_type_and_the_sort_it_stands_for():
    by_form = {entry.form: entry for entry in FIXTURE_ENTRIES}
    for form, sort in ((("integer",), "int"), (("an", "integer"), "int"), (("string",), "str"), (("a", "string"), "str")):
        operator = by_form[form].operator
        assert operator is not None and operator.role == "type" and operator.sort == sort and operator.label is None


def test_a_sort_outside_the_sorts_is_a_value_error():
    with pytest.raises(ValueError):
        Lexicon((Entry(("widget",), Operator(None, 0, None, None, "type", "widget"), ("curated:x",)),))


def test_the_root_changes_when_a_sort_changes():
    def one(sort):
        return Lexicon((Entry(("integer",), Operator(None, 0, None, None, "type", sort), ("curated:x",)),)).root()
    assert one("int") != one("str")


def test_canonical_holds_the_sort():
    entry = Entry(("integer",), Operator(None, 0, None, None, "type", "int"), ("curated:x",))
    assert json.loads(canonical(entry))["operator"]["sort"] == "int"


def test_the_copulas_and_determiners_are_entries_read_by_role():
    by_form = {entry.form: entry for entry in FIXTURE_ENTRIES}
    for form, role in ((("is",), "copula"), (("are",), "copula"), (("a",), "determiner"), (("an",), "determiner"), (("the",), "determiner")):
        operator = by_form[form].operator
        assert operator is not None and operator.role == role and operator.label is None


def test_the_seed_is_the_entries_of_the_seed_module_and_it_is_not_empty():
    assert gse_code_seed.ENTRIES != ()
    assert seed() == Lexicon(gse_code_seed.ENTRIES)



def test_the_subject_role_is_accepted_and_the_fixture_holds_the_forms_that_name_this_callable():
    lexicon = fixture_lexicon()
    for form in (("the", "function"), ("the", "method"), ("it",)):
        entry, length = _found(lexicon.lookup(form + ("never",), 0, FIRST))
        assert entry.form == form and length == len(form)
        assert _op(entry).role == "subject" and _op(entry).label is None

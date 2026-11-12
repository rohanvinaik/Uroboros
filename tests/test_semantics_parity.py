"""Parity of the semantic platform with the brief reader (docs/ARCHITECTURE.md, item 11, "Parity first").

Two tiers. With ``registers=()`` the platform is the first register alone, and ``semantics.read`` must reproduce
``brief.reading`` exactly, everywhere: the outcome, the premises, the refused spans and codes, and the non-bearing
spans. With every register built (the default), it must still reproduce exactly everything the brief reader reads;
what it newly reads where the brief reader refused is pinned in tests/test_semantics_registers.py.

The cases are every ``(prose, inputs)`` that tests/test_brief.py reads, harvested by running its tests with
``brief.reading`` recorded (so the table cannot drift from that suite), and every function of the eight example
briefs, read with its declared function names and without them. Beside parity, the platform's standing proof
obligations: argument swap and clause order give different claim keys, the same meaning gives the same key, and the
same input gives the same trace hash.
"""

from __future__ import annotations

import contextlib
import copy
import itertools
import json
import random

import pytest

from tests import test_brief
from uroboros import semantics
from uroboros.harness import brief
from uroboros.semantics import basis, claims, emit, lexicon, operators, parse, tokens
from uroboros.semantics.claims import Claim, claim_key
from uroboros.semantics.predicates import (
    Comparison,
    Conditional,
    Conjunction,
    Literal,
    Outcome,
    Refusal,
    Var,
)
from uroboros.semantics.read import read, trace_hash

AGE = {"inputs": {"age": "int"}, "functions": []}

# ── The harvest ──────────────────────────────────────────────────────────────────────────────────────────────────


def _calls(fn: object) -> list:
    """The keyword arguments each case of a test function is called with: one call, or one per parametrized case."""
    marks = [m for m in getattr(fn, "pytestmark", []) if m.name == "parametrize"]
    grids = []
    for mark in marks:
        names, values = mark.args[0], mark.args[1]
        names = [n.strip() for n in names.split(",")] if isinstance(names, str) else list(names)
        values = [v.values if type(v).__name__ == "ParameterSet" else v for v in values]  # pytest.param(...)
        grids.append([dict(zip(names, v if len(names) > 1 else (v,), strict=True)) for v in values])
    return [{k: v for case in combo for k, v in case.items()} for combo in itertools.product(*grids)] if grids else [{}]


def harvest() -> list:
    """Every ``(prose, inputs, raises)`` tests/test_brief.py reads, in first-read order, once each; ``raises`` when the
    brief reader raised ValueError on the inputs (the caller's fault)."""
    seen: dict = {}
    real = brief.reading

    def recording(prose: str, inputs: object) -> dict:
        key = (prose, repr(inputs))
        try:
            account = real(prose, inputs)
        except ValueError:
            seen.setdefault(key, (prose, copy.deepcopy(inputs), True))
            raise
        seen.setdefault(key, (prose, copy.deepcopy(inputs), False))
        return account

    brief.reading = recording
    try:
        for name, fn in vars(test_brief).items():
            if name.startswith("test_") and callable(fn):
                for kwargs in _calls(fn):
                    with contextlib.suppress(Exception):  # its inputs are recorded; its failure is test_brief's to report
                        fn(**kwargs)
    finally:
        brief.reading = real
    return list(seen.values())


CASES = harvest()
FORMS = sorted(test_brief.EXAMPLES.glob("*.form.json"))


def _example_cases() -> list:
    """``(function, prose, inputs, functions)`` for every example function, with no declared functions and with its
    module's."""
    out = []
    for path in FORMS:
        nodes = [node for node in json.loads(path.read_text())["body"] if "function" in node]
        names = [node["function"] for node in nodes]
        for node in nodes:
            for functions in ([], names):
                out.append((node["function"], node["doc"]["prose"], test_brief.EXAMPLE_INPUTS[node["function"]], functions))
    return out


EXAMPLE_CASES = _example_cases()


def _same(prose: str, inputs: dict, functions: list, registers: tuple | None = ()) -> None:
    """``semantics.read`` and ``brief.reading`` agree exactly on one prose: by default with the first register alone,
    or with the registers named (None: every one built)."""
    account = brief.reading(prose, inputs)
    frame = {"inputs": inputs, "functions": functions, **({} if registers is None else {"registers": registers})}
    reading = semantics.read(prose, frame)  # the package's entry, as the task reads
    assert ("read" if reading.premises is not None else "refused") == account["outcome"], (prose, reading.refused)
    assert reading.premises == account["premises"]
    assert list(reading.refused) == account["refused"]
    assert list(reading.non_bearing) == account["non_bearing"]
    if reading.premises is not None:
        assert [c.commitment for c in reading.claims if c.commitment == "rule"] == ["rule"] * len(reading.premises["rules"])


def test_the_harvest_covers_the_brief_suite_and_the_eight_briefs():
    proses = {prose for prose, _, _ in CASES}
    assert len(CASES) > 150
    assert {prose for _, prose, _, _ in EXAMPLE_CASES} <= proses
    assert any(raises for _, _, raises in CASES)
    assert len({name for name, *_ in EXAMPLE_CASES}) == len(test_brief.EXAMPLE_INPUTS) == 12


@pytest.mark.parametrize(("prose", "inputs", "raises"), CASES, ids=[f"brief{n}" for n in range(len(CASES))])
def test_semantics_read_matches_brief_reading_on_every_input_of_the_brief_suite(prose, inputs, raises):
    if raises:
        with pytest.raises(ValueError):
            read(prose, {"inputs": inputs, "functions": []})
        return
    _same(prose, inputs, [])


READS = [(prose, inputs, []) for prose, inputs, raises in CASES if not raises and brief.reading(prose, inputs)["outcome"] == "read"]


@pytest.mark.parametrize(("prose", "inputs", "functions"), READS, ids=[f"reads{n}" for n in range(len(READS))])
def test_every_register_reads_exactly_what_the_brief_reader_reads(prose, inputs, functions):
    _same(prose, inputs, functions, registers=None)


@pytest.mark.parametrize(("function", "prose", "inputs", "functions"), EXAMPLE_CASES, ids=[f"{c[0]}-{'fns' if c[3] else 'nofns'}" for c in EXAMPLE_CASES])
def test_semantics_read_matches_brief_reading_on_the_eight_example_briefs(function, prose, inputs, functions):
    _same(prose, inputs, functions)


def test_the_eight_briefs_read_and_refuse_as_the_brief_reader_table_does():
    outcomes = {name: read(prose, {"inputs": inputs, "functions": fns, "registers": ()}).premises is not None for name, prose, inputs, fns in EXAMPLE_CASES}
    assert outcomes == {name: name == "age_band" for name in test_brief.EXAMPLE_INPUTS}


# ── Beyond the brief suite: the paths it does not reach ──────────────────────────────────────────────────────────

SEVEN = {k: "int" for k in "abcdefg"}
EDGES = [
    ("At or below 0, the result is 'x' if age is 5.", {"age": "int"}, []),  # antecedent_twice
    ("If " + " and ".join(f"{k} is 1" for k in SEVEN) + ", the result is 1, if " + " and ".join(f"{k} is 2" for k in SEVEN) + ", the result is 2, if " + " and ".join(f"{k} is 3" for k in SEVEN) + ", the result is 3, otherwise the result is 0.", SEVEN, []),
    ("0 through 12 is 'child',, 13 or older is 'adult'.", {"age": "int"}, []),  # the coverage gate: an unread comma
    ("Ages are ints. If ages is 3, the result is 'x'.", {"age": "int"}, ["ages"]),  # a plural before a function name
    ("If excess_units is 3, the result is 'x'.", {"used": "int"}, ["excess_units"]),  # a function name reads as a word
    ("Both used and included are ints. All inputs are ints. Two inputs are ints.", {"used": "int", "included": "int"}, []),
    ("If x is at  most 0.5 and x is greater than -1.5, the result is 0.5. Otherwise, the result is -1.", {"x": "float"}, []),
    ("'red' or 'green' is 1, and anything else is 2.", {"colour": {"enum": ["red", "green", "blue"]}}, []),
    ("If last is not True, the result is 1, otherwise the result is 2.", {"last": "bool"}, []),
    ("0 through 12 is 'child', 13 or more is 'x' when age is not 20, and anything else is 'neg'.", {"age": "int"}, []),
    ("Negative values are refused with ValueError, and zero is 'z'; the result is 'p' if age is positive.", {"age": "int"}, []),
    ("Classify ages under 13: 0 is 'zero', otherwise the result is 'x'.", {"age": "int"}, []),  # a heading judged after its list
    ("Anything else is the sum. 0 is 'x'.", {"age": "int"}, []),  # a complement before an unreadable outcome
    ("If age is not 0 through 12 years, the result is 1.", {"age": "int"}, []),  # words left before NOT on a range
    ("Is the age 5? Otherwise, the result is 'x'.", {"age": "int"}, []),
    ("If x is at most 1" + "0" * 310 + ".5, the result is 1.", {"x": "float"}, []),  # a decimal beyond float range: inf
    ("If x is 1, the result is 1" + "0" * 310 + ".5.", {"x": "float"}, []),  # an outcome of inf is no literal
    ("0 through 12 is the result is 9" + "9" * 400 + ".5.", {"age": "int"}, []),  # a fronted outcome is read first
    ("If age is 0 through 12 exclusive, the result is 1. If age is 0 to 12, the result is 2.", {"age": "int"}, []),
]


@pytest.mark.parametrize(("prose", "inputs", "functions"), EDGES, ids=[f"edge{n}" for n in range(len(EDGES))])
def test_semantics_read_matches_brief_reading_where_the_brief_suite_does_not_reach(prose, inputs, functions):
    _same(prose, inputs, functions)


def test_the_edges_reach_the_refusal_codes_the_brief_suite_does_not():
    codes = {item["why"] for prose, inputs, _ in EDGES for item in brief.reading(prose, inputs)["refused"]}
    assert {"antecedent_twice", "complement_too_wide", "unread_token"} <= codes


_POOL = [" ".join(form) for entry in brief.LEXICON for form in entry["forms"]] + [
    "a", "the", "is", "are", "may", ",", ";", ":", ".", "?", "(", ")", "not", "0", "5", "12.5", "-3", "'x'", "True", "None",
    "ValueError", "zork", "it", "both", "inputs", "ints", "two", "value", "Otherwise,", "If", ",,", "age", "ages", "ch", "last",
]


def test_semantics_read_matches_brief_reading_under_seeded_mutation_of_the_harvest():
    """The harvested prose, mutated by a seeded few word insertions, deletions and replacements: the two readers agree
    on every mutant (an observation over this sample, not a proof over all prose)."""
    rng = random.Random(20261112)
    base = [(prose, inputs) for prose, inputs, raises in CASES if not raises]
    differ, registered = [], []
    for _ in range(1500):
        prose, inputs = rng.choice(base)
        words = prose.split(" ")
        for _ in range(rng.randint(1, 3)):
            j, roll = rng.randint(0, len(words)), rng.random()
            if roll < 0.5:
                words.insert(j, rng.choice(_POOL))
            elif words:
                k = min(j, len(words) - 1)
                words[k : k + 1] = [] if roll < 0.75 else [rng.choice(_POOL)]  # a deletion, or a replacement
        mutant = " ".join(w for w in words if w)
        account = brief.reading(mutant, inputs)
        expected = (account["premises"], account["refused"], account["non_bearing"])
        reading = read(mutant, {"inputs": inputs, "functions": [], "registers": ()})
        if (reading.premises, list(reading.refused), list(reading.non_bearing)) != expected:
            differ.append(mutant)
        if account["outcome"] == "read":  # every register reads what the brief reader reads, exactly
            reading = read(mutant, {"inputs": inputs, "functions": []})
            if (reading.premises, list(reading.refused), list(reading.non_bearing)) != expected:
                registered.append(mutant)
    assert differ == [] and registered == []


# ── The lexicon, ported ──────────────────────────────────────────────────────────────────────────────────────────


def test_the_seed_holds_the_brief_readers_register_form_for_form_with_its_roles():
    """Every form of brief.LEXICON is a seed entry whose role in the grammar is the brief reader's class and denotes."""
    seeded = {entry.form: entry for entry in lexicon.seed().entries}
    brief_forms = {tuple(form): (entry["class"], entry["denotes"]) for entry in brief.LEXICON for form in entry["forms"]}
    assert set(brief_forms) <= set(seeded)
    for form, (cls, denotes) in brief_forms.items():
        assert parse.role(seeded[form]) == (cls, denotes), form


def test_every_seed_decomposition_is_over_the_basis_and_no_datum_or_action_word_has_a_role():
    seed = lexicon.seed()
    assert seed.basis == basis.FINGERPRINT
    for entry in seed.entries:
        assert set(entry.decomposition) <= basis.PRIMES, entry.form
        basis.vector(entry.decomposition)  # no conflict
    assert lexicon.words() and all(parse.role(entry) is None for entry in lexicon.words())
    assert all(parse.role(entry) is not None for entry in lexicon.register())
    assert basis.similarity(basis.vector(_entry(seed, "at most").decomposition), basis.vector(_entry(seed, "or less").decomposition)) > 0.5


def _entry(seed: lexicon.Lexicon, form: str) -> lexicon.Entry:
    return next(e for e in seed.entries if e.form == tuple(form.split(" ")))


def test_the_grammar_reads_an_entrys_position_and_role_never_its_decomposition():
    """Sentence-scale facts live in the Operator; a decomposition is word-scale meaning, for similarity only."""
    for entry in lexicon.seed().entries:
        bare = lexicon.Entry(entry.form, {}, entry.operator, entry.sources)
        assert parse.role(bare) == parse.role(entry), entry.form


def test_the_comparators_are_one_operator_whose_meaning_is_its_sign_set():
    assert not {"AT_LEAST", "AT_MOST", "EXCEED", "BELOW", "EQUALS"} & set(operators.OPERATIONS)
    labels = {e.operator.label for e in lexicon.register() if e.operator.role == "comparator"}
    assert labels == {"COMPARE"}
    op = parse.parse(tokens.tokenize("If age is not at least 65, the result is 1.", AGE), lexicon.seed())[0].clauses[0].clauses[0].parts[0].parts[-1]
    assert (op.label, op.sign, op.signs) == ("COMPARE", -1, frozenset({0, 1}))
    assert operators.evaluate(op).signs == frozenset({-1})


def test_the_frozen_api_composed_alone_reads_the_age_band_brief():
    """``emit(claims(parse(tokenize(prose)), frame), {**frame, "prose": prose})``: no channel but the shapes."""
    prose = test_brief.prose_of("age_band")
    trees = parse.parse(tokens.tokenize(prose, AGE), lexicon.seed())
    parts = emit.emit(claims.claims(trees, AGE), {**AGE, "prose": prose})
    assert parts["premises"] == brief.reading(prose, AGE["inputs"])["premises"]
    assert parts["frame"]["raises"] == ["ValueError"] and parts["domain"] is None


def test_every_seed_operator_is_an_operation_and_the_root_changes_iff_an_entry_does():
    seed = lexicon.seed()
    assert all(e.operator is None or e.operator.label is None or e.operator.label in operators.OPERATIONS for e in seed.entries)
    assert seed.root() == lexicon.seed().root()
    entries = list(seed.entries)
    changed = lexicon.Entry(entries[0].form, entries[0].decomposition, entries[0].operator, ("curated:changed",))
    assert lexicon.Lexicon([changed, *entries[1:]]).root() != seed.root()
    assert lexicon.Lexicon(list(reversed(entries))).root() == seed.root()
    with pytest.raises(ValueError):
        lexicon.Lexicon([entries[0], entries[0]])


# ── The standing proof obligations ───────────────────────────────────────────────────────────────────────────────

def _claim(predicate: object) -> Claim:
    return Claim(predicate, "rule", (0, 0))


def _rule_keys(prose: str, frame: dict = AGE) -> list:
    reading = read(prose, frame)
    assert reading.premises is not None, reading.refused
    return [claim_key(c) for c in reading.claims if c.commitment == "rule"]


def test_argument_swap_gives_different_claim_keys():
    a, b = Var("used", "int"), Var("included", "int")
    above = frozenset({1})
    assert claim_key(_claim(Comparison(a, b, above))) != claim_key(_claim(Comparison(b, a, above)))
    twelve = Comparison(Var("age", "int"), Literal(12, "int"), frozenset({-1, 0}))
    assert claim_key(_claim(Comparison(Var("age", "int"), Literal(12, "int"), above))) != claim_key(_claim(twelve))
    swapped = _rule_keys("0 through 12 is 'teen', 13 through 19 is 'child'.")
    assert set(swapped).isdisjoint(_rule_keys("0 through 12 is 'child', 13 through 19 is 'teen'."))


def test_clause_order_gives_different_claim_keys():
    child = Conjunction((Comparison(Var("age", "int"), Literal(12, "int"), frozenset({-1, 0})),))
    adult = Conjunction((Comparison(Var("age", "int"), Literal(13, "int"), frozenset({0, 1})),))
    assert claim_key(_claim(Conditional(child, adult))) != claim_key(_claim(Conditional(adult, child)))
    returns = Outcome(Literal("child", "str"))
    assert claim_key(_claim(Conditional(child, returns))) != claim_key(_claim(Conditional(child, Refusal(Literal("child", "exception")))))
    first = _rule_keys("If the age is at most 12, the result is 'child'. Otherwise, the result is 'adult'.")
    second = _rule_keys("If the age is at most 12, the result is 'adult'. Otherwise, the result is 'child'.")
    assert set(first).isdisjoint(second)


def test_the_same_meaning_gives_the_same_claim_key_whatever_names_its_rule():
    """A sign word names a rule but is not in its predicate: "a negative age" and "an age below 0" are one claim."""
    signed = read("A negative age is refused with ValueError.", AGE)
    below = read("If the age is below 0, it is refused with ValueError.", AGE)
    assert [r["id"] for r in signed.premises["rules"]] == ["negative"] and [r["id"] for r in below.premises["rules"]] == ["r1"]
    assert [c.provenance for c in signed.claims] == [{"sign": "negative"}] and [c.provenance for c in below.claims] == [{}]
    assert _rule_keys("A negative age is refused with ValueError.") == _rule_keys("If the age is below 0, it is refused with ValueError.")
    assert _rule_keys("If the age is not at most 12, the result is 'x'.") == _rule_keys("If the age is above 12, the result is 'x'.")


def test_the_same_input_gives_the_same_trace_hash():
    prose = test_brief.prose_of("age_band")
    first, second = read(prose, AGE), read(prose, AGE)
    assert first.trace == second.trace and trace_hash(first) == trace_hash(second)
    assert json.loads(json.dumps(first.trace)) == first.trace
    assert trace_hash(read(prose.replace("65", "66"), AGE)) != trace_hash(first)
    assert first.trace["lexicon"] == lexicon.seed().root() and first.trace["tokens"] > 0

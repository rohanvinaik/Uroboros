"""The CODE basis, L0 of GSE for code (uroboros.semantics.basis; docs/ARCHITECTURE.md, item 11)."""

from __future__ import annotations

import itertools
import math
import os
import subprocess
import sys

import pytest

from uroboros.semantics import basis

# A change to this digest is a versioned migration of the basis: bump basis.VERSION with it, never alone.
PINNED = "b2f9e775122830ce7afadd53a5092fc78362eb93fadd7625619ef412a8e522ed"
REQUIRED_BIPOLAR = {
    "IDENTITY": ("SAME", "OTHER"),
    "MEMBERSHIP": ("INSIDE", "OUTSIDE"),
    "ORDER": ("GREATER", "LESS"),
    "OUTCOME": ("RETURN", "RAISE"),
    "TRUTH": ("TRUE", "FALSE"),
    "SEQUENCE": ("BEFORE", "AFTER"),
    "END": ("FIRST", "LAST"),
    "INCLUSION": ("WITH", "WITHOUT"),
    "CASE": ("UPPER", "LOWER"),
}
REQUIRED_UNIPOLAR = {
    "VALUE", "NUMBER", "TEXT", "CHARACTER", "DIGIT", "LETTER", "SPACE", "COLLECTION", "ELEMENT", "KEY", "PAIR", "NONE",
    "READ", "MUTATE", "CALL", "TRANSFORM", "SPLIT", "JOIN", "STRIP", "SORT", "MERGE", "COUNT", "SUM",
    "MUST", "CAN", "IF", "NOT",
}
POLES = {pole for pair in basis.BIPOLAR.values() for pole in pair}
PAIRED = {frozenset(pair) for pair in basis.BIPOLAR.values()}
LEVELS = basis.HIERARCHY["QUANTITY"]


def unit(prime: str, value: frozenset = basis.POSITIVE) -> dict:
    """The vector of one prime under one Value."""
    return basis.vector({prime: value})


def tables() -> tuple:
    """Fresh copies of the module's tables, for mutation."""
    return (basis.VERSION, dict(basis.BANKS), dict(basis.BIPOLAR), dict(basis.HIERARCHY), basis.STEPS)


def renamed(prime: str) -> tuple:
    """The tables with one prime renamed wherever it occurs."""
    version, banks, bipolar, hierarchy, steps = tables()

    def swap(names: tuple) -> tuple:
        return tuple(name + "_X" if name == prime else name for name in names)

    return (version, {k: swap(v) for k, v in banks.items()}, {k: swap(v) for k, v in bipolar.items()},
            {(k + "_X" if k == prime else k): v for k, v in hierarchy.items()}, swap(steps))


# ── The tables ───────────────────────────────────────────────────────────────────────────────────────────────────


def test_the_basis_has_eight_banks_and_every_prime_belongs_to_exactly_one():
    members = [prime for primes in basis.BANKS.values() for prime in primes]
    assert len(basis.BANKS) == basis.N_BANKS == 8
    assert len(members) == len(set(members)) == len(basis.PRIMES)
    assert set(members) == basis.PRIMES


def test_the_required_bipolar_dimensions_and_unipolar_primes_exist():
    assert {d: basis.BIPOLAR[d] for d in REQUIRED_BIPOLAR} == REQUIRED_BIPOLAR
    assert REQUIRED_UNIPOLAR <= basis.PRIMES - POLES


def test_both_poles_of_a_dimension_sit_in_one_bank():
    home = {prime: name for name, primes in basis.BANKS.items() for prime in primes}
    assert all(home[pos] == home[neg] for pos, neg in basis.BIPOLAR.values())


def test_the_quantity_hierarchy_is_gses_seven_middle_anchored_levels_over_a_prime_base():
    assert LEVELS == ("NONE", "FEW", "SOME", "MIDDLE", "MORE", "MANY", "ALL")
    assert "QUANTITY" in basis.PRIMES and set(basis.STEPS) <= set(basis.BANKS["QUANTITY"])


@pytest.mark.parametrize("bad", [
    lambda b, p, h, s: ({**b, "DATUM": b["DATUM"] + ("SUM",)}, p, h, s),                        # a prime in two banks
    lambda b, p, h, s: ({k: v for k, v in b.items() if k != "OUTCOME"}, p, h, s),              # seven banks
    lambda b, p, h, s: ({**b, "DATUM": b["DATUM"] + ("SAME",), "RELATION": b["RELATION"][1:]}, p, h, s),  # split poles
    lambda b, p, h, s: (b, {**p, "PARITY": ("EVEN", "ODD")}, h, s),                            # poles not primes
    lambda b, p, h, s: (b, {**p, "SELF": ("SAME", "VALUE")}, h, s),                            # a pole of two dimensions
    lambda b, p, h, s: ({**b, "ACTION": tuple(f"A{i}" for i in range(33))}, p, h, s),          # over capacity
    lambda b, p, h, s: (b, p, {"QUANTITY": ("FEW", "MANY")}, s),                              # no middle
    lambda b, p, h, s: (b, p, {"QUANTITY": tuple(f"L{i}" for i in range(9))}, s),             # wider than the steps
    lambda b, p, h, s: (b, p, {"AMOUNT": ("LOW", "MID", "HIGH")}, s),                         # base not a prime
])
def test_a_malformed_table_is_refused(bad):
    version, *rest = tables()
    with pytest.raises(ValueError):
        basis._fingerprint(version, *bad(*rest))


# ── The geometry ─────────────────────────────────────────────────────────────────────────────────────────────────


def test_distinct_primes_have_cosine_exactly_zero():
    vectors = {prime: unit(prime) for prime in basis.PRIMES}
    for a, b in itertools.combinations(sorted(basis.PRIMES), 2):
        if frozenset((a, b)) not in PAIRED:
            assert basis.similarity(vectors[a], vectors[b]) == 0.0, (a, b)


@pytest.mark.parametrize("dimension", sorted(basis.BIPOLAR))
def test_a_dimensions_poles_have_cosine_exactly_minus_one(dimension):
    positive, negative = basis.BIPOLAR[dimension]
    assert basis.similarity(unit(positive), unit(negative)) == -1.0
    assert unit(negative) == unit(positive, basis.NEGATIVE)
    assert unit(positive) == unit(negative, basis.NEGATIVE)


@pytest.mark.parametrize("prime", sorted(basis.PRIMES))
def test_each_prime_owns_one_balanced_partition_of_its_bank(prime):
    bank = list(basis.BANKS).index(next(name for name, primes in basis.BANKS.items() if prime in primes))
    vector = unit(prime)
    assert len(vector) == basis.PARTITION and sum(vector.values()) == 0
    assert all(bank * basis.BANK_DIMS <= i < (bank + 1) * basis.BANK_DIMS for i in vector)
    assert max(vector) - min(vector) == basis.PARTITION - 1
    assert basis.similarity(vector, vector) == 1.0


def test_every_prime_weighs_the_same_whatever_its_bank():
    for big, small in [("SUM", "NONE"), ("QUANTITY", "LAST"), ("TRUE", "VALUE")]:
        both = basis.vector({big: basis.POSITIVE, small: basis.POSITIVE})
        assert math.isclose(basis.similarity(both, unit(big)), 1 / math.sqrt(2))
        assert basis.similarity(both, unit(big)) == basis.similarity(both, unit(small))


def test_similarity_of_an_empty_vector_is_zero():
    assert basis.similarity({}, unit("SAME")) == basis.similarity({}, {}) == 0.0


# ── Values ───────────────────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("value", [basis.ORTHOGONAL, basis.UNKNOWN, frozenset({-1, 1}), frozenset({0, 1})])
def test_only_a_nonzero_singleton_contributes(value):
    assert unit("SAME", value) == {} == unit("SUM", value)


def test_a_negative_value_flips_a_unipolar_prime():
    assert unit("SUM", basis.NEGATIVE) == {i: -s for i, s in unit("SUM").items()}


def test_values_given_to_one_dimension_meet():
    assert basis.vector({"SAME": basis.POSITIVE, "OTHER": basis.NEGATIVE}) == unit("SAME")
    assert basis.vector({"SAME": basis.UNKNOWN, "OTHER": basis.POSITIVE}) == unit("OTHER")
    assert basis.vector({"SAME": frozenset({0, 1}), "OTHER": frozenset({0, 1})}) == {}  # meet {0}: orthogonal


@pytest.mark.parametrize("decomposition", [
    {"SAME": basis.POSITIVE, "OTHER": basis.POSITIVE},
    {"SAME": basis.ORTHOGONAL, "OTHER": basis.NEGATIVE},
    {"TRUE": basis.NEGATIVE, "FALSE": basis.NEGATIVE},
])
def test_values_with_no_common_value_are_a_conflict(decomposition):
    with pytest.raises(basis.Conflict):
        basis.vector(decomposition)


def test_meet_intersects_and_refuses_an_empty_intersection():
    assert basis.meet(basis.UNKNOWN, frozenset({0, 1})) == frozenset({0, 1})
    assert basis.meet(frozenset({0, 1}), frozenset({-1, 0})) == basis.ORTHOGONAL
    with pytest.raises(basis.Conflict):
        basis.meet(basis.POSITIVE, basis.NEGATIVE)


@pytest.mark.parametrize("value", [frozenset(), 1, {1}, frozenset({2}), frozenset({True}), frozenset({1.0}), [1], "1"])
def test_a_value_that_is_not_a_ternary_domain_is_refused(value):
    with pytest.raises(ValueError):
        basis.vector({"SAME": value})


@pytest.mark.parametrize("key", ["IDENTITY", "same", "ALL", "MIDDLE", "LENGTH"])
def test_a_key_that_is_not_a_prime_is_refused(key):
    with pytest.raises(ValueError):
        basis.vector({key: basis.POSITIVE})


# ── The hierarchy ────────────────────────────────────────────────────────────────────────────────────────────────


def test_a_level_is_the_base_with_signed_steps_out_to_its_distance():
    assert basis.level("QUANTITY", "MIDDLE") == {"QUANTITY": basis.POSITIVE, **dict.fromkeys(basis.STEPS, basis.ORTHOGONAL)}
    assert basis.level("QUANTITY", "ALL") == {"QUANTITY": basis.POSITIVE, **dict.fromkeys(basis.STEPS, basis.POSITIVE)}
    assert basis.level("QUANTITY", "FEW") == {"QUANTITY": basis.POSITIVE, "HIER_1": basis.NEGATIVE,
                                              "HIER_2": basis.NEGATIVE, "HIER_3": basis.ORTHOGONAL}


def test_each_levels_nearest_level_is_adjacent_and_the_ends_are_opposed():
    vectors = [basis.vector(basis.level("QUANTITY", name)) for name in LEVELS]
    for i, v in enumerate(vectors):
        nearest = max((basis.similarity(v, w), j) for j, w in enumerate(vectors) if j != i)
        assert abs(nearest[1] - i) == 1, LEVELS[i]
    assert basis.similarity(vectors[0], vectors[-1]) < 0


def test_a_levels_vector_lies_in_the_quantity_bank():
    bank = list(basis.BANKS).index("QUANTITY")
    for name in LEVELS:
        assert all(i // basis.BANK_DIMS == bank for i in basis.vector(basis.level("QUANTITY", name)))


def test_two_different_levels_conflict_rather_than_narrow():
    for a, b in itertools.combinations(LEVELS, 2):
        first, second = basis.level("QUANTITY", a), basis.level("QUANTITY", b)
        with pytest.raises(basis.Conflict):
            for step in basis.STEPS:
                basis.meet(first[step], second[step])


def test_the_level_none_is_not_the_datum_none():
    assert basis.vector(basis.level("QUANTITY", "NONE")) != unit("NONE")
    assert basis.similarity(basis.vector(basis.level("QUANTITY", "NONE")), unit("NONE")) == 0.0


@pytest.mark.parametrize("scale, name", [("QUANTITY", "EVERY"), ("INTENSITY", "VERY"), ("QUANTITY", "VALUE")])
def test_an_unknown_scale_or_level_is_refused(scale, name):
    with pytest.raises(ValueError):
        basis.level(scale, name)


# ── The fingerprint ──────────────────────────────────────────────────────────────────────────────────────────────


def test_the_fingerprint_is_pinned_and_recomputes_from_the_tables():
    assert basis.FINGERPRINT == PINNED == basis._fingerprint(*tables())
    assert basis.VERSION == "code-basis/1"


@pytest.mark.parametrize("prime", sorted(basis.PRIMES))
def test_the_fingerprint_changes_when_any_prime_changes(prime):
    assert basis._fingerprint(*renamed(prime)) != basis.FINGERPRINT


def test_the_fingerprint_changes_with_the_order_and_content_that_decide_a_vector():
    version, banks, bipolar, hierarchy, steps = tables()
    moved = dict(reversed(list(banks.items())))
    reordered = {**banks, "ACTION": banks["ACTION"][::-1]}
    flipped = {**bipolar, "ORDER": ("LESS", "GREATER")}
    relevelled = {"QUANTITY": ("NONE", "FEW", "SOME", "HALF", "MORE", "MANY", "ALL")}
    for changed in [("code-basis/2", banks, bipolar, hierarchy, steps), (version, moved, bipolar, hierarchy, steps),
                    (version, reordered, bipolar, hierarchy, steps), (version, banks, flipped, hierarchy, steps),
                    (version, banks, bipolar, relevelled, steps), (version, banks, bipolar, hierarchy, steps[::-1])]:
        assert basis._fingerprint(*changed) != basis.FINGERPRINT


@pytest.mark.parametrize("seed", ["0", "1"])
def test_the_basis_is_deterministic_across_processes(seed):
    probe = ("from uroboros.semantics import basis; "
             "print(basis.FINGERPRINT, sorted(basis.vector(basis.level('QUANTITY', 'FEW')).items())[:4])")
    env = {**os.environ, "PYTHONHASHSEED": seed}
    out = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, env=env, check=True).stdout
    here = f"{basis.FINGERPRINT} {sorted(basis.vector(basis.level('QUANTITY', 'FEW')).items())[:4]}"
    assert out.strip() == here


def test_a_vector_is_independent_of_the_decompositions_order_and_ascends_by_index():
    one = basis.vector({"SUM": basis.POSITIVE, "LAST": basis.NEGATIVE})
    other = basis.vector({"LAST": basis.NEGATIVE, "SUM": basis.POSITIVE})
    assert list(one.items()) == list(other.items()) and list(one) == sorted(one)

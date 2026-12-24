"""The registers beyond the first (docs/ARCHITECTURE.md, item 11): what each reads where the brief reader refused.

Three obligations, register by register:

- Every harvested input the brief reader refuses reads exactly as the brief reader reads it, except the ones a
  register now reads, each pinned here with what it reads (``REGISTERED``): a later register that changes an
  unrelated case fails.
- What a register reads on an example brief agrees with the example's authored premises: relations by evaluating
  both over each other's derived teaching sample, through ``premises.decide_records`` in the sandbox, in both
  directions; never vacuously (the reading must decide some point of the authored sample).
- The register's own rules, and the standing proof obligations, now that prose can state them.

Agreement, two criteria (the integrator, 2026-11-12). A whole brief, or a sentence that defines the function's value,
agrees both ways: over each side's derived teaching sample the other side's premises contradict nothing, and it
decides some point (``agreement``). A sentence that states only part of a function, such as one refusal, agrees where
it speaks: wherever its condition holds the authored premises give its outcome, and wherever it does not it is silent,
so another sentence's refusal and the closure of a whole brief do not count against it (``refusal_agreement``). Every
check has a control: a deliberate misreading the same check refutes.

The authored premises are evaluated through the public path: a copy of the example's form whose premises record
their author, confirmed by this test as an independent confirmer (``premises.confirm``). The examples on disk are
never changed.
"""

from __future__ import annotations

import ast
import collections
import copy
import json

import pytest

from tests import test_brief
from tests.test_semantics_parity import CASES, EXAMPLE_CASES
from uroboros.harness import brief, contract, entail, premises, teaching
from uroboros.semantics import claims as claims_module
from uroboros.semantics import emit
from uroboros.semantics.claims import claim_key
from uroboros.semantics.predicates import Arithmetic
from uroboros.semantics.read import read

BILL = {"used": "int", "included": "int"}
INCOME = {"income": "int", "allowance": "int"}
FOUR = {"used": "int", "included": "int", "rate_cents": "int", "base_cents": "int"}
MONEY = {"amount_cents": "int", "basis_points": "int"}
EXCESS = test_brief.prose_of("excess_units")
TOTAL = test_brief.prose_of("total_cents")
PERCENT = test_brief.prose_of("percent_of")
CHECKSUM = test_brief.prose_of("isbn_checksum")
VALID = test_brief.prose_of("is_valid_isbn10")
DURATION = test_brief.prose_of("parse_duration")
PAIR = test_brief.prose_of("read_pair")

# ── What the registers read where the brief reader refused ───────────────────────────────────────────────────────
# prose -> (outcome, refused [(span, why)], relations' holds, the domain its claims state). Every other harvested
# refusal is unchanged.
REGISTERED = {
    # two_inputs
    "If used is above included, the result is 1.": ("read", [], ["SILENT if used <= included else result == 1"], None),
    "If the income is not greater than the allowance, the result is 0.": ("read", [], ["SILENT if income > allowance else result == 0"], None),
    "The result is zero when the income is below the allowance.": ("read", [], ["SILENT if income >= allowance else result == 0"], None),
    # two_inputs, domains and arithmetic: the whole billing brief reads
    EXCESS: ("read", [], ["result == len(range(max(1, included + 1), used + 1))", "SILENT if used > included else result == 0"], "used >= 0 and included >= 0"),
    # domains: a domain alone states no outcome
    "Both inputs are nonnegative integers.": ("refused", [("Both inputs are nonnegative integers.", "no_rule")], [], "used >= 0 and included >= 0"),
    # discourse: the invoice is defined, but no statement uses it (it is never said to be the result)
    TOTAL: ("refused", [
        ("The invoice is the base fee plus the metered charge", "definition_unused"),
        ("The open charge is the price at rate_cents for each excess unit", "no_outcome"),
        ("The lower function computes excess_units(used, included)", "no_outcome"),
        ("The base fee is independent of the metered charge", "no_outcome"),
    ], [], "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"),
    # domains, arithmetic and discourse: the whole brief reads, each sentence by a check
    PERCENT: ("read", [], [
        "result == (1 if (amount_cents * basis_points) >= 0 else -1) * ((2 * abs((amount_cents * basis_points)) + 10000) // (2 * 10000))",
        "isinstance(result, int) and not isinstance(result, bool)",
    ], "basis_points >= 0"),
    # transforms: the length sentence reads; the weighted sum is a pattern ("and so on") no register reads
    CHECKSUM: ("refused", [
        ("Takes the ten characters of an ISBN-10 (hyphens already removed) and returns the weighted sum", "heading_bears"),
        ("the first character times 10, the second times 9, and so on down to the tenth character times 1, each character's value read by isbn_digit with last=True only for the tenth character", "no_outcome"),
    ], [], None),
    # discourse: a reference no definition answers
    "If age is 5, the result is the sum.": ("refused", [("the sum", "reference_unresolved")], [], None),
    DURATION: ("refused", [
        ("the total number", "reference_unresolved"),
        ("The text is one or more parts, each a run of ASCII digits 0-9 followed by a unit letter", "heading_bears"),
        ("h (hours, 3600 seconds), m (minutes, 60 seconds), s (seconds)", "no_outcome"),
        ("Each unit appears at most once, and units appear in the order h, m, s", "no_outcome"),
        ("No spaces, signs, or other characters are allowed, and the unit letters are lowercase only", "quantifier"),
        ("Anything else", "complement_of_unread"),
    ], [], None),
    # discourse: the procedure ("Removes every hyphen from text and …") reads where isbn_checksum is declared; with no
    # functions declared, its condition names nothing
    VALID: ("refused", [
        ("the result's checksum (isbn_checksum) is divisible by 11", "subject_unread"),
        ("It returns False", "consequent_unattached"),
        ("never raises", "modal"),
        ("for any text that is not a well-formed ISBN-10 (wrong length, bad characters, X in the wrong place); isbn_checksum refuses exactly those with ValueError", "no_outcome"),
    ], [], None),
    # transforms: "A line without '='" reads; "with nothing before it" (an anaphor, and "nothing") does not
    PAIR: ("refused", [
        ("One line read as a key and its value", "heading_bears"),
        ("split at the first '=', each side stripped of surrounding spaces", "no_outcome"),
        ("with nothing before it", "subject_unread"),
    ], [], None),
}


def _account(reading: object) -> tuple:
    relations = [r["holds"] for r in (reading.premises or {}).get("relations", [])]
    refused = [(r["span"], r["why"]) for r in reading.refused]
    return ("read" if reading.premises is not None else "refused", refused, relations, emit.domain(list(reading.claims)))


REFUSED = [(prose, inputs) for prose, inputs, raises in CASES if not raises and brief.reading(prose, inputs)["outcome"] == "refused"]
REFUSED += [(prose, inputs) for _, prose, inputs, _ in EXAMPLE_CASES]


@pytest.mark.parametrize(("prose", "inputs"), REFUSED, ids=[f"refused{n}" for n in range(len(REFUSED))])
def test_a_refused_input_reads_as_the_brief_reader_reads_it_unless_a_register_reads_it(prose, inputs):
    reading = read(prose, {"inputs": inputs, "functions": []})
    if prose in REGISTERED:
        assert _account(reading) == REGISTERED[prose]
        return
    account = brief.reading(prose, inputs)
    assert (reading.premises, list(reading.refused), list(reading.non_bearing)) == (account["premises"], account["refused"], account["non_bearing"])


def test_every_registered_reading_is_of_a_harvested_input():
    assert set(REGISTERED) <= {prose for prose, _ in REFUSED}


# ── The eight briefs, with every register ────────────────────────────────────────────────────────────────────────
# function -> refusal codes left (empty: it reads).
TABLE = {
    "age_band": {},
    "parse_duration": {"complement_of_unread": 1, "heading_bears": 1, "no_outcome": 2, "quantifier": 1, "reference_unresolved": 1},
    "isbn_digit": {"parenthetical": 1, "range_not_numeric": 1, "subject_unread": 1},
    "isbn_checksum": {"heading_bears": 1, "no_outcome": 1},  # transforms reads "not exactly ten characters"
    "is_valid_isbn10": {"anaphor_ambiguous": 1, "consequent_unattached": 1, "modal": 1, "no_outcome": 1},  # the procedure reads; "those" has two antecedents
    "percent_of": {},  # reads whole: domains, arithmetic, discourse (definition, rounding, unit, permissions, exactness)
    "read_pair": {"heading_bears": 1, "no_outcome": 1, "subject_unread": 1},
    "read_settings": {"no_outcome": 2, "subject_unread": 2},
    "merge_ranges": {"heading_bears": 1, "no_outcome": 4, "subject_unread": 1},
    "slugify": {"modal": 1, "no_outcome": 2, "quantifier": 1},
    "excess_units": {},  # reads whole: arithmetic the count, two_inputs "At or below the allowance", domains the last
    "total_cents": {"definition_unused": 1, "no_outcome": 3},  # domains reads its domain; discourse finds the invoice unused
}


def _table(registers: tuple | None) -> dict:
    out = {}
    for name, prose, inputs, functions in EXAMPLE_CASES:
        frame = {"inputs": inputs, "functions": functions, **({} if registers is None else {"registers": registers})}
        out[name] = dict(sorted(collections.Counter(r["why"] for r in read(prose, frame).refused).items()))
    return out


def test_the_eight_briefs_read_and_refuse_as_the_table_says():
    assert _table(None) == TABLE


def test_each_register_only_removes_refusals_from_the_first_registers_table():
    first, now = _table(()), _table(None)
    assert first["excess_units"] == {"domain": 1, "operand_not_constant": 1, "outcome_not_literal": 1}
    assert first["total_cents"] == {"domain": 1, "no_outcome": 4}
    discourse = {"reference_unresolved", "definition_unused", "anaphor_ambiguous"}  # a refusal made precise, in place of another
    for name in first:
        assert all(now[name].get(code, 0) <= count for code, count in first[name].items()), name
        assert set(now[name]) - discourse <= set(first[name]), name
        assert sum(now[name].values()) <= sum(first[name].values()), name


# ── Agreement with the authored premises ─────────────────────────────────────────────────────────────────────────

AUTHOR = {"kind": "person", "model": None, "call": "the example's author"}
CONFIRMER = {"kind": "person", "model": None, "call": "tests/test_semantics_registers.py"}


def _known(form: dict, qualname: str, given: dict, domain: str | None) -> dict:
    """A copy of ``form`` whose function holds ``given`` premises and ``domain``, every function's premises recorded
    as authored by the example's author and confirmed by this test: ``known``, so the deciders and teaching read them,
    and a function another applies is read through its own premises."""
    form = copy.deepcopy(form)
    for name in contract.call_order(form):
        node = contract._find(form, name)[0]
        if "premises" not in node:
            continue
        held = given if name == qualname else node["premises"]
        node["premises"] = {**{k: v for k, v in held.items() if k not in ("confirmation", "status")}, "status": "proposed", "authored": AUTHOR}
        if name == qualname and domain is None:
            node.pop("domain", None)
        elif name == qualname:
            node["domain"] = domain
        code, form = premises.confirm(form, name, "the semantics test", CONFIRMER)
        assert code == "confirmed" and premises.state(form, name) == "known", (name, code)
    return form


def _records(taught: dict, function: str) -> list:
    """The outcome-bearing points of a teaching set as junction records."""
    out = []
    for test in taught["tests"]:
        for case in test["cases"]:
            if "value" not in case and "raises" not in case:
                continue
            call = case["call"]
            text = f"{function}({', '.join([*call['args'], *(f'{k}={v}' for k, v in call['kwargs'].items())])})"
            observed = {"raises": case["raises"]} if "raises" in case else {"returns": case["value"]}
            out.append({"id": f"r{len(out)}", "call": text, "observed": observed})
    return out


def _decided(form: dict, qualname: str, records: list) -> dict:
    """The verdicts at the records; none when there are none (premises that only state properties, such as a refusal
    sentence read alone, define no value, so their teaching set has no outcome to decide)."""
    if not records:
        return {}
    code, judged = premises.decide_records(form, qualname, records)
    assert code == "checked", code
    return judged


def agreement(path: str, qualname: str, given: dict, domain: str | None = None) -> dict:
    """``given`` premises against the example's authored ones, both ways over each other's teaching sample: the
    verdicts of each side's premises at the other's points, and how many authored points ``given`` decides."""
    form = json.loads((test_brief.EXAMPLES / path).read_text())
    node = contract._find(form, qualname)[0]
    authored = _known(form, qualname, node["premises"], node.get("domain"))
    ours = _known(form, qualname, given, domain if domain is not None else node.get("domain"))
    function = node["function"]
    at_authored = _decided(ours, qualname, _records(teaching.derive(authored, qualname), function))
    taught = teaching.derive(ours, qualname)
    at_ours = _decided(authored, qualname, _records(taught, function)) if isinstance(taught, dict) else {}
    ids = {r["id"] for r in [*given.get("rules", []), *given.get("relations", [])]}
    return {
        "ours_at_authored": collections.Counter(j["verdict"].rpartition(":")[0] or j["verdict"] for j in at_authored.values()),
        "authored_at_ours": collections.Counter(j["verdict"].rpartition(":")[0] or j["verdict"] for j in at_ours.values()),
        "decided": sum(1 for j in at_authored.values() if j["verdict"] == "entailed" and ids & set(j["by"])),
    }


def _agrees(result: dict) -> bool:
    bad = ("contradicts:rule", "contradicts:relation", "spec_conflict", "cannot_tell")
    return result["decided"] > 0 and not any(result["ours_at_authored"][b] or result["authored_at_ours"][b] for b in bad)


def _emitted(prose: str, inputs: dict, keep) -> dict:
    """The premises ``emit`` gives the claims ``keep`` selects from a reading of ``prose``, without ``results`` (the
    closure belongs to a whole brief, never to a part of it)."""
    reading = read(prose, {"inputs": inputs, "functions": []})
    chosen = [c for c in reading.claims if keep(c)]
    parts = emit.emit(chosen, {"inputs": inputs, "functions": [], "prose": prose})
    assert parts["premises"] is not None, parts["refused"]
    return {k: v for k, v in parts["premises"].items() if k != "results"}


@pytest.fixture(scope="module")
def excess_agreement() -> tuple:
    given = _emitted(EXCESS, BILL, lambda c: c.commitment == "rule" and not isinstance(c.predicate.consequent.value, Arithmetic))
    return given, agreement("usage-bill.form.json", "excess_units", given)


def test_two_inputs_reads_the_billing_briefs_allowance_sentence_and_it_agrees_with_the_authored_premises(excess_agreement):
    given, result = excess_agreement
    assert given["relations"] == [{"id": "r1", "when": [], "holds": "SILENT if used > included else result == 0", "clause": "At or below the allowance the result is zero"}]
    assert _agrees(result), result
    assert result["ours_at_authored"]["not_entailed"] > 0  # silent above the allowance, which the brief's first sentence states


def test_the_agreement_check_refutes_a_reading_that_differs():
    """The check is no formality: the same sentence read with the wrong outcome contradicts the authored premises."""
    given = _emitted(EXCESS, BILL, lambda c: c.commitment == "rule")
    wrong = {**given, "relations": [{**given["relations"][0], "holds": "SILENT if used > included else result == 1"}]}
    result = agreement("usage-bill.form.json", "excess_units", wrong)
    assert not _agrees(result) and result["ours_at_authored"]["contradicts:relation"] > 0


# ── two_inputs: its rules ────────────────────────────────────────────────────────────────────────────────────────


def _refused(prose: str, inputs: dict, **frame: object) -> list:
    reading = read(prose, {"inputs": inputs, "functions": [], **frame})  # frame may name functions and registers
    return [(r["span"], r["why"]) for r in reading.refused]


def _holds(prose: str, inputs: dict) -> list:
    reading = read(prose, {"inputs": inputs, "functions": []})
    assert reading.premises is not None, reading.refused
    return [r["holds"] for r in reading.premises["relations"]]


def test_a_comparison_of_two_inputs_is_a_relation_only_where_its_register_is_read():
    assert _refused("If used is above included, the result is 1.", BILL, registers=()) == [("used is above included", "operand_not_constant")]
    assert _holds("If used is above included, the result is 1.", BILL) == ["SILENT if used <= included else result == 1"]
    assert _holds("If used is above included, it is refused with ValueError.", BILL) == ["(raised == 'ValueError') == (used > included)"]
    assert _holds("If used is at least 5 and above included, the result is 1.", BILL) == ["SILENT if not (used >= 5 and used > included) else result == 1"]


def test_an_input_operand_is_never_its_own_subject_and_more_than_one_candidate_is_ambiguous():
    assert _holds("At or below included the result is 0.", BILL) == ["SILENT if used > included else result == 0"]
    four = {"used": "int", "included": "int", "rate_cents": "int", "base_cents": "int"}
    assert _refused("At or below included the result is 0.", four) == [("At or below included", "subject_ambiguous")]
    assert _refused("If name is above age, the result is 1.", {"name": "str", "age": "int"}) == [("name is above age", "constant_type")]


def test_a_word_names_an_input_only_where_the_brief_puts_it_after_that_input_and_only_one():
    named = "The used total is counted. At or below the total the result is 0."
    assert ("At or below the total", "operand_not_constant") not in _refused(named, BILL)
    two = "The used total and the included total are counted. At or below the total the result is 0."
    assert ("At or below the total", "operand_not_constant") in _refused(two, BILL)
    assert _refused("At or below the allowance the result is zero.", BILL) == [("At or below the allowance", "operand_not_constant")]


def test_a_condition_two_inputs_cannot_meet_is_empty_and_a_complement_of_one_is_not_read_yet():
    assert _refused("If used is above included and used is below included, the result is 1.", BILL) == [("used is above included and used is below included", "empty_condition")]
    assert _refused("If used is above included, the result is 1, otherwise the result is 0.", BILL) == [("otherwise the result is 0", "complement_of_relation")]


def test_argument_swap_and_the_same_meaning_over_two_inputs():
    """Swapping the inputs is another contract; "at or below" and "not above" are one."""
    keys = {prose: [claim_key(c) for c in read(prose, {"inputs": BILL}).claims] for prose in (
        "If used is above included, the result is 1.", "If included is above used, the result is 1.",
        "If used is at most included, the result is 1.", "If used is not above included, the result is 1.")}
    first, swapped, at_most, not_above = keys.values()
    assert first != swapped and at_most == not_above and first != at_most


def test_claims_of_two_inputs_are_rules_with_input_operands():
    reading = read("If used is above included, the result is 1.", {"inputs": BILL})
    (claim,) = [c for c in reading.claims if c.commitment == "rule"]
    (comparison,) = claim.predicate.condition.parts
    assert (comparison.lhs.name, comparison.rhs.name, comparison.signs) == ("used", "included", frozenset({1}))
    assert claims_module.claims is not None


# ── domains ──────────────────────────────────────────────────────────────────────────────────────────────────────

_CMP = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}


def _formula(domain: str, qualname: str) -> entail.AllOf:
    """A domain that conjoins comparisons of an input with a constant, as one entail formula."""
    tree = ast.parse(domain, mode="eval").body
    parts = tree.values if isinstance(tree, ast.BoolOp) and isinstance(tree.op, ast.And) else [tree]
    literals = []
    for part in parts:
        assert isinstance(part, ast.Compare) and len(part.ops) == 1 and isinstance(part.left, ast.Name) and isinstance(part.comparators[0], ast.Constant), domain
        literals.append(entail.Literal(f"{qualname}.{part.left.id}", _CMP[type(part.ops[0])], part.comparators[0].value))
    return entail.AllOf(tuple(literals))


def _same_domain(ours: str, authored: str, qualname: str, inputs: dict) -> bool:
    """Mutual entailment of two domains (``entail``, as ``premises._reading`` compares rules)."""
    types = {f"{qualname}.{name}": kind for name, kind in inputs.items()}
    a, b = _formula(ours, qualname), _formula(authored, qualname)
    return all(entail.decide([entail.Premise("given", None, x, "known")], y, types).result == entail.ENTAILED for x, y in ((a, b), (b, a)))


DOMAINS = [("usage-bill.form.json", "excess_units", EXCESS, BILL), ("usage-bill.form.json", "total_cents", TOTAL, FOUR), ("money.form.json", "percent_of", PERCENT, MONEY)]


@pytest.mark.parametrize(("path", "qualname", "prose", "inputs"), DOMAINS, ids=[d[1] for d in DOMAINS])
def test_domains_reads_each_domain_sentence_and_it_is_the_authored_domain(path, qualname, prose, inputs):
    ours = emit.domain(list(read(prose, {"inputs": inputs, "functions": []}).claims))
    authored = contract._find(json.loads((test_brief.EXAMPLES / path).read_text()), qualname)[0]["domain"]
    assert ours is not None and _same_domain(ours, authored, qualname, inputs), (ours, authored)
    assert not _same_domain(ours.replace(">= 0", "> 0"), authored, qualname, inputs)  # the check tells them apart


def test_a_domain_sentence_is_a_domain_only_where_its_register_is_read():
    assert _refused("Both inputs are nonnegative integers.", BILL, registers=()) == [("Both inputs are nonnegative integers", "domain")]
    reading = read("Both inputs are nonnegative integers. If used is above included, the result is 1.", {"inputs": BILL})
    assert reading.domain == "used >= 0 and included >= 0" and reading.premises is not None
    nonzero = read("Ages are nonzero ints. 0 through 12 is 'child'.", {"inputs": {"age": "int"}})
    assert nonzero.domain == "age != 0" and nonzero.premises is not None  # a domain and a rule: the author's to reconcile


def test_a_domain_is_given_only_beside_premises_and_only_for_numbers():
    assert read("Both inputs are nonnegative integers.", {"inputs": BILL}).domain is None  # refused: no_rule
    assert _refused("Names are nonnegative strings. If name is 'a', the result is 1.", {"name": "str"}) == [("Names are nonnegative strings", "constant_type")]
    assert _refused("Both inputs are nonnegative strings.", BILL) == [("Both inputs are nonnegative strings", "type_mismatch")]
    assert _refused("Two inputs are nonnegative ints.", {"age": "int"}) == [("Two inputs are nonnegative ints", "subject_count")]
    reading = read("Ages are positive ints. If age is 5, the result is 1.", {"inputs": {"age": "int"}})
    assert reading.domain == "age > 0"


def test_a_type_sentence_among_statements_is_its_own_statement():
    prose = "If age is 5, the result is 1; ages are nonnegative ints."
    assert _refused(prose, {"age": "int"}, registers=()) == [("ages are nonnegative ints", "no_outcome")]  # the brief reader's
    reading = read(prose, {"inputs": {"age": "int"}})
    assert reading.domain == "age >= 0" and [r["when"] for r in reading.premises["rules"]] == [[["age", "==", 5]]]
    mixed = read("Ages may be large; ages are nonnegative ints.", {"inputs": {"age": "int"}})
    assert [(r["span"], r["why"]) for r in mixed.refused] == [("Ages may be large", "modal")] and emit.domain(list(mixed.claims)) == "age >= 0"


def test_an_input_written_as_its_words_is_that_input_only_where_domains_is_read():
    prose = "Basis points are nonnegative integers. If basis_points is 5, the result is 1."
    assert read(prose, {"inputs": MONEY}).domain == "basis_points >= 0"
    assert read(prose, {"inputs": MONEY, "registers": ()}).refused[0]["why"] == "no_outcome"
    assert [r["why"] for r in read("Basis Points are nonnegative integers.", {"inputs": MONEY}).refused] == ["no_outcome"]  # not its spelling


def test_a_heading_is_set_aside_when_its_list_states_a_domain():
    prose = "Inputs: used and included are nonnegative integers. If used is above included, the result is 1."
    reading = read(prose, {"inputs": BILL})
    assert reading.refused == () and reading.domain == "used >= 0 and included >= 0"
    assert list(reading.non_bearing) == [{"span": "Inputs", "why": "heading"}]
    assert _refused(prose, BILL, registers=()) == [("used and included are nonnegative integers", "no_outcome"), ("used is above included", "operand_not_constant")]


# ── arithmetic ───────────────────────────────────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def excess_whole() -> tuple:
    reading = read(EXCESS, {"inputs": BILL, "functions": []})
    return reading, agreement("usage-bill.form.json", "excess_units", reading.premises, reading.domain)


def test_the_billing_brief_reads_whole_and_agrees_with_the_authored_premises_everywhere(excess_whole):
    """Every sentence read: the count (arithmetic), the zero at or below the allowance (two_inputs), the domain
    (domains). Together they decide every point of the authored sample, and the authored premises every point of
    theirs."""
    reading, result = excess_whole
    assert reading.refused == () and reading.domain == "used >= 0 and included >= 0"
    assert [r["holds"] for r in reading.premises["relations"]] == ["result == len(range(max(1, included + 1), used + 1))", "SILENT if used > included else result == 0"]
    assert "results" not in reading.premises and contract._premises_ok(reading.premises, set())
    assert _agrees(result), result
    assert result["ours_at_authored"]["not_entailed"] == 0 and result["ours_at_authored"]["entailed"] > 0


def test_the_agreement_check_refutes_a_count_read_as_a_bare_difference(excess_whole):
    """Read as ``used - included``, the count is negative below the allowance, which the authored premises refute."""
    reading, _ = excess_whole
    first, second = reading.premises["relations"]
    wrong = {**reading.premises, "relations": [{**first, "holds": "result == used - included"}, second]}
    result = agreement("usage-bill.form.json", "excess_units", wrong, reading.domain)
    assert not _agrees(result)


def test_a_count_is_the_number_of_units_from_one_up_to_its_bound_that_stand_so_to_the_other():
    for prose, holds in (
        ("Return the number of used units above the included allowance.", "result == len(range(max(1, included + 1), used + 1))"),
        ("Return the number of used units at or above included.", "result == len(range(max(1, included), used + 1))"),
        ("Return the number of used units below included.", "result == len(range(1, min(used, included - 1) + 1))"),
    ):
        assert _holds(prose, BILL) == [holds], prose
        expression = holds.removeprefix("result == ")
        word = prose.split()[6] if prose.split()[6] != "at" else "at or above"
        test = {"above": lambda u, i: u > i, "at or above": lambda u, i: u >= i, "below": lambda u, i: u < i}[word]
        for used in range(-2, 9):
            for included in range(-3, 9):
                expected = sum(1 for unit in range(1, used + 1) if test(unit, included))
                assert eval(expression, {"len": len, "range": range, "max": max, "min": min}, {"used": used, "included": included}) == expected  # our own rendering, over a grid


def test_terms_are_read_with_their_operators_and_precedence():
    assert _holds("Return used * 2 + 1.", BILL) == ["result == (used * 2) + 1"]
    assert _holds("Return used plus included.", BILL) == ["result == used + included"]
    assert _holds("Return (used + 1) // 2 % 3.", BILL) == ["result == ((used + 1) // 2) % 3"]
    assert _holds("If used is above 5, the result is used minus 5.", BILL) == ["SILENT if used <= 5 else result == used - 5"]
    assert _holds("Return used times included.", BILL) == ["result == used * included"]


def test_a_term_is_read_only_where_its_register_is_read_and_a_literal_alone_is_never_a_fact():
    assert _refused("Return used plus included.", BILL, registers=("two_inputs", "domains")) == [("used plus included", "outcome_not_literal")]
    assert _refused("The result is 5.", BILL) == [("The result is 5", "consequent_unattached")]
    assert _refused("Return name plus 1.", {"name": "str"}) == [("name plus 1", "constant_type")]
    assert _refused("Return used / 2.", BILL) == [("Return used / 2", "division_inexact")]
    after = "0 is 'zero', anything else is 'other', and the result is used plus 1."
    assert _refused(after, {"used": "int"}) == [("the result is used plus 1", "after_complement")]


def test_a_term_outcome_leaves_the_outcomes_open():
    reading = read("If used is 0, the result is 'none'. If used is above 0, the result is used times 2.", {"inputs": {"used": "int"}})
    assert "results" not in reading.premises and [r["id"] for r in reading.premises["rules"]] == ["none"]
    assert [r["holds"] for r in reading.premises["relations"]] == ["SILENT if used <= 0 else result == used * 2"]


def test_a_function_word_after_an_input_never_names_it():
    assert _holds("If used is above 5, the result is used minus 5.", BILL) == ["SILENT if used <= 5 else result == used - 5"]
    assert _refused("The used plus is counted. At or below the plus the result is 0.", BILL)[-1] == ("At or below the plus", "operand_not_constant")


# ── apply ────────────────────────────────────────────────────────────────────────────────────────────────────────

BILLING = {"inputs": FOUR, "functions": ["excess_units", "total_cents"]}
ISBN = {"inputs": {"text": "str"}, "functions": ["isbn_digit", "isbn_checksum", "is_valid_isbn10"]}


def _relations(prose: str, frame: dict) -> dict:
    reading = read(prose, frame)
    assert reading.premises is not None, reading.refused
    return {k: v for k, v in reading.premises.items() if k != "results"}


@pytest.fixture(scope="module")
def invoice_agreement() -> tuple:
    given = _relations("Return base_cents plus excess_units(used, included) times rate_cents.", BILLING)
    return given, agreement("usage-bill.form.json", "total_cents", given)


def test_an_application_is_read_through_the_callees_own_premises_and_agrees(invoice_agreement):
    """The invoice, said in apply's words: read through excess_units's premises in the sandbox, it agrees with the
    authored total_cents both ways, at every point. (The brief's own wording links its names across sentences, which
    no register reads yet.)"""
    given, result = invoice_agreement
    assert [r["holds"] for r in given["relations"]] == ["result == base_cents + (excess_units(used, included) * rate_cents)"]
    assert contract._premises_ok(given, {"excess_units"})
    assert _agrees(result) and result["ours_at_authored"]["not_entailed"] == 0, result


def test_the_agreement_check_refutes_an_application_with_the_wrong_operand():
    wrong = _relations("Return base_cents plus excess_units(used, included) times base_cents.", BILLING)
    assert not _agrees(agreement("usage-bill.form.json", "total_cents", wrong))


def test_the_isbn_briefs_refusal_sentence_read_literally_disagrees_so_it_is_not_read():
    """"isbn_checksum refuses exactly those": read as ``refuses(isbn_checksum, text)`` it would ignore the hyphens the
    brief removes first, and the authored premises refute it. So the anaphor stays refused until the transform is read."""
    given = _relations("If isbn_checksum refuses text, the result is False.", ISBN)
    assert [r["holds"] for r in given["relations"]] == ["SILENT if not refuses(isbn_checksum, text) else result == False"]
    result = agreement("isbn.form.json", "is_valid_isbn10", given)
    assert not _agrees(result) and result["ours_at_authored"]["contradicts:relation"] > 0, result
    assert TABLE["is_valid_isbn10"]["no_outcome"] == 1  # the anaphor's sentence, still refused


def test_an_application_and_a_refusal_are_read_only_where_apply_is_read():
    no_apply = ("two_inputs", "domains", "arithmetic")
    assert _refused("Return excess_units(used, included).", FOUR, functions=["excess_units"], registers=no_apply) == [("excess_units(used, included)", "outcome_not_literal")]
    assert _refused("If isbn_checksum refuses text, the result is False.", {"text": "str"}, functions=["isbn_checksum"], registers=()) == [("isbn_checksum refuses text", "subject_unread")]
    assert _refused("If isbn_checksum refuses text, the result is False.", {"text": "str"}) == [("isbn_checksum refuses text", "subject_unread")]  # undeclared


def test_a_refusal_condition_and_its_negation_and_what_it_leaves():
    assert _holds_in("If isbn_checksum does not refuse text, the result is 1.", ISBN) == ["SILENT if refuses(isbn_checksum, text) else result == 1"]
    assert _holds_in("If isbn_checksum refuses text and text is 'X', the result is 1.", ISBN) == ["SILENT if not (refuses(isbn_checksum, text) and text == 'X') else result == 1"]
    assert _refused("If isbn_checksum refuses text, the result is 1, otherwise the result is 2.", {"text": "str"}, functions=["isbn_checksum"]) == [("otherwise the result is 2", "complement_of_relation")]
    yes = [claim_key(c) for c in read("If isbn_checksum refuses text, the result is 1.", ISBN).claims]
    no = [claim_key(c) for c in read("If isbn_checksum does not refuse text, the result is 1.", ISBN).claims]
    assert yes != no


def test_an_application_is_a_term_like_any_other():
    assert _holds_in("Return excess_units(used, included) times 2.", BILLING) == ["result == excess_units(used, included) * 2"]
    assert _holds_in("If used is above 0, the result is excess_units(used, 0).", BILLING) == ["SILENT if used <= 0 else result == excess_units(used, 0)"]


def _holds_in(prose: str, frame: dict) -> list:
    return [r["holds"] for r in _relations(prose, frame)["relations"]]


# ── transforms ───────────────────────────────────────────────────────────────────────────────────────────────────

PAIRS = {"functions": ["read_pair", "read_settings"]}


def refusal_agreement(path: str, qualname: str, given: dict) -> dict:
    """A refusal sentence read alone, where it speaks: the authored sample decided by its refusal relation. At an
    authored raise, entailed by it means its condition holds and agrees; refuted by it means its condition does not
    hold, where the sentence says nothing (another sentence's refusal, or the closure of a whole brief). At an
    authored return (or another exception), refuted by it means its condition holds and the authored premises
    disagree. ``{"agrees": n, "disagrees": n}``."""
    form = json.loads((test_brief.EXAMPLES / path).read_text())
    node = contract._find(form, qualname)[0]
    authored = _known(form, qualname, node["premises"], node.get("domain"))
    ours = _known(form, qualname, given, node.get("domain"))
    (relation,) = given["relations"]
    exception = relation["holds"].split("'")[1]
    records = _records(teaching.derive(authored, qualname), node["function"])
    judged = _decided(ours, qualname, records)
    agrees = disagrees = 0
    for record in records:
        verdict = judged[record["id"]]
        mine = relation["id"] in verdict["by"]
        raised = record["observed"].get("raises")
        if raised == exception and verdict["verdict"] == "entailed" and mine:
            agrees += 1
        elif raised != exception and verdict["verdict"].startswith("contradicts") and mine:
            disagrees += 1
    return {"agrees": agrees, "disagrees": disagrees}


def test_transforms_reads_the_checksum_length_sentence_and_it_agrees_where_it_speaks():
    """"Anything that is not exactly ten characters is refused with ValueError": wherever a value is not ten
    characters long, the authored premises refuse it too (they refuse more, by the characters, which another sentence
    says)."""
    given = _emitted(CHECKSUM, {"digits": "str"}, lambda c: c.commitment == "rule")
    assert given["relations"] == [{"id": "r1", "when": [], "holds": "(raised == 'ValueError') == (len(digits) != 10)", "clause": "Anything that is not exactly ten characters is refused with ValueError"}]
    result = refusal_agreement("isbn.form.json", "isbn_checksum", given)
    assert result["agrees"] > 0 and result["disagrees"] == 0, result
    wrong = {**given, "relations": [{**given["relations"][0], "holds": "(raised == 'ValueError') == (len(digits) != 9)"}]}
    assert refusal_agreement("isbn.form.json", "isbn_checksum", wrong)["disagrees"] > 0  # the check tells lengths apart


def test_a_character_outside_a_string_agrees_where_it_speaks():
    given = _relations("If line is without '=', it is refused with ValueError.", {"inputs": {"line": "str"}, **PAIRS})
    assert [r["holds"] for r in given["relations"]] == ["(raised == 'ValueError') == ('=' not in line)"]
    result = refusal_agreement("pairs.form.json", "read_pair", given)
    assert result["agrees"] > 0 and result["disagrees"] == 0, result


def test_hyphens_removed_make_the_isbn_refusal_agree_where_read_literally_it_did_not():
    """The transform the brief's "Removes every hyphen" names: with it, the reading the anaphor would give agrees
    with the authored premises at every point, both ways (without it, it was contradicted)."""
    given = _relations("If isbn_checksum refuses text with every hyphen removed, the result is False.", ISBN)
    assert [r["holds"] for r in given["relations"]] == ["SILENT if not refuses(isbn_checksum, text.replace('-', '')) else result == False"]
    result = agreement("isbn.form.json", "is_valid_isbn10", given)
    assert _agrees(result), result


def test_any_line_of_the_text_read_literally_disagrees_since_the_brief_skips_blank_lines():
    """"as is any line read_pair refuses", over every line of the text, would refuse a text with a blank line that
    the authored premises read (the brief skips blank lines, a sentence before): so the sentence stays refused until
    what it ranges over is read with it. Three texts, each decided as the authored premises' reference gives it."""
    given = _relations("If read_pair refuses any line of text, it is refused with ValueError.", {"inputs": {"text": "str"}, **PAIRS})
    assert [r["holds"] for r in given["relations"]] == ["(raised == 'ValueError') == (any(refuses(read_pair, _line) for _line in text.split('\\n')))"]
    form = json.loads((test_brief.EXAMPLES / "pairs.form.json").read_text())
    node = contract._find(form, "read_settings")[0]
    authored = _known(form, "read_settings", node["premises"], node.get("domain"))
    defined = premises.reference(authored, "read_settings")
    records = []
    for text in ("a=1\n\nb=2", "a=1", "no pair"):
        try:
            observed = {"returns": repr(defined(text))}
        except ValueError:
            observed = {"raises": "ValueError"}
        records.append({"id": f"r{len(records)}", "call": f"read_settings({text!r})", "observed": observed})
    assert records[0]["observed"] == {"returns": "{'a': '1', 'b': '2'}"} and records[2]["observed"] == {"raises": "ValueError"}
    judged = _decided(_known(form, "read_settings", given, node.get("domain")), "read_settings", records)
    assert judged["r0"]["verdict"].startswith("contradicts") and judged["r0"]["by"] == ["r1"]  # the blank line
    assert not judged["r1"]["verdict"].startswith("contradicts") and judged["r2"]["verdict"] == "entailed"  # no value said; the refusal agreed
    assert TABLE["read_settings"] == {"no_outcome": 2, "subject_unread": 2}


def test_lengths_ends_and_transforms_are_terms_and_predicates():
    text, line = {"inputs": {"text": "str"}}, {"inputs": {"line": "str"}}
    assert _holds_in("Return the length of text.", text) == ["result == len(text)"]
    assert _holds_in("Return text with every hyphen removed.", text) == ["result == text.replace('-', '')"]
    assert _holds_in("Return line stripped of surrounding spaces in lowercase.", line) == ["result == line.strip(' ').lower()"]
    assert _holds_in("If the last character of text is 'X', the result is 1.", text) == ["SILENT if text[-1:] != 'X' else result == 1"]
    assert _holds_in("If text is at most 9 characters long, the result is 0.", text) == ["SILENT if len(text) > 9 else result == 0"]
    assert _holds_in("If text is containing '-', the result is 0.", text) == ["SILENT if '-' not in text else result == 0"]


def test_an_end_character_is_a_slice_so_an_empty_string_has_none():
    for value, last in (("", ""), ("a", "a"), ("ab", "b")):
        assert value[-1:] == last  # the rendering's own semantics: "the last character" of "" is no character


def test_transforms_are_read_only_where_their_register_is_read():
    no_transforms = ("two_inputs", "domains", "arithmetic", "apply")
    assert _refused("Anything that is not exactly ten characters is refused with ValueError.", {"digits": "str"}, registers=no_transforms) == [("Anything that is not exactly ten characters", "subject_unread")]
    assert _refused("If digits is exactly ten characters, the result is 1.", {"digits": "str"}, registers=no_transforms) == [("digits is exactly ten characters", "operand_not_constant")]
    assert _refused("If line is without '=', the result is 1.", {"line": "str"}, registers=no_transforms) == [("line is without '='", "subject_unread")]


def test_anything_binds_the_one_input_with_a_length_and_refuses_otherwise():
    assert _refused("Anything that is not exactly ten characters is refused with ValueError.", {"a": "str", "b": "str"}) == [("Anything that is not exactly ten characters", "subject_ambiguous")]
    assert _refused("Anything that is not exactly ten characters is refused with ValueError.", {"n": "int"}) == [("Anything that is not exactly ten characters", "subject_type")]
    assert _refused("If n is exactly ten characters, the result is 1.", {"n": "int"}) == [("n is exactly ten characters", "constant_type")]


# ── discourse ────────────────────────────────────────────────────────────────────────────────────────────────────

MONEY_FRAME = {"inputs": MONEY, "functions": ["percent_of"]}


@pytest.fixture(scope="module")
def portion_agreement() -> tuple:
    reading = read(PERCENT, MONEY_FRAME)
    chosen = [c for c in reading.claims if c.commitment == "obligation" and c.provenance.get("bound")]
    given = {k: v for k, v in emit.emit(chosen, {**MONEY_FRAME, "prose": PERCENT})["premises"].items() if k != "results"}
    return reading, chosen, given, agreement("money.form.json", "percent_of", reading.premises, reading.domain)


def test_the_percent_brief_reads_whole_and_agrees_with_the_authored_premises_both_ways(portion_agreement):
    """Every sentence read: the portion (S1) is S3's exact portion, rounded as S3's rounding sentence says; S2's unit
    equation checked against that formula; S4's permission against the domain; S5's exactness an obligation, its
    "integer arithmetic only" an unexpressed entry. Together they agree with the authored premises at every point of
    each side's sample."""
    reading, (claim,), _given, result = portion_agreement
    assert reading.refused == () and reading.domain == "basis_points >= 0"
    assert claim.provenance == {"bound": {"portion": "exact portion", "rounding": "half_away, to the nearest cent"}}
    assert reading.premises["unexpressed"] == [{"clause": "integer arithmetic only, never a float", "held_by": claims_module.HELD_BY}]
    assert contract._premises_ok(reading.premises, {"percent_of"})
    assert _agrees(result) and result["ours_at_authored"]["not_entailed"] == 0, result
    assert [(n["span"], n["why"]) for n in reading.non_bearing] == [
        ("One basis point is 1/100 of a percent, so 10000 basis points is the whole amount", "unit"),
        ("The exact portion is amount_cents * basis_points / 10000", "definition"),
        ("round it to the nearest cent, and when it is exactly halfway between two cents round away from zero (0.5 cents becomes 1 and -0.5 cents becomes -1)", "rounding"),
        ("Amounts may be negative (refunds)", "permission"),
        ("Inputs are integers", "type_restatement"),
        ("can be larger than a float represents exactly", "permission"),
    ]


def test_each_check_refuses_a_brief_it_does_not_hold_for():
    """The unit equation, the permission and the whole's binding are checks: a brief they do not hold for is refused
    by span, never read."""
    cases = [
        (PERCENT.replace("so 10000 basis points", "so 1000 basis points"), "unit_inconsistent"),
        (PERCENT.replace("1/100 of a percent", "1/1000 of a percent"), "unit_inconsistent"),
        (PERCENT.replace("is the whole amount", "is the whole points"), "unit_inconsistent"),
        (PERCENT.replace("basis points are nonnegative integers.", "basis points are nonnegative integers. amount_cents is a nonnegative int."), "permission_conflict"),
    ]
    for prose, why in cases:
        assert why in [r["why"] for r in read(prose, MONEY_FRAME).refused], (why, prose)


def test_a_definition_called_exact_is_refused_when_its_term_is_not():
    """"The exact portion is …" is checked against its operators: exact is the exact rational value, a term built from
    int constants and int inputs by ``+ - * /`` and negation, a quotient of exact terms exact ("/ 10000 / 2"). ``//``,
    ``%``, a float constant or input, or a non-number is ``exact_inexact``. The floor-division case once read at face
    value, its rounding sentence rounding nothing; the same term not called exact still does."""
    def codes(prose: str, inputs: dict = MONEY) -> set:
        return {r["why"] for r in read(prose, {"inputs": inputs, "functions": ["percent_of"]}).refused}

    exact = "basis_points / 10000"
    # exact: no exact_inexact. "/ 10000 / 2" halves the whole amount, so the unit equation refuses it, rightly;
    # "* 2 / 20000" and "/ 100 / 100" (emit's one form of a quotient) read whole
    assert codes(PERCENT.replace(exact, "basis_points / 10000 / 2")) == {"unit_inconsistent"}
    assert codes(PERCENT.replace(exact, "basis_points / (10000 * 2)")) == {"unit_inconsistent"}
    assert codes(PERCENT.replace(exact, "basis_points / 100 / 100")) == set()
    assert codes(PERCENT.replace(exact, "basis_points * 2 / 20000")) == set()
    # not exact
    assert codes(PERCENT.replace(exact, "basis_points // 10000")) == {"exact_inexact"}
    assert "exact_inexact" in codes(PERCENT.replace(exact, "basis_points / 10000.5"))
    assert "exact_inexact" in codes(PERCENT.replace(exact, "basis_points % 10000"))
    assert "exact_inexact" in codes(PERCENT, {"amount_cents": "float", "basis_points": "int"})
    # the check is the word's: the same term not called exact reads
    assert codes(PERCENT.replace("The exact portion is", "The portion is").replace(exact, "basis_points // 10000")) == set()


def test_a_nested_quotient_is_written_in_one_form_and_agrees_as_the_authored_one_does():
    """emit writes ``(a / b) / c`` as ``a / (b * c)``, a divisor of constants folded: "/ 100 / 100" and "/ (100 * 100)"
    are "/ 10000", the same relation word for word, and it agrees with the authored premises at every point both ways.
    "/ 10000 / 2" is "/ 20000", written, and refused by the unit equation (half the amount at 10000 basis points); a
    divisor that folds to zero has no form (``division_inexact``)."""
    exact = "basis_points / 10000"
    authored = read(PERCENT, MONEY_FRAME).premises
    for nested in ("basis_points / 100 / 100", "basis_points / (100 * 100)", "basis_points / 10 / 10 / 100"):
        reading = read(PERCENT.replace(exact, nested), MONEY_FRAME)
        assert reading.refused == () and reading.premises["relations"] == authored["relations"], nested
    reading = read(PERCENT.replace(exact, "basis_points / 100 / 100"), MONEY_FRAME)
    result = agreement("money.form.json", "percent_of", reading.premises, reading.domain)
    assert result["ours_at_authored"] == {"entailed": 320} and result["authored_at_ours"] == {"entailed": 320}, result
    halved = read(PERCENT.replace(exact, "basis_points / 10000 / 2"), MONEY_FRAME)
    assert [r["why"] for r in halved.refused] == ["unit_inconsistent"]
    assert halved.refused[0]["span"].startswith("One basis point is 1/100 of a percent")
    zero = read(PERCENT.replace(exact, "basis_points / (100 - 100) / 100"), MONEY_FRAME)
    assert "division_inexact" in [r["why"] for r in zero.refused]


def test_the_whole_binds_only_as_the_one_other_input_of_the_units_type():
    """"the whole amount" is amount_cents by its noun only while it is the one input besides the unit of the unit's
    type: with a second int input the unit equation is refused, both candidates recorded; an input of another type
    competes with nothing."""
    reading = read(PERCENT, {"inputs": {**MONEY, "fee_cents": "int"}, "functions": ["percent_of"]})
    (refusal,) = [c for c in reading.claims if c.provenance.get("competing")]
    assert refusal.predicate.why == "anaphor_ambiguous"
    assert refusal.provenance == {"competing": {"the whole amount": ["amount_cents", "fee_cents"]}}
    assert PERCENT[refusal.span[0] : refusal.span[1]].startswith("One basis point is 1/100 of a percent")
    other = read(PERCENT, {"inputs": {**MONEY, "label": "str"}, "functions": ["percent_of"]})
    assert "unit" in [n["why"] for n in other.non_bearing]


def test_the_tie_rule_matters_rounding_a_half_toward_zero_is_refuted(portion_agreement):
    _reading, _chosen, given, _result = portion_agreement  # the portion's relation alone
    toward = given["relations"][0]["holds"].replace("+ 10000) //", "+ 10000 - 1) //")
    result = agreement("money.form.json", "percent_of", {**given, "relations": [{**given["relations"][0], "holds": toward}]})
    assert not _agrees(result) and result["ours_at_authored"]["contradicts:relation"] > 0


@pytest.fixture(scope="module")
def procedure_agreement() -> tuple:
    reading = read(VALID, ISBN)
    chosen = [c for c in reading.claims if c.commitment == "rule"]
    given = {k: v for k, v in emit.emit(chosen, {**ISBN, "prose": VALID})["premises"].items() if k != "results"}
    return chosen, given, agreement("isbn.form.json", "is_valid_isbn10", given)


def test_a_procedures_step_is_the_result_its_outcome_reads_and_it_agrees(procedure_agreement):
    """"Removes every hyphen from text and returns True when the result's checksum (isbn_checksum) is divisible by
    11": the result is the text without hyphens, its checksum isbn_checksum's (read through its premises, and only
    where it does not refuse). It agrees where it speaks, both ways."""
    (claim,), given, result = procedure_agreement
    assert claim.provenance == {"bound": {"result": "the procedure's step"}}
    assert [r["holds"] for r in given["relations"]] == ["SILENT if not (not refuses(isbn_checksum, text.replace('-', '')) and (isbn_checksum(text.replace('-', '')) % 11) == 0) else result == True"]
    assert _agrees(result), result


def test_a_wrong_divisor_is_refuted(procedure_agreement):
    _chosen, given, _result = procedure_agreement
    wrong = given["relations"][0]["holds"].replace("% 11)", "% 10)")
    assert not _agrees(agreement("isbn.form.json", "is_valid_isbn10", {**given, "relations": [{**given["relations"][0], "holds": wrong}]}))


def test_a_reference_names_exactly_one_definition_or_is_refused():
    frame = {"inputs": {"x": "int", "y": "int"}}
    assert _holds_in("The total is x plus y. Return the total.", frame) == ["result == x + y"]
    assert _refused("Return the total.", frame["inputs"]) == [("the total", "reference_unresolved")]
    two = "The gross total is x plus y. The net total is x minus y. Return the total."
    assert ("the total", "anaphor_ambiguous") in _refused(two, frame["inputs"])
    assert _refused("The total is x plus 1. Return the total of y.", frame["inputs"]) == [("The total is x plus 1", "definition_unused"), ("the total of y", "reference_mismatch")]
    assert _refused("The total is x plus y. Return x.", frame["inputs"]) == [("The total is x plus y", "definition_unused")]


def test_a_rounding_needs_its_tie_rule_and_its_examples_must_hold():
    money = {"a": "int"}
    stated = "Return the share, in integer cents. The exact share is a / 4; round it to the nearest cent, and when it is exactly halfway between two cents round away from zero (0.5 cents becomes 1)."
    assert _holds_in(stated, {"inputs": money}) == ["result == (1 if a >= 0 else -1) * ((2 * abs(a) + 4) // (2 * 4))"]
    unstated = "Return the share, in integer cents. The exact share is a / 4; round it to the nearest cent."
    assert ("the share, in integer cents", "rounding_unstated") in _refused(unstated, money)
    wrong = stated.replace("0.5 cents becomes 1", "0.5 cents becomes 0")
    assert ("0.5 cents becomes 0", "example_contradicts") in _refused(wrong, money)
    without = _refused(stated, money, registers=("two_inputs", "domains", "arithmetic", "apply", "transforms"))
    assert [why for _, why in without] == ["outcome_not_literal", "no_outcome"]  # without discourse, the first register's


def test_discourse_is_read_only_where_its_register_is_read():
    no_discourse = ("two_inputs", "domains", "arithmetic", "apply", "transforms")
    assert _refused("If age is 5, the result is the sum.", {"age": "int"}, registers=no_discourse) == [("the sum", "outcome_not_literal")]
    assert all(r[1] != "definition_unused" for r in _refused(TOTAL, FOUR, registers=no_discourse))


def test_those_with_two_antecedents_is_refused_with_both_recorded():
    """"isbn_checksum refuses exactly those": the text, or sentence 1's text without its hyphens, both texts spoken of
    before it; they read differently (the literal one is contradicted), so it is refused and both are recorded."""
    reading = read(VALID, ISBN)
    (refusal,) = [c for c in reading.claims if c.provenance.get("competing")]
    assert refusal.predicate.why == "anaphor_ambiguous"
    assert refusal.provenance == {"competing": {"those": ["text", "text with every '-' removed (sentence 1's step)"]}}
    assert VALID[refusal.span[0] : refusal.span[1]] == "isbn_checksum refuses exactly those with ValueError"


def test_whole_units_are_a_word_never_a_constant_or_an_input():
    """", in integer <units>" names its units by a word: a constant or an input there is refused by span, never read
    as a unit (found by the fuzz: "in integer 12.5 cents" once reached the rounding check with a number)."""
    for unit in ("12.5 cents", "'x'", "True", "amount_cents"):
        refused = read(PERCENT.replace("in integer cents", "in integer " + unit), MONEY_FRAME).refused
        assert ("in integer " + unit, "unread") in [(r["span"], r["why"]) for r in refused], unit


def test_a_constant_that_is_no_number_or_a_zero_in_a_discourse_check_is_refused_never_evaluated():
    """Found by the fuzz: a unit equation's numbers, a rounding's unit and a definition's constants reach the checks'
    exact arithmetic only as positive whole numbers or words; anything else is refused by code, never raised."""
    cases = [
        ("so 10000", "so None", {"no_outcome", "subject_unread"}),
        ("so 10000", "so 0", {"no_outcome", "subject_unread"}),
        ("1/100", "1/0", {"no_outcome", "subject_unread"}),
        ("nearest cent,", "nearest 0,", {"definition_unused", "no_outcome", "rounding_unstated"}),
        ("basis_points / 10000", "basis_points / None", {"constant_type", "exact_inexact", "unit_inconsistent"}),
        ("basis_points / 10000", "basis_points / 'x'", {"constant_type", "exact_inexact", "unit_inconsistent"}),
        ("basis_points / 10000", "basis_points / 0", {"division_inexact", "unit_inconsistent"}),
    ]
    for old, new, codes in cases:
        reading = read(PERCENT.replace(old, new), MONEY_FRAME)
        assert reading.premises is None and {r["why"] for r in reading.refused} == codes, new
    # a zero right operand of "-" once raised in the evaluator; its divisor folds to 10000, and it reads as "/ 10000"
    folded = read(PERCENT.replace("basis_points / 10000", "basis_points / (10000 - 0)"), MONEY_FRAME)
    assert folded.refused == () and folded.premises["relations"] == read(PERCENT, MONEY_FRAME).premises["relations"]


def test_a_used_definition_whose_own_term_has_no_reading_is_refused_by_its_code_never_raised():
    """Found by the fuzz: "the number of basis_points" in the exact portion's term has no antecedent. The statement
    using the definition refuses it there; once the brief is read the definition is refused by the same code, and the
    unit equation it would restate gives no whole (``unit_inconsistent``), where the refusal once escaped as an error."""
    prose = PERCENT.replace("amount_cents * basis_points / 10000", "amount_cents * the number of basis_points / 10000")
    refused = [(r["span"], r["why"]) for r in read(prose, MONEY_FRAME).refused]
    assert refused == [
        ("One basis point is 1/100 of a percent, so 10000 basis points is the whole amount", "unit_inconsistent"),
        ("The exact portion is amount_cents * the number of basis_points / 10000", "reference_unresolved"),
        ("the number of basis_points", "reference_unresolved"),
    ]


def test_a_measure_is_of_what_has_one_and_compared_only_with_its_own_kind():
    """Found by the fuzz: an end character or a length of a number, or a measure compared with a constant of another
    kind, once read as a relation that raises when evaluated (``age[-1:]``, ``text[-1:] <= 5``), and a range over a
    measure raised in emit. Each is now refused (``constant_type``); a range over a length is written as one chained
    comparison, negated whole."""
    number, text = {"inputs": {"age": "int"}, "functions": []}, {"inputs": {"text": "str"}, "functions": []}
    refused = [
        ("If the last character of age is not 0 through 12, the result is 1.", number),
        ("If the last character of age is 'X', the result is 1.", number),
        ("If the length of age is 3, the result is 1.", number),
        ("If the last character of text is above 5, the result is 1.", text),
        ("If the length of text is 'X', the result is 1.", text),
        ("If the last character of text is 0 through 12, the result is 1.", text),
        ("Return the length of age.", number),
        ("Return the last character of text plus 1.", text),
    ]
    for prose, frame in refused:
        assert [r["why"] for r in read(prose, frame).refused] == ["constant_type"], prose

    def holds(prose: str) -> list:
        reading = read(prose, text)
        assert reading.refused == (), prose
        return [r["holds"] for r in reading.premises["relations"]]

    assert holds("If the length of text is 0 through 12, the result is 1.") == ["SILENT if not (0 <= len(text) <= 12) else result == 1"]
    assert holds("If the length of text is not 0 through 12, the result is 1.") == ["SILENT if 0 <= len(text) <= 12 else result == 1"]
    assert holds("If the last character of text is 'X', the result is 1.") == ["SILENT if text[-1:] != 'X' else result == 1"]
    assert holds("Return the length of text plus 1.") == ["result == len(text) + 1"]

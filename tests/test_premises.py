"""Intent-authored tests for the premises and the two exact deciders over them (``uroboros/harness/premises.py``;
docs/ARCHITECTURE.md, The build, items 6 to 8). Rules are decided by the real ``entail``; relations, references and
the authoring gate's intent tests run in the real sandboxed interpreter. No model is called anywhere."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from uroboros.harness import contract, detective, entail, premises

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
CONFIRMER = "the test author, for the teacher"
# Who wrote the fixtures' premises, and who confirms them: never the same call (docs/ARCHITECTURE.md, item 6).
AUTHOR = {"kind": "person", "model": None, "call": "test-author"}
TEACHER = {"kind": "person", "model": None, "call": "test-teacher"}

BANDS = {
    "status": "proposed",
    "inputs": {"age": "int"},
    "results": ["returns:'child'", "returns:'teen'", "returns:'adult'", "returns:'senior'", "raises:ValueError"],
    "rules": [
        {"id": "child", "when": [["age", ">=", 0], ["age", "<=", 12]], "then": "returns:'child'", "clause": "0 through 12 is 'child'"},
        {"id": "teen", "when": [["age", ">=", 13], ["age", "<=", 19]], "then": "returns:'teen'", "clause": "13 through 19 is 'teen'"},
        {"id": "adult", "when": [["age", ">=", 20], ["age", "<=", 64]], "then": "returns:'adult'", "clause": "20 through 64 is 'adult'"},
        {"id": "senior", "when": [["age", ">=", 65]], "then": "returns:'senior'", "clause": "65 or older is 'senior'"},
        {"id": "negative", "when": [["age", "<", 0]], "then": "raises:ValueError", "clause": "A negative age is refused with ValueError"},
    ],
}
BILL = {
    "excess_units": {
        "status": "proposed",
        "inputs": {"used": "int", "included": "int"},
        "relations": [{"id": "excess", "when": [], "holds": "result == (used - included if used > included else 0)", "clause": "the units used above the allowance"}],
    },
    "total_cents": {
        "status": "proposed",
        "inputs": {"used": "int", "included": "int", "rate_cents": "int", "base_cents": "int"},
        "relations": [{"id": "invoice", "when": [], "holds": "result == base_cents + excess_units(used, included) * rate_cents", "clause": "the base fee plus rate_cents per excess unit"}],
    },
}
RANGES = {
    "status": "proposed",
    "inputs": {"ranges": "list"},
    "relations": [
        {"id": "refuses_reversed", "when": [], "holds": "(raised == 'ValueError') == any(s > e for s, e in ranges)", "clause": "a reversed pair is refused with ValueError"},
        {"id": "apart", "when": [], "holds": "raised is not None or all(a[1] < b[0] for a, b in zip(result, result[1:]))", "clause": "no two output ranges overlap or touch"},
    ],
}


def seated(name: str, given: dict, domains: dict | None = None) -> dict:
    """An example seated with exactly these premises (by function name; any other function's are removed) and these
    domains (by function name; ``None`` removes the example's), proposed: not yet confirmed."""
    form = json.loads((EXAMPLES / name).read_text())
    for node in form["body"]:
        node.pop("premises", None)
        if node["function"] in given:
            node["premises"] = {"authored": AUTHOR, **copy.deepcopy(given[node["function"]])}
        if domains is not None:
            node.pop("domain", None)
            if node["function"] in domains:
                node["domain"] = domains[node["function"]]
    code, built = contract.seat_contract(form)
    assert code == "ok" and contract.contract_verdict(built) == "ok", (code, contract.contract_verdict(built))
    return built


def confirmed(built: dict) -> dict:
    """Every function's premises confirmed by the teacher (``TEACHER``), their author recorded as ``AUTHOR`` where the
    fixture records none: a confirmer independent of the author."""
    built = copy.deepcopy(built)
    for qualname in contract.call_order(built):
        held = contract._find(built, qualname)[0].get("premises")
        if held:
            held.setdefault("authored", AUTHOR)
            code, built = premises.confirm(built, qualname, CONFIRMER, TEACHER)
            assert code == "confirmed", code
    return built


def bands(rules: list | None = None, results: list | None = None, domain: str | None = None, confirm: bool = True) -> dict:
    given = {**BANDS, **({"rules": rules} if rules is not None else {}), **({"results": results} if results is not None else {})}
    built = seated("age-bands.form.json", {"age_band": given}, {"age_band": domain} if domain else {})
    return confirmed(built) if confirm else built


def bill(confirm: bool = True, domains: dict | None = None) -> dict:
    built = seated("usage-bill.form.json", BILL, domains if domains is not None else {})
    return confirmed(built) if confirm else built


def returns(call: str, value: str, rid: str = "r0") -> dict:
    return {"id": rid, "call": call, "observed": {"returns": value}, "mutant_id": "", "category": "VALUE", "source": "detective_store"}


def raised(call: str, name: str, rid: str = "r0") -> dict:
    return {"id": rid, "call": call, "observed": {"raises": name, "message": None}, "mutant_id": "", "category": "VALUE", "source": "detective_store"}


def verdict(judged: dict) -> tuple:
    return judged["verdict"], judged["expected"], judged["by"]


# ── Compiling ────────────────────────────────────────────────────────────────────────────────────────────────────


def test_rules_compile_to_typed_entail_premises_over_one_joint_result_enumeration():
    """Each rule is an entail premise over ``<qualname>.<parameter>`` keys typed from the inputs, concluding one value
    of the joint result key; outcomes are spelled one way, whatever quotes the author used."""
    given = {**BANDS, "results": [*BANDS["results"][:4], "raises:ValueError"], "rules": [{**BANDS["rules"][0], "then": 'returns:"child"'}, *BANDS["rules"][1:]]}
    given["results"][0] = 'returns:"child"'
    compiled = premises.compile_premises(seated("age-bands.form.json", {"age_band": given}), "age_band")
    assert compiled["types"] == {"age_band.age": "int"} and compiled["result_key"] == "age_band.result"
    assert compiled["results"][0] == "returns:'child'" and compiled["rules"][0]["then"] == "returns:'child'"
    child = compiled["rules"][0]["premise"]
    assert child == entail.Premise("child", entail.AllOf((entail.Literal("age_band.age", ">=", 0), entail.Literal("age_band.age", "<=", 12))), entail.Literal("age_band.result", "==", "returns:'child'"), "known")
    assert compiled["signature"] == {"positional": ["age"], "keyword": [], "defaults": {}}


def test_relations_compile_as_checked_expressions_and_a_defining_one_names_its_expression():
    compiled = premises.compile_premises(bill(confirm=False), "total_cents")
    [invoice] = compiled["relations"]
    assert invoice["defines"] == "base_cents + excess_units(used, included) * rate_cents" and compiled["rules"] == []
    ranges = premises.compile_premises(seated("ranges.form.json", {"merge_ranges": RANGES}), "merge_ranges")
    assert [r["defines"] for r in ranges["relations"]] == [None, None] and ranges["types"] == {}


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (lambda p: {**p, "rules": [{**p["rules"][0], "when": [["age", "<", "twelve"]]}]}, "premises:uncompilable:rule:child:value_not_of_type"),
        (lambda p: {**p, "inputs": {"age": "str"}, "rules": [{**p["rules"][0], "when": [["age", "<", "b"]]}]}, "premises:uncompilable:rule:child:op_not_for_type"),
        (lambda p: {**p, "inputs": {"age": "list"}}, "premises:uncompilable:rule:child:not_scalar"),
        (lambda p: {**p, "inputs": {"years": "int"}, "rules": [{**p["rules"][0], "when": [["years", ">=", 0]]}]}, "premises:uncompilable:inputs"),
    ],
)
def test_premises_that_pass_the_contracts_structure_can_still_refuse_to_compile(change, code):
    """The contract checks structure; compiling checks what the deciders need: inputs that are the function's
    parameters, and conditions the entail engine can decide over their declared types."""
    built = seated("age-bands.form.json", {"age_band": change(copy.deepcopy(BANDS))})
    assert premises.compile_premises(built, "age_band") == code
    assert premises.state(built, "age_band") == code


def test_a_function_with_no_premises_is_missing():
    built = seated("age-bands.form.json", {})
    assert premises.compile_premises(built, "age_band") == premises.state(built, "age_band") == "premises:missing"
    assert premises.compile_premises(built, "nowhere") == "premises:missing"


# ── The restatement and the confirmation ─────────────────────────────────────────────────────────────────────────


def test_the_restatement_is_generated_from_the_compiled_form_and_quotes_only_the_clauses():
    """The teacher confirms plain words built from the compiled premises; the author's own wording appears only as
    each premise's quoted clause. Status, confirmation and declared domain are not part of it."""
    text = premises.restatement(premises.compile_premises(bands(confirm=False), "age_band"))
    assert text.startswith("age_band(age)\n  age is an integer.\n")
    assert "Its outcome is exactly one of these, and nothing else: it returns 'child'; it returns 'teen'; it returns 'adult'; it returns 'senior'; it raises ValueError." in text
    assert "Rule child: when age is at least 0 and age is at most 12, it returns 'child'. The brief: \"0 through 12 is 'child'\"" in text
    assert "Rule negative: when age is less than 0, it raises ValueError." in text
    assert "proposed" not in text and "known" not in text
    relation = premises.restatement(premises.compile_premises(bill(confirm=False), "total_cents"))
    assert "Relation invoice: always, the result is base_cents + excess_units(used, included) * rate_cents." in relation
    assert "raised is the name of the exception raised" in relation


def test_confirming_records_who_and_the_digest_and_an_edit_since_unconfirms():
    """``confirm`` makes the premises ``known`` and records who confirmed which restatement; the contract stays one the
    harness plays. Editing what the restatement says (a rule, a clause, the declared domain) unconfirms them: the
    domain is where the premises speak, so a confirmer must have seen it (an independent confirmation rejected
    restatements that hid it). A teacher's ``outside_domain`` answer re-confirms in the teacher's name (test_answer)."""
    proposed = bands(confirm=False)
    assert premises.state(proposed, "age_band") == "premises:unconfirmed"
    code, known = premises.confirm(proposed, "age_band", CONFIRMER, TEACHER)
    held = contract._find(known, "age_band")[0]["premises"]
    compiled = premises.compile_premises(known, "age_band")
    assert code == "confirmed" and held["status"] == "known" and held["confirmation"] == {"by": CONFIRMER, "restatement": premises.digest(compiled), "confirmer": TEACHER}
    assert contract.contract_verdict(known) == "ok" and premises.state(known, "age_band") == "known"
    assert contract._find(proposed, "age_band")[0]["premises"]["status"] == "proposed"  # the contract given is unchanged
    edited = copy.deepcopy(known)
    contract._find(edited, "age_band")[0]["premises"]["rules"][0]["clause"] = "0 through 11 is 'child'"
    assert premises.state(edited, "age_band") == "premises:unconfirmed"
    widened = copy.deepcopy(known)
    contract._find(widened, "age_band")[0]["domain"] = "age >= -5"
    assert premises.state(widened, "age_band") == "premises:unconfirmed"
    assert "These premises speak only where age >= -5." in premises.restatement(premises.compile_premises(widened, "age_band"))
    assert premises.confirm(proposed, "age_band", " ", TEACHER) == ("bad_confirmer", proposed)
    assert premises.confirm(seated("age-bands.form.json", {}), "age_band", CONFIRMER, TEACHER)[0] == "premises:missing"


# ── The rule decider ─────────────────────────────────────────────────────────────────────────────────────────────


def test_the_off_by_one_is_refuted_by_the_rule_that_decides_its_witness():
    """The first stage's certified-but-wrong unit: ``age_band(12) -> 'teen'`` is refuted exactly, the expected value
    the outcome rule ``child`` entails, with no model judge."""
    built = bands()
    assert verdict(premises.decide_witness(built, "age_band", returns("age_band(age=12)", "'teen'"))) == ("contradicts:rule:child", "'child'", ["child"])
    judged = premises.decide_witness(built, "age_band", returns("age_band(age=12)", "'child'"))
    assert judged == {"verdict": "entailed", "expected": None, "clause": "0 through 12 is 'child'", "by": ["child"]}
    assert verdict(premises.decide_witness(built, "age_band", returns("age_band(12)", "'child'"))) == ("entailed", None, ["child"])


def test_a_refusal_is_decided_like_a_value():
    built = bands()
    assert verdict(premises.decide_witness(built, "age_band", raised("age_band(age=-1)", "ValueError"))) == ("entailed", None, ["negative"])
    assert verdict(premises.decide_witness(built, "age_band", returns("age_band(age=-1)", "'child'"))) == ("contradicts:rule:negative", "raises:ValueError", ["negative"])
    assert verdict(premises.decide_witness(built, "age_band", raised("age_band(age=7)", "TypeError"))) == ("contradicts:rule:child", "'child'", ["child"])


def test_outcomes_are_compared_by_type_and_value():
    """``1``, ``True`` and ``1.0`` are three outcomes; one the declared results never name is refuted by the rule that
    decides the call."""
    built = bands()
    for observed in ("'toddler'", "1", "True", "None"):
        assert verdict(premises.decide_witness(built, "age_band", returns("age_band(age=5)", observed))) == ("contradicts:rule:child", "'child'", ["child"]), observed


def test_an_outcome_the_closed_results_refute_with_no_rule_deciding_is_a_derived_negative_test():
    """Premises silent on negative ages still close the outcomes: ``-1 -> 'toddler'`` is none of them, so it is refuted
    with nothing entailed, and the derived test says what it must not be. A declared outcome there is undecided."""
    silent = bands(rules=BANDS["rules"][:4])
    assert verdict(premises.decide_witness(silent, "age_band", returns("age_band(age=-1)", "'toddler'"))) == ("contradicts:rule:results", "!='toddler'", ["results"])
    assert verdict(premises.decide_witness(silent, "age_band", returns("age_band(age=-1)", "'child'"))) == ("not_entailed", None, [])


def test_with_open_results_an_unnamed_outcome_is_refuted_only_where_a_rule_decides():
    open_ = bands(rules=BANDS["rules"][:4], results=[])
    assert verdict(premises.decide_witness(open_, "age_band", returns("age_band(age=-1)", "'toddler'"))) == ("not_entailed", None, [])
    assert verdict(premises.decide_witness(open_, "age_band", returns("age_band(age=3)", "'toddler'"))) == ("contradicts:rule:child", "'child'", ["child"])


def test_two_confirmed_rules_deciding_differently_at_a_witness_are_a_spec_conflict():
    overlapping = bands(rules=[{**BANDS["rules"][0], "when": [["age", ">=", 0], ["age", "<=", 13]]}, *BANDS["rules"][1:]])
    judged = premises.decide_witness(overlapping, "age_band", returns("age_band(age=13)", "'teen'"))
    assert (judged["verdict"], judged["expected"], sorted(judged["by"])) == ("spec_conflict", None, ["child", "teen"])
    assert premises.decide_witness(overlapping, "age_band", returns("age_band(age=40)", "'adult'"))["verdict"] == "entailed"


def test_a_call_outside_the_declared_types_or_domain_is_outside_the_domain_and_one_that_does_not_bind_cannot_be_told():
    built = bands(domain="age <= 150")
    for call in ("age_band(age=1.5)", "age_band(age='x')", "age_band(age=True)", "age_band(age=151)"):
        assert premises.decide_witness(built, "age_band", returns(call, "'child'"))["verdict"] == "outside_domain", call
    for call in ("age_band(age=x)", "age_band(1, 2)", "age_band(height=3)"):
        assert premises.decide_witness(built, "age_band", returns(call, "'child'"))["verdict"] == "cannot_tell", call


def test_unconfirmed_premises_decide_nothing():
    """Strict: no fallback. The check names the premises' state, and a single witness cannot be told."""
    proposed = bands(confirm=False)
    record = returns("age_band(age=12)", "'teen'")
    assert premises.decide_records(proposed, "age_band", [record]) == ("premises:unconfirmed", {})
    assert premises.decide_witness(proposed, "age_band", record) == {"verdict": "cannot_tell", "expected": None, "clause": None, "by": []}
    assert premises.decide_records(seated("age-bands.form.json", {}), "age_band", [record]) == ("premises:missing", {})
    assert premises.decide_records(proposed, "age_band", [{"id": "r0", "unread": "form", "source": "test_file"}]) == ("nothing_to_check", {})


# ── The relation decider ─────────────────────────────────────────────────────────────────────────────────────────


def test_billing_is_decided_by_defining_relations_that_read_each_others_definitions():
    """total_cents' relation names excess_units, and reads excess_units' defining relation, never written code. A
    wrong value is contradicted with the value the premises compute; a call outside the declared domain is outside."""
    built = bill(domains={"total_cents": "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"})
    call = "total_cents(used=15, included=9, rate_cents=12, base_cents=125)"
    assert verdict(premises.decide_witness(built, "total_cents", returns(call, "999"))) == ("contradicts:relation:invoice", "197", ["invoice"])
    assert verdict(premises.decide_witness(built, "total_cents", returns(call, "197"))) == ("entailed", None, ["invoice"])
    assert verdict(premises.decide_witness(built, "total_cents", raised(call, "ValueError"))) == ("contradicts:relation:invoice", "197", ["invoice"])
    assert premises.decide_witness(built, "total_cents", returns("total_cents(-1, -1, -1, -1)", "-1"))["verdict"] == "outside_domain"
    assert verdict(premises.decide_witness(built, "total_cents.excess_units", returns("excess_units(4, 9)", "0"))) == ("entailed", None, ["excess"])


def test_a_relation_naming_a_function_whose_premises_are_unconfirmed_cannot_tell():
    """Only confirmed premises define anything: total_cents' relation cannot read an unconfirmed excess_units."""
    built = bill(confirm=False)
    _code, built = premises.confirm(built, "total_cents", CONFIRMER, TEACHER)
    judged = premises.decide_witness(built, "total_cents", returns("total_cents(15, 9, 12, 125)", "197"))
    assert (judged["verdict"], judged["by"]) == ("cannot_tell", ["invoice"])


def test_a_property_relation_refutes_without_naming_a_value():
    """merge_ranges' premises state properties, not a formula: a witness that breaks one is refuted with a derived
    negative test, a value or a refusal it must not be; one that keeps them all is entailed."""
    built = confirmed(seated("ranges.form.json", {"merge_ranges": RANGES}))
    assert verdict(premises.decide_witness(built, "merge_ranges", returns("merge_ranges([(1, 3), (2, 5)])", "[(1, 3), (2, 5)]"))) == ("contradicts:relation:apart", "!=[(1, 3), (2, 5)]", ["apart"])
    assert verdict(premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(1, 3)])", "ValueError"))) == ("contradicts:relation:refuses_reversed", "!=raises:ValueError", ["refuses_reversed"])
    assert verdict(premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(3, 1)])", "ValueError"))) == ("entailed", None, ["refuses_reversed", "apart"])
    assert verdict(premises.decide_witness(built, "merge_ranges", returns("merge_ranges([(1, 5)])", "[(1, 5)]"))) == ("entailed", None, ["apart"])  # not refused: the refusal says nothing
    derived = [{"call": "merge_ranges([(1, 3)])", "expected": "!=raises:ValueError", "clause": "c", "provenance": "premise", "witness": {}}]
    assert contract._derived_ok(derived)


def test_a_relation_that_cannot_be_evaluated_at_the_call_cannot_tell():
    """A relation that raises where it is evaluated (here it reads a result that is no literal) decides nothing."""
    built = confirmed(seated("ranges.form.json", {"merge_ranges": RANGES}))
    judged = premises.decide_witness(built, "merge_ranges", returns("merge_ranges([(1, 5)])", "<object at 0x1>"))
    assert (judged["verdict"], judged["by"]) == ("cannot_tell", ["apart"])


def test_a_refusal_names_an_exception_and_raised_compared_with_none_or_a_bool_is_a_property():
    """``(raised == None) == (age >= 0)`` names no exception: it is a property (the call returns exactly where age >= 0),
    never a refusal of ``None``, which left every record undecided or crashed the reference's exception ordering."""
    assert premises._refusal("(raised == 'ValueError') == (age < 0)", []) == {"exception": "ValueError", "cond": "age < 0"}
    for constant in ("None", "True", "False", "1"):
        assert premises._refusal(f"(raised == {constant}) == (age >= 0)", []) is None, constant
    given = {**BANDS, "relations": [{"id": "returns", "when": [], "holds": "(raised == None) == (age >= 0)", "clause": "a negative age is refused"}]}
    built = confirmed(seated("age-bands.form.json", {"age_band": given}))
    code, judged = premises.decide_records(built, "age_band", [returns("age_band(age=5)", "'child'", "r0"), returns("age_band(age=5)", "'teen'", "r1")])
    assert code == "checked" and (judged["r0"]["verdict"], judged["r1"]["verdict"]) == ("entailed", "contradicts:rule:child")


def test_a_relation_refuting_what_a_rule_forces_is_a_spec_conflict():
    given = {**BANDS, "relations": [{"id": "grown", "when": [], "holds": "raised is not None or result != 'teen'", "clause": "no teens"}]}
    built = confirmed(seated("age-bands.form.json", {"age_band": given}))
    judged = premises.decide_witness(built, "age_band", returns("age_band(age=15)", "'teen'"))
    assert (judged["verdict"], sorted(judged["by"])) == ("spec_conflict", ["grown", "teen"])


def test_relations_are_evaluated_once_per_function_in_the_sandbox_and_a_failed_run_decides_nothing(monkeypatch):
    """Every record's relations go to one subprocess, run under ``detective.sandboxed`` in an isolated interpreter;
    one that leaves no answer is a machine fault (``relations_failed:<why>``), never a verdict."""
    wrapped: list = []
    real = detective.sandboxed

    def sandboxed(argv, workspace):
        wrapped.append((list(argv), Path(workspace)))
        return real(argv, workspace)

    monkeypatch.setattr(premises.detective, "sandboxed", sandboxed)
    built = bill()
    records = [returns(f"total_cents({u}, 9, 12, 125)", "125", f"r{u}") for u in range(3)]
    code, judged = premises.decide_records(built, "total_cents", records)
    assert code == "checked" and {j["verdict"] for j in judged.values()} == {"entailed"} and len(wrapped) == 1
    argv, workspace = wrapped[0]
    assert argv[1:4] == ["-I", "-B", "-c"] and argv[4] == premises._EVALUATOR and not workspace.exists()
    monkeypatch.setattr(premises.detective, "sandboxed", lambda argv, workspace: [argv[0], "-c", "raise SystemExit(3)"])
    assert premises.decide_records(built, "total_cents", records) == ("relations_failed:exit_3", {})


# ── The reference and the authoring gate ─────────────────────────────────────────────────────────────────────────


def test_the_reference_is_the_function_the_premises_define():
    age_band = premises.reference(bands(confirm=False), "age_band")
    assert [age_band(a) for a in (0, 12, 13, 64, 65, 10**6)] == ["child", "child", "teen", "adult", "senior", "senior"]
    with pytest.raises(ValueError):
        age_band(-1)
    silent = premises.reference(bands(rules=BANDS["rules"][:4], confirm=False), "age_band")
    with pytest.raises(premises.ReferenceRaised, match="PremisesUndecided"):
        silent(-1)
    assert premises.reference(bill(confirm=False), "total_cents")(15, 9, 12, 125) == 197
    assert premises.reference(seated("ranges.form.json", {"merge_ranges": RANGES}), "merge_ranges") is None
    assert premises.reference(bands(rules=BANDS["rules"][:4], results=[], confirm=False), "age_band") is None


def test_the_authoring_gate_finds_silence_slips_and_overlaps_before_any_code():
    """Before any code: a region no premise decides is a teacher question; an edge the premises misplace fails an
    authored intent test; two rules deciding differently at one point are the author's. Sound, confirmed premises
    leave nothing, and unconfirmed ones only their confirmation."""
    assert premises.authoring_gate(bands()) == []
    [unconfirmed] = premises.authoring_gate(bands(confirm=False))
    assert unconfirmed["code"] == "premises:unconfirmed" and premises.restatement(premises.compile_premises(bands(), "age_band")) in unconfirmed["detail"]
    silent = premises.authoring_gate(bands(rules=BANDS["rules"][:4]))
    assert [(f["code"], f["detail"]) for f in silent if f["code"] == "premises:uncovered"] == [("premises:uncovered", "no premise decides the outcome at age=-1")]
    assert [f["code"] for f in silent if f["code"].startswith("premises:intent_unsatisfied:")] == ["premises:intent_unsatisfied:test_age_band_refuses_a_negative_age"]
    assert "PremisesUndecided" in next(f["detail"] for f in silent if f["code"].startswith("premises:intent_unsatisfied:"))
    slipped = premises.authoring_gate(bands(rules=[{**BANDS["rules"][0], "when": [["age", ">=", 0], ["age", "<", 12]]}, *BANDS["rules"][1:]]))
    assert ("premises:uncovered", "no premise decides the outcome at age=12") in [(f["code"], f["detail"]) for f in slipped]
    assert "premises:intent_unsatisfied:test_age_band_at_each_edge" in [f["code"] for f in slipped]
    overlapping = premises.authoring_gate(bands(rules=[{**BANDS["rules"][0], "when": [["age", ">=", 0], ["age", "<=", 13]]}, *BANDS["rules"][1:]]))
    assert ("premises:overlap:child,teen", "child and teen decide different outcomes at age=13") in [(f["code"], f["detail"]) for f in overlapping]


def test_the_gate_reads_the_declared_domain_and_names_what_it_cannot_check():
    """A region outside the declared domain is no question, though an authored intent test there still binds the
    premises, and so does the brief, as read: it still says a negative age is refused. Missing and uncompilable
    premises are named, with nothing more for that function."""
    narrowed = premises.authoring_gate(bands(rules=BANDS["rules"][:4], results=BANDS["results"][:4], domain="age >= 0"))
    assert [f["code"] for f in narrowed] == [premises.READING_DIFFERS, "premises:intent_unsatisfied:test_age_band_refuses_a_negative_age"]
    assert "(negative)" in narrowed[0]["detail"]
    assert premises.authoring_gate(seated("age-bands.form.json", {})) == [{"function": "age_band", "code": "premises:missing", "detail": "the function states no premises: nothing can decide its witnesses"}]
    bad = seated("age-bands.form.json", {"age_band": {**BANDS, "inputs": {"age": "list"}}})
    assert [f["code"] for f in premises.authoring_gate(bad)] == ["premises:uncompilable:rule:child:not_scalar"]


def test_the_gate_runs_billing_intent_tests_against_the_relations():
    assert premises.authoring_gate(confirmed(seated("usage-bill.form.json", BILL))) == []
    missing_domain = premises.authoring_gate(bill())
    assert len(missing_domain) == 1 and missing_domain[0]["code"] == premises.READING_DIFFERS
    assert "domain_differs" in missing_domain[0]["detail"]
    wrong = copy.deepcopy(BILL)
    wrong["total_cents"]["relations"][0]["holds"] = "result == base_cents + excess_units(used, included) * rate_cents + 1"
    built = confirmed(seated("usage-bill.form.json", wrong))
    assert [f["code"] for f in premises.authoring_gate(built)] == ["premises:intent_unsatisfied:test_total_cents"]


# ── The command ──────────────────────────────────────────────────────────────────────────────────────────────────


def test_the_premises_command_restates_checks_and_confirms(tmp_path, capsys):
    """``premises CONTRACT``: the restatement, each function's state and the gate's findings. ``--confirm --by WHO``
    writes the confirmed contract, and only when nothing but confirmation is found."""
    path = tmp_path / "contract.json"
    path.write_text(json.dumps(bands(confirm=False)))
    assert premises.premises_command(path) == 1
    shown = capsys.readouterr().out
    assert "Rule child: when age is at least 0" in shown and "state: premises:unconfirmed" in shown and shown.rstrip().endswith("findings")
    out = tmp_path / "next.json"
    assert premises.premises_command(path, CONFIRMER, out, TEACHER) == 0
    written = json.loads(out.read_text())
    assert premises.state(written, "age_band") == "known" and contract._find(written, "age_band")[0]["premises"]["confirmation"]["by"] == CONFIRMER
    capsys.readouterr()
    assert premises.premises_command(out) == 0 and capsys.readouterr().out.rstrip().endswith("ready")
    slipped = tmp_path / "slipped.json"
    slipped.write_text(json.dumps(bands(rules=BANDS["rules"][:4], confirm=False)))
    assert premises.premises_command(slipped, CONFIRMER, None, TEACHER) == 1 and "not confirmed" in capsys.readouterr().out
    assert premises.state(json.loads(slipped.read_text()), "age_band") == "premises:unconfirmed"
    (tmp_path / "junk.json").write_text("{")
    assert premises.premises_command(tmp_path / "junk.json") == 2


# ── The declared domain ──────────────────────────────────────────────────────────────────────────────────────────


def test_a_record_outside_the_declared_domain_is_found_without_eval():
    """The domain is evaluated by a small interpreter over the call's arguments bound to the parameters, by position or
    by name. Only a domain that evaluates false puts a record outside; one that cannot be evaluated at this call leaves
    it inside, where the deciders read it."""
    plain = contract._find(seated("usage-bill.form.json", {}, {}), "total_cents")[0]
    node = {**plain, "domain": "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"}
    outside = {"call": "total_cents(used=-1, included=-1, rate_cents=-1, base_cents=-1)"}
    assert premises.outside_domain(node, outside) is True
    assert premises.outside_domain(node, {"call": "total_cents(5, 0, 5, 0)"}) is False
    assert premises.outside_domain(node, {"call": "total_cents(5, 0, rate_cents=-5, base_cents=0)"}) is True
    assert premises.outside_domain(plain, outside) is False  # no domain declared
    for unknown in ("total_cents(x, 0, 5, 0)", "total_cents(5, 0, 5)", "total_cents(5, 0, 5, 0, 9)", "total_cents(5, 0, 5, used=1)", "total_cents(*a)", "nonsense("):
        assert premises.outside_domain(node, {"call": unknown}) is False, unknown
    assert premises.outside_domain(node, {"id": "r0", "unread": "form"}) is False
    age = contract._find(seated("age-bands.form.json", {}), "age_band")[0]
    typed = {**age, "domain": "isinstance(age, int) and 0 <= age <= 150 and len((age,)) == 1"}
    assert [premises.outside_domain(typed, {"call": f"age_band(age={a})"}) for a in ("12", "-1", "151", "'x'", "1.5")] == [False, True, True, True, True]
    for undecidable in ("age ** 100000 > 0", "age // 0 > 0", "nothing > 0", "(age << 100000) > 0"):
        assert premises.outside_domain({**age, "domain": undecidable}, {"call": "age_band(age=7)"}) is False, undecidable
    assert premises.outside_domain({**age, "domain": "__import__('os')"}, {"call": "age_band(age=7)"}) is False  # never evaluated


# ── Refusals, silence and refuses (the integrator's decisions, 2026-11-12) ───────────────────────────────────────

BAND = "'child' if age <= 12 else 'teen' if age <= 19 else 'adult' if age <= 64 else 'senior'"
REFUSING = {
    "status": "proposed",
    "inputs": {"age": "int"},
    "relations": [
        {"id": "refused", "when": [], "holds": "(raised == 'ValueError') == (age < 0)", "clause": "A negative age is refused with ValueError"},
        {"id": "band", "when": [], "holds": f"result == ({BAND})", "clause": "the four bands"},
    ],
}


def refusing(relations: list | None = None, confirm: bool = True) -> dict:
    built = seated("age-bands.form.json", {"age_band": {**REFUSING, **({"relations": relations} if relations is not None else {})}})
    return confirmed(built) if confirm else built


def test_a_refusal_relation_and_an_unguarded_definition_compile_as_one_function():
    """``(raised == '<Exception>') == <condition>`` refuses exactly where the condition holds; ``result == <e>`` defines
    the result wherever no refusal applies. The guarded ``raised is not None or result == <e>`` stays a property."""
    compiled = premises.compile_premises(refusing(confirm=False), "age_band")
    refused, band = compiled["relations"]
    assert refused["refusal"] == {"exception": "ValueError", "cond": "age < 0"} and refused["defines"] is None
    assert band["defines"] == f"({BAND})".strip("()") or band["defines"] == BAND
    assert band["refusal"] is None and band["open"] is None
    guarded = premises.compile_premises(refusing([REFUSING["relations"][0], {**REFUSING["relations"][1], "holds": f"raised is not None or result == ({BAND})"}], confirm=False), "age_band")
    assert guarded["relations"][1]["defines"] is None
    text = premises.restatement(compiled)
    assert "Relation refused: always, it raises ValueError exactly when age < 0, and then no definition applies." in text


def test_a_refusal_decides_where_its_condition_holds_and_the_definition_everywhere_else():
    built = refusing()
    assert verdict(premises.decide_witness(built, "age_band", raised("age_band(age=-1)", "ValueError"))) == ("entailed", None, ["refused"])
    assert verdict(premises.decide_witness(built, "age_band", returns("age_band(age=-1)", "'child'"))) == ("contradicts:relation:refused", "raises:ValueError", ["refused"])
    assert verdict(premises.decide_witness(built, "age_band", returns("age_band(age=12)", "'teen'"))) == ("contradicts:relation:band", "'child'", ["band"])
    assert verdict(premises.decide_witness(built, "age_band", raised("age_band(age=5)", "ValueError"))) == ("contradicts:relation:band", "'child'", ["band"])
    assert verdict(premises.decide_witness(built, "age_band", returns("age_band(age=12)", "'child'"))) == ("entailed", None, ["band"])  # the refusal says nothing of a value
    age_band = premises.reference(built, "age_band")
    assert age_band(12) == "child"
    with pytest.raises(ValueError):
        age_band(-1)
    assert premises.authoring_gate(built) == []


def test_silent_leaves_a_case_open_and_anything_but_a_boolean_cannot_tell():
    """A relation that evaluates to ``SILENT`` does not apply: nothing decides there, a teacher question, and the gate
    reports an intent test that reaches it as uncovered. ``True`` holds and ``False`` refutes; any other value, None
    among them, cannot tell, its why ``relations_failed:not_boolean``."""
    opened = refusing([REFUSING["relations"][0], {**REFUSING["relations"][1], "holds": f"SILENT if age > 150 else result == ({BAND})"}])
    assert premises.compile_premises(opened, "age_band")["relations"][1]["open"] == "age > 150"
    assert verdict(premises.decide_witness(opened, "age_band", returns("age_band(age=200)", "'senior'"))) == ("not_entailed", None, [])
    assert verdict(premises.decide_witness(opened, "age_band", returns("age_band(age=30)", "'adult'"))) == ("entailed", None, ["band"])
    findings = premises.authoring_gate(opened)
    assert [(f["code"], f["detail"].split(" reaches")[0]) for f in findings] == [("premises:uncovered", "test_age_band_has_no_upper_limit")]
    assert "PremisesSilent" in findings[0]["detail"]
    noneish = refusing([*REFUSING["relations"], {"id": "loose", "when": [], "holds": "age > 0 and None", "clause": "c"}])
    judged = premises.decide_witness(noneish, "age_band", returns("age_band(age=30)", "'adult'"))
    assert (judged["verdict"], judged["clause"], judged["by"]) == ("cannot_tell", "relations_failed:not_boolean", ["loose"])


def test_refuses_reads_another_functions_refusal_without_computing_its_result():
    """``refuses(f, *args)`` is True exactly where f's premises refuse the call (its refusal relations, or a rule that
    raises), so a caller states its own result without restating f's condition or formula."""
    given = copy.deepcopy(BILL)
    given["excess_units"]["relations"] = [
        {"id": "refused", "when": [], "holds": "(raised == 'ValueError') == (used < 0)", "clause": "negative usage is refused"},
        {"id": "excess", "when": [], "holds": "result == (used - included if used > included else 0)", "clause": "the excess"},
    ]
    given["total_cents"]["relations"] = [{"id": "invoice", "when": [], "holds": "result == (-1 if refuses(excess_units, used, included) else base_cents + excess_units(used, included) * rate_cents)", "clause": "c"}]
    built = confirmed(seated("usage-bill.form.json", given, {}))
    assert verdict(premises.decide_witness(built, "total_cents", returns("total_cents(-3, 0, 5, 7)", "-1"))) == ("entailed", None, ["invoice"])
    assert verdict(premises.decide_witness(built, "total_cents", returns("total_cents(10, 9, 5, 7)", "12"))) == ("entailed", None, ["invoice"])
    assert verdict(premises.decide_witness(built, "total_cents", returns("total_cents(10, 9, 5, 7)", "-1"))) == ("contradicts:relation:invoice", "12", ["invoice"])
    assert premises.reference(built, "total_cents")(-3, 0, 5, 7) == -1
    assert "refuses(f, ...) is whether f's premises refuse that call" in premises.restatement(premises.compile_premises(built, "total_cents"))


def test_a_stale_confirmation_says_so():
    """Premises edited after their confirmation are unconfirmed, and why says the confirmation is stale, naming the
    restatement confirmed and the one they compile to now."""
    known = bands()
    assert premises.explain(known, "age_band").startswith(f"confirmed by {CONFIRMER}")
    edited = copy.deepcopy(known)
    contract._find(edited, "age_band")[0]["premises"]["rules"][0]["clause"] = "edited"
    said = premises.explain(edited, "age_band")
    assert premises.state(edited, "age_band") == "premises:unconfirmed" and said.startswith(f"the confirmation by {CONFIRMER} is stale")
    [finding] = [f for f in premises.authoring_gate(edited) if f["code"] == "premises:unconfirmed"]
    assert finding["detail"].startswith(f"the confirmation by {CONFIRMER} is stale")
    assert premises.explain(bands(confirm=False), "age_band").startswith("the teacher has not confirmed this restatement")


def test_a_refusal_whose_condition_is_silent_leaves_the_call_open():
    """Where whether a call is refused is open (``SILENT`` inside the refusal's condition), neither the refusal nor any
    definition applies: the witness is a teacher question, and the reference leaves the call open."""
    opened = refusing([{**REFUSING["relations"][0], "holds": "(raised == 'ValueError') == (SILENT if age < -5 else age < 0)"}, REFUSING["relations"][1]])
    assert premises.compile_premises(opened, "age_band")["relations"][0]["refusal"]["cond"] == "SILENT if age < -5 else age < 0"
    for observed in (raised("age_band(age=-9)", "ValueError"), returns("age_band(age=-9)", "'child'")):
        assert verdict(premises.decide_witness(opened, "age_band", observed)) == ("not_entailed", None, [])
    assert verdict(premises.decide_witness(opened, "age_band", returns("age_band(age=-1)", "'child'"))) == ("contradicts:relation:refused", "raises:ValueError", ["refused"])
    assert verdict(premises.decide_witness(opened, "age_band", returns("age_band(age=12)", "'child'"))) == ("entailed", None, ["band"])
    with pytest.raises(premises.ReferenceRaised, match="PremisesSilent"):
        premises.reference(opened, "age_band")(-9)


def test_the_brief_readers_reading_must_agree_with_the_authors_rules():
    """Item 10's cross-check in the authoring gate: the age-band brief reads into five rules, and premises that agree
    give no finding. Premises that move the child and teen edge to 11 and 12 still cover every age and can pass weak
    intent tests, yet the brief, as read, says 0 through 12 is 'child': each side's rule the other does not entail is a
    ``premises:reading_differs`` finding naming it. The property-only variant supplies no contradictory result at a sampled point."""
    assert [f for f in premises.authoring_gate(bands()) if f["code"] == premises.READING_DIFFERS] == []
    moved = copy.deepcopy(BANDS["rules"])
    moved[0]["when"] = [["age", ">=", 0], ["age", "<=", 11]]
    moved[1]["when"] = [["age", ">=", 12], ["age", "<=", 19]]
    differs = [f for f in premises.authoring_gate(bands(moved)) if f["code"] == premises.READING_DIFFERS]
    beyond = [*copy.deepcopy(BANDS["rules"]), {"id": "huge", "when": [["age", ">", 200]], "then": "raises:ValueError", "clause": "no one is that old"}]
    beyond[3]["when"] = [["age", ">=", 65], ["age", "<=", 200]]
    assert [f["detail"] for f in premises.authoring_gate(bands(beyond)) if f["code"] == premises.READING_DIFFERS] == [
        'the brief, as read, says "65 or older is \'senior\'" (senior), which the premises do not entail',
        "the premises say 'no one is that old' (huge), where the brief, as read, says \"65 or older is 'senior'\"",
    ]
    assert [f["detail"] for f in differs] == [
        'the brief, as read, says "0 through 12 is \'child\'" (child), which the premises do not entail',
        'the premises say "13 through 19 is \'teen\'" (teen), where the brief, as read, says "0 through 12 is \'child\'"',
    ]
    as_relation = {
        "status": "proposed",
        "inputs": {"age": "int"},
        "relations": [{"id": "band", "when": [], "holds": "(raised == 'ValueError') == (age < 0)", "clause": "a negative age is refused"}],
    }
    built = confirmed(seated("age-bands.form.json", {"age_band": as_relation}))
    assert [f for f in premises.authoring_gate(built) if f["code"] == premises.READING_DIFFERS] == []


# ── The verdict mapping, and a call the rules cannot read ────────────────────────────────────────────────────────


def said(say: str, rid: str, expected: str | None = None, kind: str = "relation", why: str | None = None) -> dict:
    """One premise's say at a call, as ``decide_records`` hands it to ``_verdict``."""
    return {"say": say, "by": [rid], "expected": expected, "clause": f"{rid}'s clause", "kind": kind, **({"why": why} if why else {})}


def test_premises_that_cannot_both_hold_at_the_call_are_a_spec_conflict_naming_them():
    """``_verdict``: rules inconsistent at the call, an outcome one premise forces and another refutes, and two
    refutations naming different values are each ``spec_conflict``, with no expected, by the premises in conflict."""
    inconsistent = {**said("conflict", "child", kind="rule"), "by": ["child", "teen"]}
    assert verdict(premises._verdict([inconsistent, said("refute", "loose", "1")], "returns:3")) == ("spec_conflict", None, ["child", "teen"])
    assert verdict(premises._verdict([said("force", "made", kind="rule"), said("refute", "broken")], "returns:3")) == ("spec_conflict", None, ["made", "broken"])
    assert verdict(premises._verdict([said("refute", "low", "1", kind="rule"), said("refute", "high", "2")], "returns:3")) == ("spec_conflict", None, ["low", "high"])


def test_a_refutation_is_cited_by_the_first_that_names_the_value_or_else_by_the_first_as_a_derived_negative_test():
    """``_verdict``: refutations that agree on the one value they name are a contradiction cited by the first that
    names it (rules before relations), its expected that value; when none names one, the first is cited and expected
    is ``!=<observed>``. A refutation outranks a premise that cannot be evaluated."""
    same = [said("refute", "plain"), said("refute", "low", "1", kind="rule"), said("refute", "also", "1"), said("cannot", "lost", why="relations_failed:NameError")]
    assert verdict(premises._verdict(same, "returns:3")) == ("contradicts:rule:low", "1", ["low"])
    assert premises._verdict(same, "returns:3")["grounds"] == [
        {"by": ["plain"], "expected": "!=3", "clause": "plain's clause"},
        {"by": ["low"], "expected": "1", "clause": "low's clause"},
        {"by": ["also"], "expected": "1", "clause": "also's clause"},
    ]
    unnamed = [said("refute", "first"), said("refute", "second")]
    assert verdict(premises._verdict(unnamed, "returns:'x'")) == ("contradicts:relation:first", "!='x'", ["first"])
    assert verdict(premises._verdict(unnamed, "raises:ValueError")) == ("contradicts:relation:first", "!=raises:ValueError", ["first"])


def test_a_premise_that_cannot_be_evaluated_is_cannot_tell_naming_why_before_any_agreement():
    """``_verdict``: with no refutation, a premise that cannot be evaluated makes the record ``cannot_tell``, its clause
    the first such premise's why and its by every such premise, even where another premise agrees."""
    says = [said("agree", "fine"), said("cannot", "one", why="relations_failed:not_boolean"), said("cannot", "two", why="relations_failed:NameError")]
    assert premises._verdict(says, "returns:3") == {"verdict": "cannot_tell", "expected": None, "clause": "relations_failed:not_boolean", "by": ["one", "two"]}


def test_at_a_call_entail_cannot_read_the_rules_cannot_tell():
    """``_rules_say``: the rules are decided by ``entail`` with the call pinned, and entail refuses a non-finite float
    (``UNSUPPORTED``: its float keys are exact over fractions, and infinity and NaN are none), so at such a call the
    rules say ``cannot`` and the witness cannot be told. A finite call to the same premises is decided as ever."""
    built = confirmed(seated("age-bands.form.json", {"age_band": {**BANDS, "inputs": {"age": "float"}}}, {}))
    compiled = premises.compile_premises(built, "age_band")
    for age in (float("inf"), float("-inf"), float("nan")):
        rules = premises._rules_say(compiled, {"age": age}, "returns:'senior'")
        assert (rules["say"], rules["expected"]) == ("cannot", None), age
    for call in ("age_band(age=1e999)", "age_band(age=-1e999)"):
        assert verdict(premises.decide_witness(built, "age_band", returns(call, "'senior'"))) == ("cannot_tell", None, []), call
    assert verdict(premises.decide_witness(built, "age_band", returns("age_band(age=70.0)", "'senior'"))) == ("entailed", None, ["senior"])


# ── The closure: outside its refusals, a function stated by relations returns (the integrator, 2026-11-12) ────────


def test_outside_its_refusals_a_function_stated_by_relations_returns():
    """A refusal reads "raises Exc exactly when P"; the closure adds that where every refusal condition is decided and
    False the call returns. So a property-only function cannot pass by raising another exception outside its
    refusals: the raise is refuted, cited as the closure, its expected ``!=raises:<Name>``. Inside a refusal the
    refusal decides, and a call that returns is left to the relations (the closure never decides a value)."""
    built = confirmed(seated("ranges.form.json", {"merge_ranges": RANGES}, {}))
    judged = premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(1, 2)])", "TypeError"))
    assert judged == {"verdict": "contradicts:relation:returns", "expected": "!=raises:TypeError", "clause": "Outside its refusals, it returns.", "by": ["returns"]}
    assert contract._derived_ok([{"call": "merge_ranges([(1, 2)])", "expected": judged["expected"], "clause": judged["clause"], "provenance": "premise", "witness": {}}])
    assert verdict(premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(1, 2)])", "ValueError"))) == ("contradicts:relation:refuses_reversed", "!=raises:ValueError", ["refuses_reversed"])
    assert verdict(premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(3, 1)])", "ValueError"))) == ("entailed", None, ["refuses_reversed", "apart"])
    assert verdict(premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(3, 1)])", "TypeError"))) == ("contradicts:relation:refuses_reversed", "raises:ValueError", ["refuses_reversed"])
    assert verdict(premises.decide_witness(built, "merge_ranges", returns("merge_ranges([(1, 2)])", "[(1, 2)]"))) == ("entailed", None, ["apart"])
    assert "  Outside its refusals, it returns.\n" in premises.restatement(premises.compile_premises(built, "merge_ranges"))


def test_the_closure_holds_with_no_refusal_and_never_where_a_refusal_is_open_or_unreadable():
    """With no refusal at all, every call must return. Where a refusal condition is SILENT the case is open, and where
    it cannot be evaluated nothing is decided by it: in neither does the closure apply."""
    apart_only = confirmed(seated("ranges.form.json", {"merge_ranges": {**RANGES, "relations": RANGES["relations"][1:]}}, {}))
    assert verdict(premises.decide_witness(apart_only, "merge_ranges", raised("merge_ranges([])", "IndexError"))) == ("contradicts:relation:returns", "!=raises:IndexError", ["returns"])
    opened = {**RANGES["relations"][0], "holds": "(raised == 'ValueError') == (SILENT if len(ranges) > 3 else any(s > e for s, e in ranges))"}
    silent = confirmed(seated("ranges.form.json", {"merge_ranges": {**RANGES, "relations": [opened, RANGES["relations"][1]]}}, {}))
    # An open region stays open: neither the closure nor a guarded property speaks to a raise there.
    open_raise = raised("merge_ranges([(1, 2), (3, 4), (5, 6), (7, 8)])", "TypeError")
    assert verdict(premises.decide_witness(silent, "merge_ranges", open_raise)) == ("not_entailed", None, [])
    assert verdict(premises.decide_witness(silent, "merge_ranges", returns("merge_ranges([(1, 2), (3, 4), (5, 6), (7, 8)])", "[(1, 2), (3, 4), (5, 6), (7, 8)]"))) == ("entailed", None, ["apart"])
    assert verdict(premises.decide_witness(silent, "merge_ranges", raised("merge_ranges([(1, 2)])", "TypeError")))[0] == "contradicts:relation:returns"
    unreadable = {**RANGES["relations"][0], "holds": "(raised == 'ValueError') == any(s > e for s, e in ranges)"}
    broken = confirmed(seated("ranges.form.json", {"merge_ranges": {**RANGES, "relations": [unreadable, RANGES["relations"][1]]}}, {}))
    judged = premises.decide_witness(broken, "merge_ranges", raised("merge_ranges([1])", "TypeError"))
    assert (judged["verdict"], judged["by"]) == ("cannot_tell", ["refuses_reversed"])


def test_a_definition_still_names_the_value_and_rules_close_their_own_outcomes():
    """Where a definition applies it names the value a raise should have been, so the closure only agrees with it.
    A function with rules is closed by its declared results, never by the closure, and its restatement does not say
    it returns outside refusals."""
    built = bill(domains={})
    assert verdict(premises.decide_witness(built, "total_cents", raised("total_cents(15, 9, 12, 125)", "TypeError"))) == ("contradicts:relation:invoice", "197", ["invoice"])
    assert "Outside its refusals" not in premises.restatement(premises.compile_premises(bands(), "age_band"))
    assert verdict(premises.decide_witness(bands(), "age_band", raised("age_band(age=7)", "TypeError"))) == ("contradicts:rule:child", "'child'", ["child"])


# ── A domain over a collection's elements ────────────────────────────────────────────────────────────────────────

PAIRS = "all(isinstance(s, int) and isinstance(e, int) for s, e in ranges)"


def test_a_domain_can_type_a_collections_elements():
    """"A list of (start, end) pairs of ints" is a domain: ``all``/``any`` over one generator whose iterable is a
    parameter, with a name or tuple target. A malformed element (one that does not unpack, or is of another type)
    puts the call outside the domain, never a crash; nothing else new is admitted."""
    for domain in (PAIRS, "any(x > 0 for x in ranges)", "all(a for (a, (b, c)) in ranges)", f"len(ranges) < 50 and {PAIRS}"):
        assert contract._domain_ok(domain), domain
    for domain in ("all(x for x in ranges if x)", "all(x for x in range(3))", "all(x for x in ranges for y in ranges)", "sorted(x for x in ranges)", "(x for x in ranges)", "all(all(y for y in x) for x in ranges)", "all(x for x[0] in ranges)"):
        assert not contract._domain_ok(domain), domain
    node = contract._find(seated("ranges.form.json", {}, {"merge_ranges": PAIRS}), "merge_ranges")[0]
    inside = {"[(1, 2), (3, 4)]": False, "[]": False, "[[1, 2]]": False, "[(1, 'x')]": True, "[(1,)]": True, "[(1, 2, 3)]": True, "[1, 2]": True, "'ab'": True, "5": True}
    assert {call: premises.outside_domain(node, {"call": f"merge_ranges({call})"}) for call in inside} == inside
    built = confirmed(seated("ranges.form.json", {"merge_ranges": RANGES}, {"merge_ranges": PAIRS}))
    assert premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(1, 'x')])", "TypeError"))["verdict"] == "outside_domain"
    assert premises.decide_witness(built, "merge_ranges", raised("merge_ranges([(1, 2)])", "TypeError"))["verdict"] == "contradicts:relation:returns"
    assert premises.outside_domain({**node, "domain": "all(nothing > 0 for x in ranges)"}, {"call": "merge_ranges([(1, 2)])"}) is False  # undecidable: inside


# ── A definition compares type and value, as rules do ────────────────────────────────────────────────────────────


def test_a_definition_compares_the_result_by_type_and_value():
    """``result == E`` in a recognised definition is held by type and value, as rules compare outcomes: 3.0 and True
    equal 3 and 1 in value and are refuted with the int expected; the int is entailed. The open form is held the same
    way. A property keeps Python's own ``==``, since its author wrote the comparison."""
    built = bill(domains={})
    for observed, expected in (("3.0", "3"), ("3", None)):
        judged = premises.decide_witness(built, "total_cents.excess_units", returns("excess_units(5, 2)", observed))
        assert verdict(judged) == (("contradicts:relation:excess", expected, ["excess"]) if expected else ("entailed", None, ["excess"])), observed
    assert verdict(premises.decide_witness(built, "total_cents.excess_units", returns("excess_units(3, 2)", "True"))) == ("contradicts:relation:excess", "1", ["excess"])
    assert verdict(premises.decide_witness(built, "total_cents.excess_units", returns("excess_units(3, 2)", "1"))) == ("entailed", None, ["excess"])
    opened = copy.deepcopy(BILL)
    opened["excess_units"]["relations"][0]["holds"] = "SILENT if used > 100 else result == (used - included if used > included else 0)"
    opened_built = confirmed(seated("usage-bill.form.json", opened, {}))
    assert verdict(premises.decide_witness(opened_built, "total_cents.excess_units", returns("excess_units(5, 2)", "3.0"))) == ("contradicts:relation:excess", "3", ["excess"])
    assert verdict(premises.decide_witness(opened_built, "total_cents.excess_units", returns("excess_units(500, 2)", "3.0"))) == ("not_entailed", None, [])
    loose = copy.deepcopy(BILL)
    loose["excess_units"]["relations"][0]["holds"] = "raised is not None or result == (used - included if used > included else 0)"
    loose_built = confirmed(seated("usage-bill.form.json", loose, {}))
    assert verdict(premises.decide_witness(loose_built, "total_cents.excess_units", returns("excess_units(5, 2)", "3.0"))) == ("entailed", None, ["excess"])


def test_an_obligation_held_by_an_intent_test_must_name_one_that_exists():
    """An ``unexpressed`` obligation (one premises cannot decide) may name the intent test that holds it. No confirmer
    can read the tests, so the gate at least checks the name is real: a test the function's intent tests do not define
    is ``premises:held_by_missing:<name>``. The restatement shows the cited test's code, so whether it really holds the
    obligation is judged, not taken on the author's word."""
    built = seated("ranges.form.json", {"merge_ranges": {**copy.deepcopy(RANGES), "unexpressed": [
        {"clause": "The input list is not modified.", "held_by": "an intent test", "test": "test_merge_ranges_leaves_its_input_alone"}]}})
    assert [f for f in premises.authoring_gate(confirmed(built)) if f["code"].startswith(premises.HELD_BY_MISSING)] == []
    contract._find(built, "merge_ranges")[0]["premises"]["unexpressed"][0]["test"] = "test_that_does_not_exist"
    assert [f["code"] for f in premises.authoring_gate(confirmed(built)) if f["code"].startswith(premises.HELD_BY_MISSING)] == [premises.HELD_BY_MISSING + "test_that_does_not_exist"]


def test_a_confirmation_binds_the_code_of_the_test_an_obligation_cites():
    """The cited test's code is in the restatement, with what of the intent tests it reaches (a helper it calls), so the
    confirmation's digest covers it. Weakening the test, or the helper it uses, after a confirmation leaves the premises
    unconfirmed; laying the same code out differently does not."""
    built = seated("ranges.form.json", {"merge_ranges": {**copy.deepcopy(RANGES), "unexpressed": [
        {"clause": "The input list is not modified.", "held_by": "an intent test", "test": "test_kept"}]}})
    tests = contract._find(built, "merge_ranges")[0]["intent_test"]
    tests["source"] += "\n\nUNSORTED = [(3, 4), (1, 2)]\n\ndef unchanged(given):\n    before = list(given)\n    merge_ranges(given)\n    assert given == before\n\ndef test_kept():\n    unchanged(UNSORTED)\n"
    held = confirmed(built)
    assert premises.state(held, "merge_ranges") == "known"
    text = premises.restatement(premises.compile_premises(held, "merge_ranges"))
    assert "      def test_kept():" in text and "      def unchanged(given):" in text and "      UNSORTED = [(3, 4), (1, 2)]" in text
    for edit, after in (
        (("    unchanged(UNSORTED)\n", "    pass\n"), premises.UNCONFIRMED),
        (("    assert given == before\n", "    assert True\n"), premises.UNCONFIRMED),
        (("UNSORTED = [(3, 4), (1, 2)]", "UNSORTED = [(1, 2)]"), premises.UNCONFIRMED),
        (("def test_kept():\n    unchanged(UNSORTED)", "def test_kept():\n    unchanged( UNSORTED )  # the same code"), "known"),
    ):
        changed = copy.deepcopy(held)
        source = contract._find(changed, "merge_ranges")[0]["intent_test"]
        assert source["source"].count(edit[0]) == 1
        source["source"] = source["source"].replace(*edit)
        assert premises.state(changed, "merge_ranges") == after, edit


# ── Effects: what a call does to its arguments (docs/ARCHITECTURE.md, item 16) ──────────────────────────────────────

UNMODIFIED = {"id": "unmodified", "when": [], "holds": "after.ranges == ranges", "clause": "The input list is not modified."}
NEW_LIST = {"id": "new_list", "when": [], "holds": "raised is not None or result is not after.ranges", "clause": "Return a new list"}


def shipped_ranges(*extra: dict) -> dict:
    """Use the shipped behavioral clauses with just the effects supplied by this test."""
    given = json.loads((EXAMPLES / "ranges.form.json").read_text())["body"][0]["premises"]
    given = {key: copy.deepcopy(value) for key, value in given.items() if key not in ("confirmation", "authored", "unexpressed")}
    baseline = [row for row in given["relations"] if row["id"] not in ("unmodified", "new_list")]
    return {**given, "status": "proposed", "relations": [*baseline, *copy.deepcopy(list(extra))]}


def test_after_is_read_only_as_an_attribute_naming_a_declared_input():
    """``after.<input>`` is the argument object after the call; ``after`` read any other way is refused, and so is
    every relation of a function with a parameter named ``after``, where the name would mean two things."""
    names, inputs = {"ranges", "merge_ranges"}, {"ranges"}
    for holds in (UNMODIFIED["holds"], NEW_LIST["holds"], "after.ranges.count((1, 2)) == ranges.count((1, 2))"):
        assert contract._relation_ok(holds, names, inputs), holds
    for holds in ("after == ranges", "after['ranges'] == ranges", "after.other == ranges", "after(ranges)", "after.__class__ is list", "all(after for after in ranges)", "all(True for after.ranges in [ranges])"):
        assert not contract._relation_ok(holds, names, inputs), holds
    assert not contract._relation_ok(UNMODIFIED["holds"], names)  # no declared inputs given: no after.<input> either
    assert not contract._relation_ok("result == after + 1", {"after"}, {"after"})
    assert not contract._relation_ok("result == 1", {"after"}, {"after"})
    assert contract.RELATION_AFTER not in contract.RELATION_NAMES  # the evaluator binds every RELATION_NAMES name
    built = seated("ranges.form.json", {"merge_ranges": shipped_ranges(UNMODIFIED)})
    contract._find(built, "merge_ranges")[0]["premises"]["relations"][-1]["holds"] = "after.other == ranges"
    assert premises.compile_premises(built, "merge_ranges") == "premises:uncompilable:structure"


def test_a_relation_that_reads_after_compiles_as_an_effect_and_always_as_a_property():
    """An effect is marked and is a property whatever its form: a definition's or a refusal's shape over ``after``
    neither defines the result nor refuses a call, so no reference ever reads ``after``."""
    looks_defining = {"id": "same", "when": [], "holds": "result == after.ranges", "clause": "returns the input"}
    looks_refusing = {"id": "touched", "when": [], "holds": "(raised == 'ValueError') == (after.ranges != ranges)", "clause": "refused where changed"}
    compiled = premises.compile_premises(seated("ranges.form.json", {"merge_ranges": shipped_ranges(UNMODIFIED, NEW_LIST, looks_defining, looks_refusing)}), "merge_ranges")
    by_id = {r["id"]: r for r in compiled["relations"]}
    assert premises.effects(compiled) == ["unmodified", "new_list", "same", "touched"]
    for rid in premises.effects(compiled):
        assert by_id[rid]["effect"] is True and (by_id[rid]["defines"], by_id[rid]["open"], by_id[rid]["refusal"]) == (None, None, None), rid
    assert not any(by_id[rid]["effect"] for rid in ("refuses_reversed", "tuples", "same_cover", "apart", "nonempty"))
    assert by_id["refuses_reversed"]["refusal"] == {"exception": "ValueError", "cond": "any((s > e for s, e in ranges))"}


def test_the_restatement_explains_before_and_after_only_where_an_effect_is_stated():
    """The line saying what before and after mean appears only beside an effect, and an effect is stated as one. No
    other restatement changes, so every shipped example's confirmation still matches its premises."""
    text = premises.restatement(premises.compile_premises(seated("ranges.form.json", {"merge_ranges": shipped_ranges(UNMODIFIED, NEW_LIST)}), "merge_ranges"))
    assert "  Relation unmodified: always, this effect holds: after.ranges == ranges. The brief: \"The input list is not modified.\"\n" in text
    assert "  Relation new_list: always, this effect holds: raised is not None or result is not after.ranges. The brief: \"Return a new list\"\n" in text
    assert "  " + premises.EFFECTS.format(named="after.ranges is the object passed as ranges") + "\n" in text
    assert "  Outside its refusals, it returns.\n" in text and "Not decided by these premises" not in text
    plain = premises.restatement(premises.compile_premises(seated("ranges.form.json", {"merge_ranges": shipped_ranges()}), "merge_ranges"))
    assert "after" not in plain and "effect" not in plain
    for path in sorted(EXAMPLES.glob("*.form.json")):
        code, built = contract.seat_contract(json.loads(path.read_text()))
        assert code == "ok", path.name
        for qualname in contract.call_order(built):
            assert premises.state(built, qualname) == "known", (path.name, qualname)
            compiled = premises.compile_premises(built, qualname)
            assert ("after.<input>" in premises.restatement(compiled)) == bool(premises.effects(compiled))


def test_an_effect_is_unobserved_on_a_record_and_neither_refutes_nor_confirms_it(monkeypatch):
    """A record carries no after-state, so an effect relation is never sent to the evaluator and is named unobserved
    at every record: with the effects added, every record is decided exactly as without them, and no effect is cited.
    A function stated by effects alone decides nothing on a record, not even through the closure."""
    plain = confirmed(seated("ranges.form.json", {"merge_ranges": shipped_ranges()}))
    effected = confirmed(seated("ranges.form.json", {"merge_ranges": shipped_ranges(UNMODIFIED, NEW_LIST)}))
    records = [
        returns("merge_ranges([(1, 3), (2, 4)])", "[(1, 4)]", "r0"),
        returns("merge_ranges([(1, 3), (2, 4)])", "[(1, 3), (2, 4)]", "r1"),
        returns("merge_ranges([])", "[]", "r2"),
        raised("merge_ranges([(3, 1)])", "ValueError", "r3"),
        raised("merge_ranges([(1, 2)])", "TypeError", "r4"),
        returns("merge_ranges([(3, 1)])", "[]", "r5"),
    ]
    sent: list = []
    real = premises._evaluate

    def evaluate(spec, eng=None, timeout_s=120):
        sent.append([r["id"] for r in spec.get("relations") or []])
        return real(spec, eng, timeout_s)

    monkeypatch.setattr(premises, "_evaluate", evaluate)
    code, judged = premises.decide_records(effected, "merge_ranges", records)
    assert code == "checked" and judged == premises.decide_records(plain, "merge_ranges", records)[1]
    assert sent[0] == ["refuses_reversed", "tuples", "same_cover", "apart", "nonempty"]
    assert not {"unmodified", "new_list"} & {i for j in judged.values() for i in j["by"]}
    assert verdict(judged["r4"]) == ("contradicts:relation:returns", "!=raises:TypeError", ["returns"])
    only = confirmed(seated("ranges.form.json", {"merge_ranges": {"status": "proposed", "inputs": {"ranges": "list"}, "relations": [UNMODIFIED, NEW_LIST]}}))
    compiled = premises.compile_premises(only, "merge_ranges")
    assert not premises._closes(compiled) and "Outside its refusals" not in premises.restatement(compiled)
    sent.clear()
    code, judged = premises.decide_records(only, "merge_ranges", records)
    assert code == "checked" and all(verdict(j) == ("not_entailed", None, []) for j in judged.values()) and len(judged) == len(records) and sent == []

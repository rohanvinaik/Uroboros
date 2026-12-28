"""The teacher's questions and the contract revision their answers make (uroboros.harness.answer; docs/ARCHITECTURE.md,
The build, item 2)."""

from __future__ import annotations

import ast
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from uroboros.harness import answer, contract, decisions

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def undeclared(form: dict) -> dict:
    """The usage-billing brief as first authored, before its input domain was declared: these tests exercise the
    path where the intent does not decide negative inputs, so the shipped example's domain is removed."""
    for node in form.get("body") or []:
        node.pop("domain", None)
    return form
TOTAL = "total_cents"
EXCESS = "total_cents.excess_units"


# ── Scaffolding ──────────────────────────────────────────────────────────────────────────────────────────────────


def seated(name: str = "usage-bill.form.json") -> dict:
    """The example seated without its premises: the questions and answers read the junction's records and the
    contract's tests, never the premises (``tests/test_premises.py`` owns those)."""
    form = json.loads((EXAMPLES / name).read_text())
    for member in form["body"]:
        member.pop("premises", None)
    code, built = contract.seat_contract(undeclared(form) if name == "usage-bill.form.json" else form)
    assert code == "ok" and contract.contract_verdict(built) == "ok"
    return built


def expr(source: str) -> dict:
    return contract.json_from_ast(ast.parse(source, mode="eval").body)[1]


def filled(built: dict, excess: str = "0 if used <= included else used - included", metered: str = "excess_units(used, included) * rate_cents") -> dict:
    code, built = contract.fill(built, EXCESS, {"holes": {"result": expr(excess)}})
    assert code == "filled"
    code, built = contract.fill(built, TOTAL, {"holes": {"metered_charge": expr(metered)}})
    assert code == "filled"
    return built


def record(rid: str, call: str, returns: str | None = None, raises: str | None = None, message: str | None = None, mutant: str = "") -> dict:
    """A junction record; ``mutant_id`` is empty by default, as Detective's pinned-property store leaves it."""
    observed = {"returns": returns} if raises is None else {"raises": raises, "message": message}
    return {"id": rid, "call": call, "observed": observed, "mutant_id": mutant, "category": "BOUNDARY", "source": "test_file"}


def handback(function: str, rec: dict, ending: str = decisions.INTENT_NOT_ENTAILED) -> dict:
    judged = {"verdict": "not_entailed", "expected": None, "clause": None}
    return {"function": function, "ending": ending, "evidence": {"record": rec, "judged": judged}, "receivers": decisions.handback_receivers(ending), "decisions": list(decisions.RECEIVER_DECISIONS)}


def junction(records: list, handbacks: list, check: str = "checked") -> dict:
    return {"judge": "gemma4-12b", "writer": "qwen3.5-4b", "self_judged": False, "pin_file": "tests/detective/x.py", "pin_digest": "0" * 64,
            "check": check, "records": records, "judged": {}, "derived": [], "handbacks": handbacks}


def derived(call: str, expected: str, clause: str, rec: dict) -> dict:
    return {"call": call, "expected": expected, "clause": clause, "provenance": "judge", "witness": rec}


def with_derived(built: dict, qualname: str, *items: dict) -> dict:
    contract._find(built, qualname)[0]["intent_test"]["derived"] = list(items)
    assert contract.contract_verdict(built) == "ok"
    return built


def answered(asked: dict, *answers: dict) -> dict:
    """Answers explicitly attributed to this fixture's independent model call."""
    return {"format": answer.ANSWERS_FORMAT, "contract_digest": asked["contract_digest"], "answers": list(answers),
            "confirmer": {"kind": "model", "model": "test-answer-model", "call": "test-answer-call"}}


def node(built: dict, qualname: str) -> dict:
    return contract._find(built, qualname)[0]


def run_intent_tests(built: dict, module: str) -> dict:
    """Every intent test of ``built``, run against ``module`` (Python source defining its functions): name -> "pass" or
    the failure's type. The tests' own import line is the module's, so the source is exec'd in its place."""
    status, tests = contract.render_tests(built)
    assert status == "ok"
    space: dict = {}
    exec(compile(module, "usage_bill.py", "exec"), space)  # noqa: S102 — controlled fixture source
    body = "\n".join(line for line in tests.splitlines() if not line.startswith("from usage_bill import"))
    exec(compile(body, "test_usage_bill.py", "exec"), space)  # noqa: S102 — intent source derived from controlled fixtures
    out = {}
    for name in [n for n in space if n.startswith("test_")]:
        try:
            space[name]()
            out[name] = "pass"
        except AssertionError:
            out[name] = "AssertionError"
    return out


RIGHT = "def excess_units(used, included):\n    return 0 if used <= included else used - included\n\n\ndef total_cents(used, included, rate_cents, base_cents):\n    return base_cents + excess_units(used, included) * rate_cents\n"
NEGATIVE = "total_cents(used=0, included=0, rate_cents=-1, base_cents=0)"


# ── questions ────────────────────────────────────────────────────────────────────────────────────────────────────


def test_only_a_record_the_intent_does_not_decide_is_asked():
    """An ``ask`` comes from an ``intent:not_entailed`` hand-back alone: a contradiction, a record the judge could not
    tell, and an entailed pin are not questions for the teacher."""
    built = seated()
    undecided = record("r0", NEGATIVE, returns="0")
    others = [record(f"r{i}", f"total_cents(used={i}, included=0, rate_cents=1, base_cents=0)", returns=str(i), mutant=f"m{i}") for i in (1, 2)]
    hands = [handback(TOTAL, undecided), handback(TOTAL, others[0], decisions.INTENT_CONTRADICTS), handback(TOTAL, others[1], decisions.INTENT_CANNOT_TELL)]
    asked = answer.questions(built, "run/contract.json", {TOTAL: junction([undecided, *others], hands)})
    assert [(q["kind"], q["function"], q["call"]) for q in asked["questions"]] == [("ask", TOTAL, NEGATIVE)]
    question = asked["questions"][0]
    assert question["observed"] == {"returns": "0"} and question["derived"] is None and question["mutant_id"] == ""
    assert question["clauses"][0] == node(built, TOTAL)["doc"]["prose"] and question["clauses"][1].startswith("covers[0]: ")


def test_questions_name_the_snapshot_they_were_asked_of():
    """The questions carry the snapshot's path as given and ``contract.contract_digest`` of it: the answers must carry
    the same digest."""
    built = seated()
    asked = answer.questions(built, Path("run/round_00/contract.json"), {})
    assert asked == {"format": "uroboros.questions/1", "contract": "run/round_00/contract.json", "contract_digest": contract.contract_digest(built), "questions": []}


def test_each_derived_test_is_a_confirm_with_the_cited_clause_first():
    """A ``confirm`` per derived intent test, carrying the test itself, the witness's observed value and mutant, and
    the clause the judge cited before the rest of the intent; a junction is not needed to confirm."""
    rec = record("r3", "excess_units(used=9, included=9)", returns="1", mutant="m7")
    built = with_derived(seated(), EXCESS, derived("excess_units(used=9, included=9)", "0", "At or below the allowance the result is zero.", rec))
    asked = answer.questions(built, "c.json", None)
    [question] = asked["questions"]
    assert (question["kind"], question["function"], question["call"], question["observed"], question["mutant_id"]) == ("confirm", EXCESS, "excess_units(used=9, included=9)", {"returns": "1"}, "m7")
    assert question["derived"] == node(built, EXCESS)["intent_test"]["derived"][0]
    assert question["clauses"][0] == "At or below the allowance the result is zero." and node(built, EXCESS)["doc"]["prose"] in question["clauses"]


def test_a_derived_test_computed_from_confirmed_premises_is_never_a_question():
    """A derived test with provenance ``premise`` was computed from premises the teacher confirmed, so it asks
    nothing; only a model judge's reading (``judge``) is a ``confirm``."""
    rec = record("r3", "excess_units(used=9, included=9)", returns="1")
    computed = {**derived("excess_units(used=9, included=9)", "0", "the units used above the allowance", rec), "provenance": "premise"}
    built = with_derived(seated(), EXCESS, computed)
    assert answer.questions(built, "c.json", None)["questions"] == []
    judged = derived("excess_units(used=10, included=9)", "1", "the units used above the allowance", rec)
    built = with_derived(seated(), EXCESS, computed, judged)
    assert [(q["kind"], q["derived"]["provenance"]) for q in answer.questions(built, "c.json", None)["questions"]] == [("confirm", "judge")]


def test_records_at_one_call_are_one_question_whose_coverage_counts_its_pins():
    """Every record at the same call is decided by one answer, so it is asked once, and its coverage (κ) is the number
    of records Detective pinned at that call, each separating the code from a neighbour; a call is the same call
    however it is spaced."""
    built = seated()
    first, second = record("r0", NEGATIVE, returns="0"), record("r1", NEGATIVE.replace(", ", ","), returns="0")
    again = record("r2", NEGATIVE, returns="0")
    asked = answer.questions(built, "c.json", {TOTAL: junction([first, second, again], [handback(TOTAL, first), handback(TOTAL, second)])})
    assert [(q["call"], q["coverage"], q["mutant_id"]) for q in asked["questions"]] == [(NEGATIVE, 3, "")]


def test_coverage_counts_the_pinned_records_at_the_call_and_is_at_least_one():
    """κ counts what Detective pinned and nothing else: the records at this call (not mutant ids, which the store
    leaves empty), never records at another call or an unread pin, and 1 for a fact with no record this play."""
    assert answer.coverage([], "f(x=1)") == 1
    pins = [{"id": "r0", "call": "f(x=1)", "mutant_id": ""}, {"id": "r1", "call": "f(x=1)", "mutant_id": ""}, {"id": "r2", "call": "f(x=2)"}, {"id": "r3", "unread": "form"}]
    assert answer.coverage(pins, "f(x = 1)") == 2


def test_a_junction_whose_judge_left_no_verdicts_asks_nothing():
    """Only a junction whose check is ``checked`` asks: one whose judge call failed hands its records back
    ``intent:unchecked`` instead, and a junction that records no check is not read as checked. The contract's derived
    tests are still confirms."""
    undecided = record("r0", NEGATIVE, returns="0")
    call = "excess_units(used=9, included=9)"
    built = with_derived(seated(), EXCESS, derived(call, "0", "covers[0]", record("r1", call, returns="1")))
    for junctions in ({TOTAL: junction([undecided], [handback(TOTAL, undecided)], check="call_error:timeout")},
                      {TOTAL: {k: v for k, v in junction([undecided], [handback(TOTAL, undecided)]).items() if k != "check"}}):
        assert [q["kind"] for q in answer.questions(built, "c.json", junctions)["questions"]] == ["confirm"]


def test_questions_go_out_highest_coverage_first_with_ties_in_call_order():
    """The completeness equation: teach the facts that resolve most first. Ties keep the order asked: functions
    bottom-up, a function's asks before its confirms. Ids number the order sent, from q0."""
    low_excess = record("r0", "excess_units(used=0, included=-1)", returns="1", mutant="a")
    hub = [record(f"r{i}", NEGATIVE, returns="0", mutant=f"b{i}") for i in range(3)]
    low_total = record("r9", "total_cents(used=1, included=0, rate_cents=1, base_cents=-1)", returns="0", mutant="c")
    confirm = derived("excess_units(used=9, included=9)", "0", "zero at the allowance", record("r5", "excess_units(used=9, included=9)", returns="1", mutant="d"))
    built = with_derived(seated(), EXCESS, confirm)
    junctions = {EXCESS: junction([low_excess], [handback(EXCESS, low_excess)]), TOTAL: junction([*hub, low_total], [handback(TOTAL, hub[0]), handback(TOTAL, low_total)])}
    asked = answer.questions(built, "c.json", junctions)
    assert [(q["id"], q["kind"], q["function"], q["coverage"]) for q in asked["questions"]] == [
        ("q0", "ask", TOTAL, 3), ("q1", "ask", EXCESS, 1), ("q2", "confirm", EXCESS, 1), ("q3", "ask", TOTAL, 1),
    ]


def test_fences_follow_the_asks_and_confirms_for_each_survivor_the_person_must_settle():
    """A ``fence`` for each μ⁻ survivor whose verdict class is candidate_equivalent or killable, and none for an instrument
    gap (crash_only). The asks and confirms keep their coverage order and their ids; the fences come after them, in
    contract call order then survivor order, and the whole list is numbered last. Without the survivors, nothing changes."""
    hub = [record(f"r{i}", NEGATIVE, returns="0", mutant=f"b{i}") for i in range(3)]
    low_total = record("r9", "total_cents(used=1, included=0, rate_cents=1, base_cents=-1)", returns="0", mutant="c")
    low_excess = record("r0", "excess_units(used=0, included=-1)", returns="1", mutant="a")
    confirm = derived("excess_units(used=9, included=9)", "0", "zero at the allowance", record("r5", "excess_units(used=9, included=9)", returns="1", mutant="d"))
    built = with_derived(seated(), EXCESS, confirm)
    junctions = {EXCESS: junction([low_excess], [handback(EXCESS, low_excess)]), TOTAL: junction([*hub, low_total], [handback(TOTAL, hub[0]), handback(TOTAL, low_total)])}
    survivors = {
        EXCESS: {"standing": "incomplete", "survivors": [
            {"mutant_id": "OUTPUT_k", "verdict_class": "killable", "operator": "const", "meaning": contract.OUTPUT_OPERATORS["const"], "witness": {"args": [1, 2], "original": "7", "mutant": "0", "state_pins": None}},
            {"mutant_id": "OUTPUT_x", "verdict_class": "crash_only", "operator": "none", "meaning": contract.OUTPUT_OPERATORS["none"], "witness": None},
            {"mutant_id": "OUTPUT_e", "verdict_class": "candidate_equivalent", "operator": "id", "meaning": contract.OUTPUT_OPERATORS["id"], "witness": None},
        ]},
        TOTAL: {"standing": "incomplete", "survivors": [{"mutant_id": "OUTPUT_t", "verdict_class": "candidate_equivalent", "operator": "none", "meaning": contract.OUTPUT_OPERATORS["none"], "witness": None}]},
    }
    plain = answer.questions(built, "c.json", junctions)
    assert [(q["id"], q["kind"], q["function"], q["coverage"]) for q in plain["questions"]] == [
        ("q0", "ask", TOTAL, 3), ("q1", "ask", EXCESS, 1), ("q2", "confirm", EXCESS, 1), ("q3", "ask", TOTAL, 1),
    ]
    assert answer.questions(built, "c.json", junctions, None) == plain
    asked = answer.questions(built, "c.json", junctions, survivors)
    assert asked["questions"][:4] == plain["questions"]
    assert asked["questions"][4:] == [
        {"id": "q4", "kind": "fence", "function": EXCESS, "mutant_id": "OUTPUT_k", "verdict_class": "killable", "meaning": contract.OUTPUT_OPERATORS["const"], "witness": {"args": [1, 2], "original": "7", "mutant": "0", "state_pins": None}},
        {"id": "q5", "kind": "fence", "function": EXCESS, "mutant_id": "OUTPUT_e", "verdict_class": "candidate_equivalent", "meaning": contract.OUTPUT_OPERATORS["id"], "witness": None},
        {"id": "q6", "kind": "fence", "function": TOTAL, "mutant_id": "OUTPUT_t", "verdict_class": "candidate_equivalent", "meaning": contract.OUTPUT_OPERATORS["none"], "witness": None},
    ]


def test_a_function_with_only_fences_still_appears_and_a_function_the_line_did_not_read_has_none():
    built = seated()
    entry = {"standing": "incomplete", "survivors": [{"mutant_id": "OUTPUT_t", "verdict_class": "killable", "meaning": "DIFF", "witness": {"args": [1], "original": "2", "mutant": "-2", "state_pins": None}}]}
    asked = answer.questions(built, "c.json", {}, {TOTAL: entry})
    assert [(q["id"], q["kind"], q["function"]) for q in asked["questions"]] == [("q0", "fence", TOTAL)]
    assert answer.questions(built, "c.json", {}, {EXCESS: {"standing": "unmeasured", "survivors": []}})["questions"] == []


# ── apply_answers: what each answer writes ───────────────────────────────────────────────────────────────────────


def ask_one(built: dict, rec: dict, function: str = TOTAL) -> dict:
    return answer.questions(built, "c.json", {function: junction([rec], [handback(function, rec)])})


def test_an_expected_value_becomes_an_authored_test_the_right_code_passes_and_a_wrong_one_fails():
    """``expected``: an authored intent test, ``test_<function>_answer_<qid>``, asserting the teacher's value at the
    call. It is executable intent: the right code passes it, a code that gives another value fails it."""
    built = seated()
    asked = ask_one(built, record("r0", NEGATIVE, returns="-0"))
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "expected", "value": " 0 "}))
    assert code == "revised" and contract.contract_verdict(revised) == "ok"
    assert "def test_total_cents_answer_q0():" in node(revised, TOTAL)["intent_test"]["source"]
    assert f"assert {NEGATIVE} == 0" in node(revised, TOTAL)["intent_test"]["source"]
    assert run_intent_tests(revised, RIGHT)["test_total_cents_answer_q0"] == "pass"
    wrong = RIGHT.replace("base_cents + excess_units(used, included) * rate_cents", "base_cents + 1")
    assert run_intent_tests(revised, wrong)["test_total_cents_answer_q0"] == "AssertionError"


def test_an_intended_return_is_pinned_as_observed():
    """``intended``: the observed value is meant, so the authored test asserts it."""
    built = seated()
    asked = ask_one(built, record("r0", NEGATIVE, returns="0"))
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "intended"}))
    assert code == "revised"
    assert f"assert {NEGATIVE} == 0" in node(revised, TOTAL)["intent_test"]["source"]
    assert run_intent_tests(revised, RIGHT)["test_total_cents_answer_q0"] == "pass"


def test_an_intended_raise_is_pinned_by_its_type_and_message():
    """An intended raise asserts the exception as observed: its class by name (no import needed) and its message; a
    return, another type or another message fails the test."""
    built = seated()
    call = "total_cents(used='a', included=0, rate_cents=1, base_cents=0)"
    message = "'<=' not supported between instances of 'str' and 'int'"
    asked = ask_one(built, record("r0", call, raises="TypeError", message=message))
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "intended"}))
    assert code == "revised" and contract.contract_verdict(revised) == "ok"
    assert run_intent_tests(revised, RIGHT)["test_total_cents_answer_q0"] == "pass"
    returns = RIGHT.replace("return base_cents +", "return 0 if isinstance(used, str) else base_cents +")
    other = RIGHT.replace("return base_cents +", "if isinstance(used, str):\n        raise ValueError(used)\n    return base_cents +")
    assert run_intent_tests(revised, returns)["test_total_cents_answer_q0"] == "AssertionError"
    assert run_intent_tests(revised, other)["test_total_cents_answer_q0"] == "AssertionError"


def test_an_outside_domain_answer_declares_the_domain_and_conjoins_with_one_already_declared():
    """``outside_domain`` sets the function's ``domain``; a later one is conjoined as ``(<old>) and (<new>)``, and the
    same domain given twice is declared once."""
    built = seated()
    one, two = record("r0", NEGATIVE, returns="0", mutant="a"), record("r1", "total_cents(used=1, included=0, rate_cents=0, base_cents=-1)", returns="-1", mutant="b")
    asked = answer.questions(built, "c.json", {TOTAL: junction([one, two], [handback(TOTAL, one), handback(TOTAL, two)])})
    same = answered(asked, {"id": "q0", "kind": "outside_domain", "domain": "rate_cents >= 0"}, {"id": "q1", "kind": "outside_domain", "domain": "rate_cents >= 0"})
    code, revised = answer.apply_answers(built, asked, same)
    assert code == "revised" and node(revised, TOTAL)["domain"] == "rate_cents >= 0"
    both = answered(asked, {"id": "q0", "kind": "outside_domain", "domain": "rate_cents >= 0"}, {"id": "q1", "kind": "outside_domain", "domain": "base_cents >= 0"})
    code, revised = answer.apply_answers(built, asked, both)
    assert code == "revised" and node(revised, TOTAL)["domain"] == "(rate_cents >= 0) and (base_cents >= 0)"
    assert node(revised, TOTAL)["intent_test"] == node(built, TOTAL)["intent_test"]  # a domain adds no test
    declared = copy.deepcopy(built)
    node(declared, TOTAL)["domain"] = "used >= 0"
    asked = ask_one(declared, one)
    code, revised = answer.apply_answers(declared, asked, answered(asked, {"id": "q0", "kind": "outside_domain", "domain": "rate_cents >= 0"}))
    assert code == "revised" and node(revised, TOTAL)["domain"] == "(used >= 0) and (rate_cents >= 0)"
    assert contract.contract_verdict(revised) == "ok"


def test_a_confirmed_derived_test_becomes_authored_and_leaves_derived():
    """``confirmed``: the judge's reading is the teacher's now. The derived test is written as an authored test and
    leaves ``derived`` (the key with it when it was the last), so the unit is no longer held for it."""
    call = "excess_units(used=9, included=9)"
    built = with_derived(seated(), EXCESS, derived(call, "0", "At or below the allowance the result is zero.", record("r3", call, returns="1")))
    asked = answer.questions(built, "c.json", {})
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "confirmed"}))
    assert code == "revised" and contract.contract_verdict(revised) == "ok"
    test = node(revised, EXCESS)["intent_test"]
    assert "derived" not in test and "def test_excess_units_answer_q0():" in test["source"] and f"assert {call} == 0" in test["source"]
    assert run_intent_tests(revised, RIGHT)["test_excess_units_answer_q0"] == "pass"


def test_a_rejected_derived_test_is_replaced_by_the_teachers_value():
    """``rejected``: the judge misread the intent. The derived test leaves, and an authored test of the teacher's value
    takes its place."""
    call = "excess_units(used=9, included=9)"
    keep = derived("excess_units(used=8, included=0)", "8", "covers[0]", record("r4", "excess_units(used=8, included=0)", returns="0", mutant="k"))
    built = with_derived(seated(), EXCESS, derived(call, "1", "covers[0]", record("r3", call, returns="0")), keep)
    asked = answer.questions(built, "c.json", {})
    rejected = next(q["id"] for q in asked["questions"] if q["call"] == call)
    others = [{"id": q["id"], "kind": "confirmed"} for q in asked["questions"] if q["id"] != rejected]
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": rejected, "kind": "rejected", "value": "0"}, *others))
    assert code == "revised"
    test = node(revised, EXCESS)["intent_test"]
    assert "derived" not in test and f"assert {call} == 0" in test["source"] and f"assert {call} == 1" not in test["source"]
    assert run_intent_tests(revised, RIGHT)[f"test_excess_units_answer_{rejected}"] == "pass"


def test_a_confirm_outside_the_domain_drops_its_derived_test():
    """A derived test whose call the teacher puts outside the domain decides nothing: it leaves ``derived`` and the
    domain is declared."""
    call = "excess_units(used=-1, included=0)"
    built = with_derived(seated(), EXCESS, derived(call, "0", "covers[0]", record("r3", call, returns="-1")))
    asked = answer.questions(built, "c.json", {})
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "outside_domain", "domain": "used >= 0 and included >= 0"}))
    assert code == "revised" and "derived" not in node(revised, EXCESS)["intent_test"]
    assert node(revised, EXCESS)["domain"] == "used >= 0 and included >= 0" and node(revised, EXCESS)["intent_test"]["source"] == node(built, EXCESS)["intent_test"]["source"]


def test_the_revision_keeps_the_filled_cells_and_references_the_snapshot_it_revises():
    """Answers add obligations; they do not clear code. Every filled cell stays, the revision's ``revises`` is the
    digest of the snapshot (as ``seat --revises`` records it), and the snapshot itself is never changed."""
    built = filled(seated())
    before = copy.deepcopy(built)
    asked = ask_one(built, record("r0", NEGATIVE, returns="0"))
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "intended"}))
    assert code == "revised" and built == before
    assert revised["revises"] == contract.contract_digest(built)
    for qualname in (EXCESS, TOTAL):
        assert (node(revised, qualname)["signature"], node(revised, qualname)["code"]) == (node(built, qualname)["signature"], node(built, qualname)["code"])
    assert contract.render_module(revised) == contract.render_module(built)


def test_an_answer_test_never_shadows_a_test_of_the_same_name():
    """Questions are numbered afresh each round; an authored test already named ``test_<f>_answer_q0`` is kept, and
    the new one takes the next free suffix."""
    built = seated()
    asked = ask_one(built, record("r0", NEGATIVE, returns="0"))
    _code, first = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "intended"}))
    again = ask_one(first, record("r0", "total_cents(used=0, included=0, rate_cents=-2, base_cents=0)", returns="0"))
    code, second = answer.apply_answers(first, again, answered(again, {"id": "q0", "kind": "intended"}))
    assert code == "revised"
    source = node(second, TOTAL)["intent_test"]["source"]
    assert "def test_total_cents_answer_q0():" in source and "def test_total_cents_answer_q0_2():" in source


# ── apply_answers: what it refuses ───────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def asked_of():
    built = seated()
    return built, ask_one(built, record("r0", NEGATIVE, returns="0"))


def test_answers_to_another_snapshot_are_refused(asked_of):
    """The answers and the questions must both carry the digest of the very contract they revise."""
    built, asked = asked_of
    other = filled(built)
    assert answer.apply_answers(other, asked, answered(asked, {"id": "q0", "kind": "intended"})) == ("digest_mismatch", other)
    stale = {**answered(asked, {"id": "q0", "kind": "intended"}), "contract_digest": "0" * 64}
    assert answer.apply_answers(built, asked, stale) == ("digest_mismatch", built)


def fence_entry(verdict: str = "killable", mutant: str = "OUTPUT_t") -> dict:
    return {"standing": "incomplete", "survivors": [{"mutant_id": mutant, "verdict_class": verdict, "meaning": "DIFF", "witness": {"args": [1], "original": "2", "mutant": "-2", "state_pins": None} if verdict == "killable" else None}]}


def test_a_fence_is_never_applied_it_is_unanswered_whatever_the_reply():
    """B3 raises a fence and does not apply it: ``apply_answers`` returns ``unanswered`` at the fence, with the contract
    unchanged, for a missing reply and for every reply kind; an ask answered before it does not change that."""
    built = seated()
    before = copy.deepcopy(built)
    fenced = answer.questions(built, "c.json", {}, {TOTAL: fence_entry()})
    assert fenced["questions"][0]["kind"] == "fence"
    assert answer.apply_answers(built, fenced, answered(fenced)) == ("unanswered:q0", built)
    for kind in ("intended", "confirmed", "rejected", "expected", "outside_domain"):
        assert answer.apply_answers(built, fenced, answered(fenced, {"id": "q0", "kind": kind, "value": "1", "domain": "used >= 0"})) == ("unanswered:q0", built)
    rec = record("r0", NEGATIVE, returns="0")
    mixed = answer.questions(built, "c.json", {TOTAL: junction([rec], [handback(TOTAL, rec)])}, {TOTAL: fence_entry()})
    assert [q["kind"] for q in mixed["questions"]] == ["ask", "fence"]
    assert answer.apply_answers(built, mixed, answered(mixed, {"id": "q0", "kind": "intended"}, {"id": "q1", "kind": "intended"})) == ("unanswered:q1", built)
    assert built == before


def test_questions_ok_accepts_a_well_formed_fence_and_refuses_a_malformed_one():
    built = seated()
    good = answer.questions(built, "c.json", {}, {TOTAL: fence_entry()})
    fence = good["questions"][0]
    assert answer._questions_ok(built, good)
    assert answer._questions_ok(built, {**good, "questions": [{**fence, "witness": None}]})
    assert answer._questions_ok(built, {**good, "questions": [{**fence, "call": "total_cents(1, 1, 1, 1)", "derived": None}]})
    for broken in ({"mutant_id": 3}, {"verdict_class": None}, {"meaning": None}, {"witness": (1,)}, {"witness": "1"}, {"witness": [1]}, {"witness": {"args": [1], "original": "1"}}, {"function": "ghost"}, {"id": "p0"}):
        assert not answer._questions_ok(built, {**good, "questions": [{**fence, **broken}]}), broken
    assert not answer._questions_ok(built, {**good, "questions": [{k: v for k, v in fence.items() if k != "meaning"}]})
    assert not answer._questions_ok(built, {**good, "questions": [{k: v for k, v in fence.items() if k != "witness"}]})


def test_every_question_needs_exactly_one_answer_of_a_kind_it_takes(asked_of):
    """An answer to no question is ``unknown_question``; a question left unanswered, answered twice, or answered with
    a kind it does not take (an ask cannot be ``confirmed``) is ``unanswered``."""
    built, asked = asked_of
    assert answer.apply_answers(built, asked, answered(asked, {"id": "q9", "kind": "intended"}))[0] == "unknown_question:q9"
    assert answer.apply_answers(built, asked, answered(asked))[0] == "unanswered:q0"
    assert answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "intended"}, {"id": "q0", "kind": "intended"}))[0] == "unanswered:q0"
    assert answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "confirmed"}))[0] == "unanswered:q0"


@pytest.mark.parametrize("value", ["1 + 1", "rate_cents", "__import__('os')", "", None, 3])
def test_a_value_that_is_not_a_python_literal_is_refused(asked_of, value):
    """``expected`` and ``rejected`` take a Python literal and nothing that computes."""
    built, asked = asked_of
    assert answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "expected", "value": value})) == ("bad_value:q0", built)


def test_an_observed_value_that_cannot_be_asserted_cannot_be_intended():
    """A return whose repr is not a literal, or a raise with no class name, cannot become an intent test."""
    built = seated()
    for rec in (record("r0", NEGATIVE, returns="<object object at 0x10>"), record("r0", NEGATIVE, raises="no such type!")):
        asked = ask_one(built, rec)
        assert answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "intended"})) == ("bad_value:q0", built)


@pytest.mark.parametrize("domain", ["open('x')", "used.real > 0", "lambda: True", "", "used >=", None])
def test_a_domain_the_contract_cannot_declare_is_refused(asked_of, domain):
    """A domain is one boolean expression over the parameters, as ``contract._domain_ok`` reads it."""
    built, asked = asked_of
    assert answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "outside_domain", "domain": domain})) == ("bad_domain:q0", built)


def test_questions_or_answers_out_of_shape_are_refused(asked_of):
    """Malformed files are named, never guessed at: a question about a function the contract does not hold, a confirm
    of a derived test it does not hold, or a file in another format."""
    built, asked = asked_of
    elsewhere = copy.deepcopy(asked)
    elsewhere["questions"][0]["function"] = "nowhere"
    assert answer.apply_answers(built, elsewhere, answered(asked, {"id": "q0", "kind": "intended"}))[0] == "bad_questions"
    assert answer.apply_answers(built, asked, {**answered(asked), "format": "x"})[0] == "bad_answers"
    ghost = copy.deepcopy(asked)
    ghost["questions"][0].update(kind="confirm", derived=derived(NEGATIVE, "0", "c", record("r0", NEGATIVE, returns="0")))
    assert answer.apply_answers(built, ghost, answered(asked, {"id": "q0", "kind": "confirmed"}))[0] == "unknown_question:q0"


def test_nothing_but_the_question_s_own_call_is_written_into_a_test(asked_of):
    """An id names the authored test, so it is ``q<i>`` and nothing more; a call must be of the question's own
    function. A questions file edited to carry code never writes it into the intent tests."""
    built, asked = asked_of
    injected = copy.deepcopy(asked)
    injected["questions"][0]["id"] = "q0():\n    pass\nimport os\ndef t"
    assert answer.apply_answers(built, injected, answered(injected, {"id": injected["questions"][0]["id"], "kind": "intended"}))[0] == "bad_questions"
    for call in ("excess_units(used=0, included=0)", "print(1)", "total_cents"):
        moved = copy.deepcopy(asked)
        moved["questions"][0]["call"] = call
        assert answer.apply_answers(built, moved, answered(moved, {"id": "q0", "kind": "intended"})) == ("bad_value:q0", built)


# ── answer_command, and the round trip through files ─────────────────────────────────────────────────────────────


def test_the_answer_command_writes_the_revision_only_when_it_is_made(tmp_path, capsys):
    """Exit 0 and the revision at NEXT; 1 with the refusal printed and nothing written; 2 for a file that is not JSON."""
    built = seated()
    asked = ask_one(built, record("r0", NEGATIVE, returns="0"))
    paths = {name: tmp_path / f"{name}.json" for name in ("contract", "questions", "good", "bad")}
    paths["contract"].write_text(json.dumps(built))
    paths["questions"].write_text(json.dumps(asked))
    paths["good"].write_text(json.dumps(answered(asked, {"id": "q0", "kind": "outside_domain", "domain": "rate_cents >= 0"})))
    paths["bad"].write_text(json.dumps(answered(asked, {"id": "q0", "kind": "expected", "value": "x"})))
    assert answer.answer_command(paths["contract"], paths["questions"], paths["bad"], tmp_path / "refused.json") == 1
    assert capsys.readouterr().out == "bad_value:q0\n" and not (tmp_path / "refused.json").exists()
    assert answer.answer_command(paths["contract"], paths["questions"], paths["good"], tmp_path / "next" / "revised.json") == 0
    assert capsys.readouterr().out == f"revised\n  q0\toutside_domain\t{TOTAL}\n"
    assert node(json.loads((tmp_path / "next" / "revised.json").read_text()), TOTAL)["domain"] == "rate_cents >= 0"
    paths["bad"].write_text("{")
    assert answer.answer_command(paths["contract"], paths["questions"], paths["bad"], tmp_path / "x.json") == 2


def test_end_to_end_a_seated_contract_is_asked_answered_and_its_revision_runs(tmp_path, capsys):
    """Seat the usage-billing form, record one undecided pin and one derived test, write the questions, answer
    outside_domain and confirmed through the command, and run the revision's intent tests under pytest against the
    filled module: the domain is declared, the confirmed test is authored and passes, and the contract plays."""
    form = undeclared(json.loads((EXAMPLES / "usage-bill.form.json").read_text()))
    for member in form["body"]:
        member.pop("premises", None)  # the answers read no premise; ``seated`` says why
    (tmp_path / "form.json").write_text(json.dumps(form))
    assert contract._seat_command(tmp_path / "form.json", tmp_path / "contract.json") == 0
    built = json.loads((tmp_path / "contract.json").read_text())
    call = "excess_units(used=9, included=9)"
    built = with_derived(built, EXCESS, derived(call, "0", "At or below the allowance the result is zero.", record("r1", call, returns="1", mutant="m4")))
    built = filled(built)
    (tmp_path / "contract.json").write_text(json.dumps(built))
    undecided = record("r0", NEGATIVE, returns="0", mutant="m2")
    play = {"junction": {TOTAL: junction([undecided], [handback(TOTAL, undecided)]), EXCESS: junction([], [])}}
    asked = answer.questions(json.loads((tmp_path / "contract.json").read_text()), str(tmp_path / "contract.json"), play["junction"])
    (tmp_path / "questions.json").write_text(json.dumps(asked))
    kinds = {q["kind"]: q["id"] for q in asked["questions"]}
    domain = "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"
    reply = answered(asked, {"id": kinds["ask"], "kind": "outside_domain", "domain": domain}, {"id": kinds["confirm"], "kind": "confirmed"})
    (tmp_path / "answers.json").write_text(json.dumps(reply))
    assert answer.answer_command(tmp_path / "contract.json", tmp_path / "questions.json", tmp_path / "answers.json", tmp_path / "revised.json") == 0
    capsys.readouterr()

    revised = json.loads((tmp_path / "revised.json").read_text())
    assert contract.contract_verdict(revised) == "ok" and revised["revises"] == contract.contract_digest(built)
    assert node(revised, TOTAL)["domain"] == domain and "derived" not in node(revised, EXCESS)["intent_test"]
    unit = tmp_path / "unit"
    (unit / "tests").mkdir(parents=True)
    (unit / "usage_bill.py").write_text(contract.render_module(revised)[1])
    (unit / "tests" / "test_usage_bill.py").write_text(contract.render_tests(revised)[1])
    ran = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=unit, env={**os.environ, "PYTHONPATH": str(unit)}, capture_output=True, text=True, check=False)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "3 passed" in ran.stdout  # the two authored tests and the confirmed one


# ── An answer to an ask becomes a premise, so the line converges (the integrator, 2026-11-12, option a) ──────────


def test_an_answer_to_an_ask_becomes_a_point_premise_and_the_witness_is_decided_from_then_on():
    """Bands silent on negative ages, inside a domain that admits -1: ``age_band(-1)`` is a teacher question. The
    expected answer becomes a point rule pinning that call, the premises are confirmed again by the teacher's answer,
    the revision passes the authoring gate, and the same witness is decided from then on: entailed as answered, a
    contradiction otherwise."""
    from tests.test_premises import BANDS, confirmed
    from tests.test_premises import seated as premised
    from uroboros.harness import premises

    built = premised("age-bands.form.json", {"age_band": {**BANDS, "rules": BANDS["rules"][:4]}}, {"age_band": "age >= -1"})
    tests = node(built, "age_band")["intent_test"]
    tree = ast.parse(tests["source"])
    tree.body = [n for n in tree.body if getattr(n, "name", "") != "test_age_band_refuses_a_negative_age"]
    tests["source"] = ast.unparse(tree) + "\n"
    brief = node(built, "age_band")["doc"]
    brief["prose"] = brief["prose"].replace(" A negative age is refused with ValueError.", "")  # the brief says nothing at -1 either
    built = confirmed(built)
    witness = record("r0", "age_band(age=-1)", returns="'teen'")
    assert premises.decide_witness(built, "age_band", witness)["verdict"] == "not_entailed"
    asked = answer.questions(built, "c.json", {"age_band": junction([witness], [handback("age_band", witness)])})
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "expected", "value": "'child'"}))
    assert code == "revised" and contract.contract_verdict(revised) == "ok"
    held = node(revised, "age_band")["premises"]
    assert held["rules"][-1] == {"id": "answer_q0", "when": [["age", "==", -1]], "then": "returns:'child'", "clause": "The teacher's answer to q0: age_band(age=-1) should return 'child'."}
    assert premises.state(revised, "age_band") == "known"
    assert held["confirmation"]["by"] == node(built, "age_band")["premises"]["confirmation"]["by"] + "; answer q0 by the teacher"
    assert premises.authoring_gate(revised) == []
    assert premises.decide_witness(revised, "age_band", record("r0", "age_band(age=-1)", returns="'child'"))["verdict"] == "entailed"
    contradicted = premises.decide_witness(revised, "age_band", witness)
    assert (contradicted["verdict"], contradicted["expected"]) == ("contradicts:rule:answer_q0", "'child'")


def test_an_answer_over_a_collection_is_a_relation_silent_everywhere_else():
    """A collection input cannot be pinned by a rule, so the answer is a relation that decides its own call and is
    ``SILENT`` at every other: it never holds vacuously elsewhere, where it would entail what nothing decides."""
    from tests.test_premises import RANGES, confirmed
    from tests.test_premises import seated as premised
    from uroboros.harness import premises

    built = confirmed(premised("ranges.form.json", {"merge_ranges": RANGES}))
    witness = record("r0", "merge_ranges([(1, 2)])", returns="[(1, 2)]")
    asked = answer.questions(built, "c.json", {"merge_ranges": junction([witness], [handback("merge_ranges", witness)])})
    code, revised = answer.apply_answers(built, asked, answered(asked, {"id": "q0", "kind": "intended"}))
    assert code == "revised"
    [taught] = [r for r in node(revised, "merge_ranges")["premises"]["relations"] if r["id"] == "answer_q0"]
    assert taught["holds"] == "SILENT if not (ranges == [(1, 2)]) else result == [(1, 2)]"
    assert premises.state(revised, "merge_ranges") == "known"
    assert "answer_q0" in premises.decide_witness(revised, "merge_ranges", witness)["by"]
    assert "answer_q0" not in premises.decide_witness(revised, "merge_ranges", record("r1", "merge_ranges([(5, 6)])", returns="[(5, 6)]"))["by"]
    assert premises.reference(revised, "merge_ranges") is None  # one answered call does not define the function

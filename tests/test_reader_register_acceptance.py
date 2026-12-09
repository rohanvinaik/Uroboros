"""Acceptance of Phase 2R (docs/BUILD_SPEC.md, 2R unit 11): the reader's second register is read by the first rung and changes nothing
downstream. Deterministic, through cli.main, in the manner of tests/test_contract_acceptance.py.

Scripted: the 4B's readings, its clauses, the per-span reviewer and the abstention check, the confirmer's chat (so the real confirmer parses
its reply and checks its quotes) and the writer; each fails the test if it is called where the check says it must not be. Real: the
deterministic reader with the SHIPPED SEED (both registers; cli.real_instruments(), not the fixture lexicon), and everything after it.
--no-detective.

A check that the built system does not satisfy as the spec words it is a strict xfail naming what differs; no module is changed. Check 6
of the spec (the held-out evaluation and the corpus re-measure) is the lead's procedure and is not here."""

import io
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

import ladder_fakes
from test_acceptance import silent_banks
from test_contract_acceptance import (
    NO_PROPOSAL,
    Calls,
    Confirmer,
    Ran,
    assert_contract_consistent,
    confirms,
    never,
    replies_of,
)
from test_two_sign_acceptance import assert_consistent, recorded_drive
from uroboros import cli, codes, gse_reader, model_client, run, writer
from uroboros.values import Raised
from uroboros.reader import ReaderResult
from uroboros.terms import Lit, Op, Role

PAY = "def pay(hours: int, rate: int) -> int: ...\n"


def build(tmp_path: Path, *, brief: str, writes: list[str], stdin: str = "", ceiling: int = 150, **instruments: Any) -> Ran:
    """test_contract_acceptance.build with the real seed in the first rung: read_code and the lexicon are those of cli.real_instruments()."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(PAY, encoding="utf-8")
    out = tmp_path / "out"
    replies = list(writes)
    requests: list[str] = []

    def propose(brief_, span, *, num_predict, timeout, previous=()):
        return ReaderResult("reader", "abstained", (), ladder_fakes.REPLY)

    def write(request, slots, *, num_predict, timeout):
        requests.append(request)
        text = replies.pop(0) if len(replies) > 1 else replies[0]
        return writer._extract(model_client.Reply("replied", f"```python\n{text}```", "stop", None, None, {}, None), slots)

    given = {"propose": propose, "clauses": ladder_fakes.unattested_clauses, "confirm": Confirmer(confirms), **instruments}
    wrapped = {name: fn if isinstance(fn, Calls) else Calls(fn) for name, fn in given.items()}
    base = cli.real_instruments()
    tools = run.Instruments(**{**base.__dict__, "write": write, "read_gse": lambda text, *, timeout: gse_reader.GseResult("unread", (), "supplied"),
                               **silent_banks(), **wrapped})
    argv = ["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", "pay",
            "--out", str(out), "--ceiling", str(ceiling), "--authority", "operator", "--test-timeout", "5", "--no-detective"]
    stdout = io.StringIO()
    finished: list = []
    firsts: list = []
    assemble = run.assemble

    def first_assembled(r):
        found = assemble(r)
        if not firsts:
            firsts.append(found)
        return found

    with mock.patch.object(run, "drive", recorded_drive(finished)), mock.patch.object(run, "assemble", first_assembled):
        code = cli.main(argv, stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    ran = Ran(code, out, stdout.getvalue(), tuple(requests), firsts[0] if firsts else None, finished[-1] if finished else None, wrapped)
    for final in finished:
        assert_consistent(final)
    if out.exists() and (out / "record" / "run.jsonl").exists():
        assert_contract_consistent(ran, brief, wrapped)
    return ran


# Check 1. A brief of the new forms is read by rung 1 alone.

HOURS, RATE = Role("hours", "int"), Role("rate", "int")
RESULT = Role("result", "int")
BRIEF_1 = ("The result must not be negative.\n"
           "If hours is not under 10 and rate is over 5, the result must not exceed hours.\n"
           "If hours is over 10, the result is hours divided by 2 rounded down.\n"
           "The code must raise ValueError when hours is negative.\n\n>>> pay(20, 8)\n10\n")
WRITE_1 = ("def pay(hours: int, rate: int) -> int:\n    if hours < 0:\n        raise ValueError\n"
           "    return max(0, hours // 2) if hours > 10 else max(0, hours)\n")
INTENDED_1 = {
    "s1.1": ("forbidden", Lit(True), Op("lt", (RESULT, Lit(0)))),
    "s2.1": ("forbidden", Op("and", (Op("ge", (HOURS, Lit(10))), Op("gt", (RATE, Lit(5))))), Op("gt", (RESULT, HOURS))),
    "s3.1": ("required", Op("gt", (HOURS, Lit(10))), Op("eq", (RESULT, Op("floordiv", (HOURS, Lit(2)))))),
    "s4.1": ("required", Op("lt", (HOURS, Lit(0))), Op("eq", (RESULT, Lit(Raised("ValueError"))))),
}


@pytest.fixture(scope="module")
def forms_ran(tmp_path_factory):
    return build(tmp_path_factory.mktemp("forms"), brief=BRIEF_1, writes=[WRITE_1], **NO_PROPOSAL)


def test_check_1_each_span_is_read_by_the_first_rung_and_no_other_rung_is_asked(forms_ran):
    ran = forms_ran
    assert ran.code == 0, ran.stdout
    assert [(p["span"], p["code"]) for p in replies_of(ran, "code_reader")] == [(f"s{n}", "read") for n in (1, 2, 3, 4)]
    assert not replies_of(ran, "clauses") and not replies_of(ran, "reader")
    assert not [name for name in ("propose", "clauses") if ran.calls[name].calls]


def test_check_1_the_unit_is_audited_once_on_the_restatement(forms_ran):
    ran = forms_ran
    assert len(ran.calls["confirm"].calls) == 1
    assert [p["code"] for p in ran.of("confirmation")] == ["confirmed"]


def test_check_1_the_obligations_are_the_intended_terms(forms_ran):
    held = {ob.id: (ob.sign, ob.applicability, ob.body) for ob in forms_ran.last.obligations if ob.id.startswith("s")}
    assert held == INTENDED_1
    assert {ob.status for ob in forms_ran.last.obligations} == {"known"}


def test_check_1_the_restatement_renders_each_including_the_unconditional_rule_and_floordiv_and_never_raised(forms_ran):
    text = forms_ran.calls["confirm"].calls[0][0][2].text
    lines = {line.split("[", 1)[1].split("]", 1)[0]: line for line in text.splitlines() if line[:1].isdigit()}
    assert set(lines) == set(INTENDED_1)
    assert "where" not in lines["s1.1"] and "it must never hold that result is less than 0" in lines["s1.1"]
    assert "where (hours is at least 10) and (rate is greater than 5)" in lines["s2.1"] and "must never hold that result is greater than hours" in lines["s2.1"]
    assert "hours divided by and rounded down 2" in lines["s3.1"]
    assert "the call raises ValueError" in lines["s4.1"]
    assert "Raised(" not in text and "Raised(" not in forms_ran.stdout


# Check 1b. A bound on the value says nothing of a call that raises (S16): "at least 0" beside the raise sentence is no collision.

@pytest.fixture(scope="module")
def at_least_ran(tmp_path_factory):
    brief = BRIEF_1.replace("The result must not be negative.", "The result must be at least 0.")
    return build(tmp_path_factory.mktemp("at_least"), brief=brief, writes=[WRITE_1], **NO_PROPOSAL)


def test_check_1b_a_bound_on_the_result_beside_a_raise_sentence_asks_no_collision_question(at_least_ran):
    ran = at_least_ran
    assert ran.code == 0, ran.stdout
    held = {ob.id: (ob.sign, ob.applicability, ob.body) for ob in ran.last.obligations if ob.id.startswith("s")}
    assert held["s1.1"] == ("required", Lit(True), Op("ge", (RESULT, Lit(0))))
    assert held["s4.1"] == INTENDED_1["s4.1"]
    assert not ran.of("question")


# Check 2. A form the reader refuses whole is read by the closure from what its tokens state.

BRIEF_2 = "The result cannot be negative.\nThe code must raise ZeroDivisionError when dividing by zero.\n"
WRITE_2 = "def pay(hours: int, rate: int) -> int:\n    return 0\n"


@pytest.fixture(scope="module")
def refused_ran(tmp_path_factory):
    return build(tmp_path_factory.mktemp("refused"), brief=BRIEF_2, writes=[WRITE_2], confirm=never("confirm"))


def test_check_2_the_reader_refuses_each_whole_and_the_closure_reads_what_its_tokens_state(refused_ran):
    assert [(p["span"], p["code"], p["refused"]) for p in replies_of(refused_ran, "code_reader")] == [
        ("s1", "refused", [["cannot", "unread_token"]]), ("s2", "refused", [["dividing", "unread_token"]])]
    endings = {p["site"]: p["ending"] for p in refused_ran.of("closure")}
    assert endings == {"s1.k1": "silent", "s2.k1": "certified_none"}  # the unread words rule nothing; the read ones ('must', 'raise') still narrow
    removed = {row[4] for p in refused_ran.of("closure") if p["site"] == "s2.k1" for row in p["removals"]}
    assert "raises has ZeroDivisionError: the word 'ZeroDivisionError' states it" in removed


def test_check_2_the_clauses_are_asked_for_the_sites_that_end_silent_or_certified_none_once_then_the_formula_proposal_once(refused_ran):
    ran = refused_ran
    assert [(p["span"], p["code"]) for p in replies_of(ran, "clauses")] == [("s1", "unattested"), ("s2", "unattested")]
    assert [(p["span"], p["code"]) for p in replies_of(ran, "reader")] == [("s1", "abstained"), ("s2", "abstained")]
    assert len(ran.calls["clauses"].calls) == 2 and len(ran.calls["propose"].calls) == 2


# Check 3. Changing the contract changes what is derived.

def contract_run(tmp_path: Path, bound: str) -> Ran:
    return build(tmp_path, brief=f"The result must not exceed {bound}.\nThe result must not be negative.\n", writes=[WRITE_2], **NO_PROPOSAL)


@pytest.fixture(scope="module")
def over_hours(tmp_path_factory):
    return contract_run(tmp_path_factory.mktemp("over_hours"), "hours")


@pytest.fixture(scope="module")
def over_rate(tmp_path_factory):
    return contract_run(tmp_path_factory.mktemp("over_rate"), "rate")


def changed_lines(first: str, second: str) -> list[tuple[str, str]]:
    a, b = first.splitlines(), second.splitlines()
    assert len(a) == len(b)
    return [(x, y) for x, y in zip(a, b) if x != y]


def test_check_3_the_restatements_differ_in_the_changed_clause_only(over_hours, over_rate):
    first, second = (ran.calls["confirm"].calls[0][0][2].text for ran in (over_hours, over_rate))
    ((before, after),) = changed_lines(first, second)
    assert before.startswith("1. [s1.1]") and after.startswith("1. [s1.1]")
    assert "greater than hours" in before and "greater than rate" in after


def test_check_3_the_obligations_differ_in_that_clause_only(over_hours, over_rate):
    held = [{ob.id: ob.body for ob in ran.last.obligations} for ran in (over_hours, over_rate)]
    assert held[0]["s1.1"] == Op("gt", (RESULT, HOURS)) and held[1]["s1.1"] == Op("gt", (RESULT, RATE))
    assert held[0]["s2.1"] == held[1]["s2.1"]


def test_check_3_the_planned_tests_differ(over_hours, over_rate):
    first, second = (ran.of("request")[0]["enforcement"]["pytest_source"] for ran in (over_hours, over_rate))
    assert first != second
    assert "assert (not (result > -1))" in second and "assert (not (result > -1))" not in first


# Check 4. An unconditional outcome collides with a conditional one at Phase 2S's partition.

@pytest.fixture(scope="module")
def collided(tmp_path_factory):
    return build(tmp_path_factory.mktemp("collided"), brief="The result is 5.\nIf hours is under 10, the result is 6.\n",
                 writes=["def pay(hours: int, rate: int) -> int:\n    return 5\n"], **NO_PROPOSAL)


def test_check_4_both_sentences_are_read_and_the_collision_question_is_asked(collided):
    ran = collided
    assert [(p["span"], p["code"]) for p in replies_of(ran, "code_reader")] == [("s1", "read"), ("s2", "read")]
    asked = [q["text"] for q in ran.of("question")]
    assert len(asked) == 1 and "allows no outcome for these calls" in asked[0]
    assert '"The result is 5." [s1.1]' in asked[0] and '"If hours is under 10, the result is 6." [s2.1]' in asked[0]
    assert "Raised(" not in asked[0]
    assert not ran.of("answer"), "no answer was given: the run asks, and hands back"


# Check 5. Nothing downstream of the reader changes: the three earlier acceptance files pass in the same run of the suite.

def test_check_5_the_code_table_count_is_137():
    assert len(codes.TABLE) == 137

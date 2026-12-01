"""Intent-authored tests for who may confirm premises: epistemic independence (docs/ARCHITECTURE.md, The build,
item 6, "Who may confirm"; the owner, 2026-11-12: «An LLM CAN provide that confirmation, just not the SAME call with
the SAME model that is also doing the writing»). The falsifiability law applied to the premises
(``self_confirming_cannot_certify``): premises count as ``known`` only when their confirmer is recorded, their author
is recorded, and the two are not the same call of the same model. It fails closed. No model is called anywhere."""

from __future__ import annotations

import copy
import json
import subprocess

import pytest

from tests.test_premises import BANDS, CONFIRMER, EXAMPLES, seated
from uroboros.harness import admission, answer, contract, line, premises

AUTHOR_CALL = "author-call-1"
WRITER_MODEL = "claude-opus-5-5"
MODEL_AUTHOR = {"kind": "model", "model": WRITER_MODEL, "call": AUTHOR_CALL}
SAME_CALL = {"kind": "model", "model": WRITER_MODEL, "call": AUTHOR_CALL}
OTHER_CALL = {"kind": "model", "model": WRITER_MODEL, "call": "confirm-call-2"}
OTHER_MODEL_SAME_CALL_ID = {"kind": "model", "model": "qwen3.5:4b", "call": AUTHOR_CALL}
PERSON = {"kind": "person", "model": None, "call": "teacher-session-1"}


def proposed(author: dict | None = MODEL_AUTHOR) -> dict:
    """The age bands, proposed, written by ``author`` (no author recorded when ``None``)."""
    built = seated("age-bands.form.json", {"age_band": BANDS})
    held = contract._find(built, "age_band")[0]["premises"]
    held.pop("authored", None)
    if author is not None:
        held["authored"] = copy.deepcopy(author)
    assert contract.contract_verdict(built) == "ok"
    return built


def recorded(built: dict, confirmer: dict | None) -> dict:
    """``built`` with a confirmation of its current restatement written directly, as a contract could carry it,
    bypassing ``confirm``'s own refusal, so ``state`` is read on exactly what is recorded (no confirmer when ``None``)."""
    new = copy.deepcopy(built)
    held = contract._find(new, "age_band")[0]["premises"]
    held["status"] = "known"
    held["confirmation"] = {"by": CONFIRMER, "restatement": premises.digest(premises.compile_premises(built, "age_band"))}
    if confirmer is not None:
        held["confirmation"]["confirmer"] = copy.deepcopy(confirmer)
    assert contract.contract_verdict(new) == "ok"
    return new


# ── The identities, as the contract reads them ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("given", "ok"),
    [
        (PERSON, True),
        (MODEL_AUTHOR, True),
        ({"kind": "model", "model": None, "call": "c"}, False),  # a model is named by its id
        ({"kind": "person", "model": "m", "call": "c"}, False),  # a person has no model
        ({"kind": "person", "model": None, "call": " "}, False),  # a call is never empty
        ({"kind": "robot", "model": None, "call": "c"}, False),
        ({"kind": "person", "call": "c"}, False),
        ({"kind": "person", "model": None, "call": "c", "when": "now"}, False),
        ("the teacher", False),
    ],
)
def test_an_identity_is_a_kind_a_model_for_a_model_and_a_call(given, ok):
    assert contract._identity_ok(given) is ok


def test_both_confirmation_shapes_parse_and_authored_is_an_identity():
    """``{"by", "restatement"}`` still parses, so an older contract is read (and never counted, below); a confirmation
    with a malformed confirmer, or premises with a malformed author, are refused structurally."""
    built = proposed()
    assert contract.contract_verdict(recorded(built, None)) == "ok"
    assert contract.contract_verdict(recorded(built, PERSON)) == "ok"
    bad = recorded(built, PERSON)
    contract._find(bad, "age_band")[0]["premises"]["confirmation"]["confirmer"] = {"kind": "model", "model": None, "call": "c"}
    assert contract.contract_verdict(bad) != "ok"
    bad = copy.deepcopy(built)
    contract._find(bad, "age_band")[0]["premises"]["authored"] = "the author"
    assert contract.contract_verdict(bad) != "ok"


# ── The state: independent, or not known ─────────────────────────────────────────────────────────────────────────


def test_the_same_call_of_the_same_model_is_not_independent():
    built = recorded(proposed(), SAME_CALL)
    assert premises.state(built, "age_band") == "premises:not_independent"
    assert "made in the call that wrote the premises" in premises.explain(built, "age_band")
    assert premises.decide_records(built, "age_band", [{"id": "r", "call": "age_band(age=3)", "observed": {"returns": "'child'"}}])[0] == "premises:not_independent"


def test_a_person_with_the_same_call_as_a_person_author_is_not_independent():
    """A person has no model, so the calls are compared."""
    assert premises.state(recorded(proposed(PERSON), PERSON), "age_band") == "premises:not_independent"


def test_a_different_call_of_the_same_model_is_independent_and_says_so():
    built = recorded(proposed(), OTHER_CALL)
    assert premises.state(built, "age_band") == "known"
    said = premises.explain(built, "age_band")
    assert "model:confirm-call-2" in said and "model:author-call-1" in said and f"the author's model {WRITER_MODEL} in another call" in said


def test_a_different_model_is_independent_even_under_the_same_call_id():
    """The rule as the owner wrote it compares the model and the call together."""
    assert premises.state(recorded(proposed(), OTHER_MODEL_SAME_CALL_ID), "age_band") == "known"


def test_a_person_confirming_a_models_premises_is_independent():
    built = recorded(proposed(), PERSON)
    assert premises.state(built, "age_band") == "known"
    assert "person:teacher-session-1" in premises.explain(built, "age_band") and "another call" not in premises.explain(built, "age_band")


def test_a_missing_confirmer_or_a_missing_author_is_unattested():
    """Fails closed: independence that cannot be shown is not assumed."""
    no_confirmer = recorded(proposed(), None)
    assert premises.state(no_confirmer, "age_band") == "premises:unattested"
    assert "does not record who confirmed" in premises.explain(no_confirmer, "age_band")
    no_author = recorded(proposed(None), PERSON)
    assert premises.state(no_author, "age_band") == "premises:unattested"
    assert "do not record who wrote them" in premises.explain(no_author, "age_band")


def test_an_edit_after_confirming_still_unconfirms():
    """The digest comes first: an edit unconfirms even an independent confirmation."""
    code, known = premises.confirm(proposed(), "age_band", CONFIRMER, PERSON)
    assert code == "confirmed" and premises.state(known, "age_band") == "known"
    contract._find(known, "age_band")[0]["premises"]["rules"][0]["clause"] = "0 through 11 is 'child'"
    assert premises.state(known, "age_band") == "premises:unconfirmed"


# ── confirm and the command: the one place a confirmation is made ───────────────────────────────────────────────


def test_confirm_records_the_confirmer_and_refuses_the_authors_own_call():
    built = proposed()
    code, known = premises.confirm(built, "age_band", CONFIRMER, OTHER_CALL)
    assert code == "confirmed" and contract._find(known, "age_band")[0]["premises"]["confirmation"]["confirmer"] == OTHER_CALL
    assert premises.confirm(built, "age_band", CONFIRMER, SAME_CALL) == ("premises:not_independent", built)
    assert premises.confirm(proposed(None), "age_band", CONFIRMER, PERSON)[0] == "premises:unattested"
    assert premises.confirm(built, "age_band", CONFIRMER, None) == ("bad_confirmer", built)
    assert premises.confirm(built, "age_band", CONFIRMER, {"kind": "model", "model": None, "call": "c"}) == ("bad_confirmer", built)


def test_the_command_refuses_a_self_confirmation_and_says_why(tmp_path, capsys):
    """``uroboros premises --confirm`` by the call that wrote the premises: refused, nothing written, the reason
    printed. Premises that record no author are refused too. An independent call confirms, and its identity is kept."""
    path, out = tmp_path / "contract.json", tmp_path / "next.json"
    path.write_text(json.dumps(proposed()))
    before = path.read_text()
    flags = ["--confirm", "--by", "the writer", "--kind", "model", "--model", WRITER_MODEL]
    capsys.readouterr()
    assert contract.main(["premises", str(path), *flags, "--call", AUTHOR_CALL, "--out", str(out)]) == 1
    said = capsys.readouterr().out
    assert "not confirmed: premises:not_independent: age_band: the confirmer (model:author-call-1) is the call that wrote these premises" in said
    assert not out.exists() and path.read_text() == before
    assert contract.main(["premises", str(path), *flags, "--call", "confirm-call-2", "--out", str(out)]) == 0
    written = json.loads(out.read_text())
    assert premises.state(written, "age_band") == "known"
    assert contract._find(written, "age_band")[0]["premises"]["confirmation"]["confirmer"] == OTHER_CALL
    assert "confirmed by the writer (model:confirm-call-2)" in capsys.readouterr().out
    anonymous = tmp_path / "anonymous.json"
    anonymous.write_text(json.dumps(proposed(None)))
    assert contract.main(["premises", str(anonymous), "--confirm", "--by", "t", "--kind", "person", "--call", "t-1"]) == 1
    assert "not confirmed: premises:unattested: age_band: the premises do not record who wrote them" in capsys.readouterr().out


@pytest.mark.parametrize(
    "flags",
    [
        ["--confirm", "--by", "t", "--kind", "person"],  # no call
        ["--confirm", "--by", "t", "--call", "c"],  # no kind
        ["--confirm", "--kind", "person", "--call", "c"],  # no name
        ["--confirm", "--by", "t", "--kind", "model", "--call", "c"],  # a model without its id
        ["--confirm", "--by", "t", "--kind", "person", "--model", "m", "--call", "c"],  # a person with a model
        ["--call", "c"],  # identity flags without --confirm
    ],
)
def test_the_command_takes_the_confirmers_whole_identity(tmp_path, flags):
    path = tmp_path / "contract.json"
    path.write_text(json.dumps(proposed()))
    with pytest.raises(SystemExit):
        contract.main(["premises", str(path), *flags])


def test_seat_keeps_who_wrote_the_premises(tmp_path):
    form = json.loads((EXAMPLES / "age-bands.form.json").read_text())
    form["body"][0]["premises"] = {**copy.deepcopy(BANDS), "authored": MODEL_AUTHOR}
    path, out = tmp_path / "form.json", tmp_path / "contract.json"
    path.write_text(json.dumps(form))
    assert contract.main(["seat", str(path), "--out", str(out)]) == 0
    assert contract._find(json.loads(out.read_text()), "age_band")[0]["premises"]["authored"] == MODEL_AUTHOR


# ── Answers: the teacher's word confirms ────────────────────────────────────────────────────────────────────────


def _asked() -> tuple:
    """Bands silent on negative ages inside a domain that admits -1, confirmed by a person: ``age_band(-1)`` is asked."""
    from tests.test_answer import handback, junction, record

    built = seated("age-bands.form.json", {"age_band": {**BANDS, "rules": BANDS["rules"][:4], "authored": MODEL_AUTHOR}}, {"age_band": "age >= -1"})
    code, built = premises.confirm(built, "age_band", CONFIRMER, OTHER_CALL)
    assert code == "confirmed"
    witness = record("r0", "age_band(age=-1)", returns="'teen'")
    return built, answer.questions(built, "c.json", {"age_band": junction([witness], [handback("age_band", witness)])})


@pytest.mark.parametrize("identity", [PERSON, OTHER_CALL, OTHER_MODEL_SAME_CALL_ID])
def test_answers_record_the_answering_teacher_as_the_confirmer(identity):
    """An explicitly recorded person or independent model call confirms; its identity is preserved."""
    from tests.test_answer import answered

    built, asked = _asked()
    given = {**answered(asked, {"id": "q0", "kind": "expected", "value": "'child'"}), "confirmer": identity}
    code, revised = answer.apply_answers(built, asked, given)
    teacher = contract._find(revised, "age_band")[0]["premises"]["confirmation"]["confirmer"]
    assert code == "revised" and premises.state(revised, "age_band") == "known"
    assert teacher == identity == answer.teacher_identity(given)
    copied = answer.teacher_identity(json.loads(json.dumps(given, indent=4)))
    assert isinstance(copied, dict) and copied == identity
    copied["call"] = "changed-copy"
    assert given["confirmer"] == identity and teacher == identity


def test_answers_without_a_recorded_confirmer_never_invent_one():
    """Anonymous answer contents supply no person identity, regardless of the contract's prior confirmation."""
    from tests.test_answer import answered

    built, asked = _asked()
    given = answered(asked, {"id": "q0", "kind": "expected", "value": "'child'"})
    given.pop("confirmer")
    before = copy.deepcopy((built, asked, given))
    assert answer.teacher_identity(given) is None
    assert answer.apply_answers(built, asked, given) == ("premises:unattested", built)
    assert (built, asked, given) == before
    stale = {**given, "contract_digest": "0" * 64}
    assert answer.apply_answers(built, asked, stale) == ("digest_mismatch", built)


@pytest.mark.parametrize("identity", [None, {}, "the teacher", {"kind": "person", "model": None, "call": ""}])
def test_answers_with_malformed_confirmer_never_invent_one(identity):
    from tests.test_answer import answered

    built, asked = _asked()
    given = {**answered(asked, {"id": "q0", "kind": "expected", "value": "'child'"}), "confirmer": identity}
    assert answer.teacher_identity(given) is None
    assert answer.apply_answers(built, asked, given) == ("bad_answers", built)


def test_answer_command_refuses_missing_confirmer_without_writing(tmp_path, capsys):
    from tests.test_answer import answered

    built, asked = _asked()
    given = answered(asked, {"id": "q0", "kind": "expected", "value": "'child'"})
    given.pop("confirmer")
    paths = {name: tmp_path / f"{name}.json" for name in ("contract", "questions", "answers", "next")}
    for name, value in (("contract", built), ("questions", asked), ("answers", given)):
        paths[name].write_text(json.dumps(value))
    original = paths["contract"].read_bytes()
    assert contract.main(["answer", str(paths["contract"]), str(paths["questions"]), str(paths["answers"]), "--out", str(paths["next"])]) == 1
    assert capsys.readouterr().out == "premises:unattested\n"
    assert not paths["next"].exists() and paths["contract"].read_bytes() == original


def test_answers_that_name_the_authors_own_call_do_not_confirm():
    from tests.test_answer import answered

    built, asked = _asked()
    given = {**answered(asked, {"id": "q0", "kind": "expected", "value": "'child'"}), "confirmer": SAME_CALL}
    assert answer.apply_answers(built, asked, given) == ("premises:not_independent:q0", built)
    malformed = {**given, "confirmer": "the teacher"}
    assert answer.apply_answers(built, asked, malformed)[0] == "bad_answers"


# ── The line and DO THIS: the writer is never handed the means to confirm itself ────────────────────────────────


def test_the_line_sends_premises_that_are_not_independent_or_unattested_to_the_writer(tmp_path, monkeypatch):
    monkeypatch.setattr(contract, "play", lambda *args, **kwargs: pytest.fail("a unit without independently confirmed premises was played"))
    for confirmer, why in ((SAME_CALL, "premises:not_independent"), (None, "premises:unattested")):
        path = tmp_path / f"{why.partition(':')[2]}.json"
        path.write_text(json.dumps(recorded(proposed(), confirmer)))
        got = line.execute_line(path, tmp_path / f"run-{path.stem}", contract.LINE_MODEL, "local", 2, contract_writer="frontier")
        assert (got["outcome"], [(e["function"], e["why"], e["receivers"]) for e in got["escalated"]]) == ("escalated", [("age_band", why, ["frontier"])])
        assert line.premises_unready(recorded(proposed(), confirmer))[0]["why"] == why


@pytest.mark.parametrize("why", ["premises:unconfirmed", "premises:not_independent", "premises:unattested", "premises:missing", "intent:spec_conflict"])
def test_do_this_names_an_independent_confirmer_and_never_a_self_confirmation(why):
    result = {"outcome": "escalated", "contract": "c.json", "played": None, "contract_writer": "frontier",
              "escalated": [{"function": "age_band", "why": why, "receivers": ["frontier"]}]}
    block = line.do_this(result)
    assert "a confirmer independent of the premises' author (a person, or a model call other than the one that wrote them)" in block
    assert "--confirm --by WHO --kind person|model [--model M] --call ID" in block
    assert "--confirm --by WHO --out" not in block and "--confirm --by WHO;" not in block and not block.rstrip().endswith("--confirm --by WHO")
    if why == "premises:unattested":
        assert "record the author in the form (authored)" in block
    if why == "premises:not_independent":
        assert "confirmed in the call that wrote them" in block


# ── Admission: who wrote and who confirmed, recorded and committed ──────────────────────────────────────────────


def _attested(unit, authored: dict, confirmer: dict) -> None:
    source = json.loads((unit / "contract.json").read_text())
    held = contract._find(source, "clamp")[0]["premises"]
    held["authored"] = authored
    held["confirmation"]["confirmer"] = confirmer
    assert contract.contract_verdict(source) == "ok"
    (unit / "contract.json").write_text(json.dumps(source))


def test_admission_records_both_identities_and_the_commit_names_the_confirmer(tmp_path, monkeypatch):
    """The confirmer is the author's model in another call (allowed): admission records both, and the commit says so."""
    from tests.test_admission import _admissible, _repo, script_admission_gate

    def labels(target, _module, entries, _engine):
        (target / "tests/detective/certificates.json").write_text(json.dumps(entries))
        return "placed"

    monkeypatch.setattr(admission.detective, "place_certificates", labels)
    script_admission_gate(monkeypatch)
    unit = _admissible(tmp_path)
    _attested(unit, MODEL_AUTHOR, OTHER_CALL)
    repo = _repo(tmp_path)
    record = admission.admit(unit, repo)
    assert record["outcome"] == "admitted"
    assert record["premises"] == {"clamp": {"authored": MODEL_AUTHOR, "confirmer": OTHER_CALL, "by": "the test author, for the teacher"}}
    assert json.loads((unit / "admission.json").read_text())["premises"] == record["premises"]
    message = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%B"], capture_output=True, text=True, check=True).stdout
    assert "judged by premises confirmed by model:confirm-call-2 (the author's model, in another call)" in message.splitlines()


def test_admission_refuses_premises_confirmed_in_the_authors_own_call(tmp_path):
    from tests.test_admission import _admissible

    unit = _admissible(tmp_path)
    _attested(unit, MODEL_AUTHOR, SAME_CALL)
    assert admission.admit(unit)["outcome"] == "premises:not_independent:clamp.py::clamp"


def test_the_judged_line_names_each_distinct_confirmer_once():
    attested = {
        "f": {"authored": MODEL_AUTHOR, "confirmer": PERSON, "by": "t"},
        "g": {"authored": MODEL_AUTHOR, "confirmer": PERSON, "by": "t"},
        "h": {"authored": PERSON, "confirmer": OTHER_CALL, "by": "m"},
    }
    assert admission.judged_line(attested) == "judged by premises confirmed by person:teacher-session-1, model:confirm-call-2"

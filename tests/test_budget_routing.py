"""σ-routing and the shipped calibration (uroboros.harness.budget, its last section; docs/ARCHITECTURE.md, The build,
item 4). Every test points the shipped file at a temporary one: the package's own calibration.json is never written."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from uroboros.harness import budget, contract

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
MODEL = contract.LINE_MODEL


@pytest.fixture
def shipped(tmp_path, monkeypatch):
    """A temporary calibration.json in place of the package's; write it with ``shipped(obj)``."""
    path = tmp_path / "calibration.json"
    path.write_text("{}")
    monkeypatch.setattr(budget, "SHIPPED", path)

    def write(obj: object) -> Path:
        path.write_text(json.dumps(obj))
        return path

    return write


def row(correct: bool, form: str = "holes:body", thinking: bool = False, output_tokens: int | None = 400, prompt_tokens: int | None = 1000, model: str = MODEL, qualname: str = "f") -> dict:
    """A harvest row, every field the line writes."""
    return {
        "model": model, "form": form, "qualname": qualname, "score": 200, "prompt_chars": 3000, "thinking": thinking,
        "output_tokens": output_tokens, "prompt_tokens": prompt_tokens, "done_reason": "stop", "fill": "filled",
        "route": "done" if correct else "handback", "ending": "done" if correct else "audit:fix_failing_test",
        "sigma": {"total_mutants": 12, "killed": 12, "minimal_test_count": 3}, "correct": correct,
    }


def profile(**calibration: dict) -> dict:
    return {**contract.MODELS[MODEL], "write_calibration": calibration}


# ── profile_calibration ──────────────────────────────────────────────────────────────────────────────────────────


def test_the_shipped_calibration_is_well_formed():
    """The packaged calibration.json reads in its shape, so no write call fails on it."""
    assert budget.load_shipped() != "invalid"
    assert isinstance(budget.profile_calibration(MODEL, contract.MODELS[MODEL]), dict)


def test_with_nothing_shipped_the_profile_calibration_is_the_profiles_own(shipped):
    """An empty shipped file changes nothing: the profile's measured expression rows, which carry only calibrate's
    keys, come back as they are."""
    record = contract.MODELS[MODEL]
    assert budget.profile_calibration(MODEL, record) == record["write_calibration"]


def test_shipped_rows_merge_per_form_each_row_once_with_the_cautious_margin(shipped):
    """Per form: the profile's rows then the shipped ones, a row both hold counted once, and the larger usable margin.
    A form only the shipped file measured is added; another model's rows are not this model's."""
    own = {"score": 148, "prompt_chars": 2729, "thinking": False, "output_tokens": 248, "prompt_tokens": 995, "correct": True}
    harvested = row(True, form="holes:expr")
    shipped({MODEL: {"holes:expr": {"margin": 3.0, "rows": [own, harvested]}, "holes:stmt": {"margin": 2.0, "rows": [row(True, form="holes:stmt")]}},
             "other-model": {"ast": {"margin": 2.0, "rows": [row(True, form="ast", model="other-model")]}}})
    record = profile(**{"holes:expr": {"margin": 2.0, "rows": [own]}})
    before = copy.deepcopy(record)
    merged = budget.profile_calibration(MODEL, record)
    assert merged == {"holes:expr": {"margin": 3.0, "rows": [own, harvested]}, "holes:stmt": {"margin": 2.0, "rows": [row(True, form="holes:stmt")]}}
    assert record == before


def test_a_form_whose_rows_calibrate_cannot_measure_is_left_uncalibrated(shipped):
    """A harvest row may lack its token counts. A form with no row calibrate can measure is left out, so the write
    call falls back to the profile's reservation instead of failing ``budget_calibration:no_rows``."""
    shipped({MODEL: {"holes:body": {"margin": 2.0, "rows": [row(False, output_tokens=None), row(True, prompt_tokens=None)]}}})
    merged = budget.profile_calibration(MODEL, contract.MODELS[MODEL])
    assert "holes:body" not in merged
    assert all(isinstance(budget.calibrate(entry["rows"], entry["margin"]), dict) for entry in merged.values())


def test_a_calibration_out_of_shape_is_named(shipped, tmp_path):
    """The profile's own calibration out of shape is ``invalid`` (the write call's ``budget_calibration:invalid``,
    as before); a shipped file out of shape is ``invalid:shipped``."""
    assert budget.profile_calibration(MODEL, profile(**{"holes:expr": {"margin": 2, "rows": "x"}})) == "invalid"
    assert budget.profile_calibration(MODEL, {**contract.MODELS[MODEL], "write_calibration": []}) == "invalid"
    shipped({MODEL: {"holes:expr": {"rows": {}}}})
    assert budget.profile_calibration(MODEL, contract.MODELS[MODEL]) == "invalid:shipped"
    budget.SHIPPED.write_text("{")
    assert budget.profile_calibration(MODEL, contract.MODELS[MODEL]) == "invalid:shipped"


def test_the_write_budget_measures_from_merged_rows_through_the_real_call_path(shipped):
    """The existing write_cap and calibrate path keeps working when shipped harvest rows, some with no token counts,
    are merged with the profile's: the expression call is sized from measurement, and a form measured only by
    unmeasurable rows uses the profile's reservation."""
    larger = {**row(True, form="holes:expr"), "output_tokens": 2000}
    shipped({MODEL: {"holes:expr": {"margin": 2.0, "rows": [larger, row(True, form="holes:expr", output_tokens=None, prompt_tokens=None)]}}})
    code, built = contract.seat_contract(json.loads((EXAMPLES / "usage-bill.form.json").read_text()))
    assert code == "ok"
    record = profile(**budget.profile_calibration(MODEL, contract.MODELS[MODEL]))
    request = contract.call_payload(built, "total_cents.excess_units", record, "ollama")
    plain = contract.call_payload(built, "total_cents.excess_units", contract.MODELS[MODEL], "ollama")
    assert request["write_budget"]["source"] == "measured" and request["write_budget"]["rows"] == 3
    assert request["payload"]["options"]["num_predict"] > plain["payload"]["options"]["num_predict"]  # the larger measured ratio
    shipped({MODEL: {"holes:expr": {"margin": 2.0, "rows": [row(True, form="holes:expr", output_tokens=None)]}}})
    unmeasured = profile(**budget.profile_calibration(MODEL, profile()))
    assert contract.call_payload(built, "total_cents.excess_units", unmeasured, "ollama")["write_budget"]["source"] == "profile"


# ── route ────────────────────────────────────────────────────────────────────────────────────────────────────────


def test_a_form_the_model_never_completed_in_enough_attempts_is_decomposed(shipped):
    """Decompose only on data: DECOMPOSE_AFTER measured attempts at the form under this setup, and none correct."""
    assert budget.DECOMPOSE_AFTER == 3
    shipped({MODEL: {"holes:body": {"margin": 2.0, "rows": [row(False, qualname=q) for q in "abc"]}}})
    assert budget.route(MODEL, contract.MODELS[MODEL], "holes:body") == "decompose"


def test_fewer_attempts_or_one_success_keep_calling(shipped):
    """Two failures are not yet a measurement, and one correct fill among many shows the form can be completed."""
    shipped({MODEL: {"holes:body": {"margin": 2.0, "rows": [row(False, qualname=q) for q in "ab"]}, "holes:stmt": {"margin": 2.0, "rows": [row(False, form="holes:stmt", qualname=q) for q in "abcde"] + [row(True, form="holes:stmt")]}}})
    assert budget.route(MODEL, contract.MODELS[MODEL], "holes:body") == "call"
    assert budget.route(MODEL, contract.MODELS[MODEL], "holes:stmt") == "call"
    assert budget.route(MODEL, contract.MODELS[MODEL], "ast") == "call"  # never measured


def test_only_measured_attempts_under_the_same_setup_count(shipped):
    """A call that never got a reply measures nothing, and failures with thinking on say nothing about the profile
    without it (nor the other way)."""
    unreplied = [row(False, qualname=q, output_tokens=None) for q in "abc"]
    thinking = [row(False, qualname=q, thinking=True) for q in "def"]
    shipped({MODEL: {"holes:body": {"margin": 2.0, "rows": unreplied + thinking}}})
    assert budget.route(MODEL, contract.MODELS[MODEL], "holes:body") == "call"
    assert budget.route(MODEL, {**contract.MODELS[MODEL], "think": True}, "holes:body") == "decompose"


def test_a_truncated_reply_is_a_reply_budget_question_not_a_reason_to_decompose(shipped):
    """A reply cut at its allowance has its own remedy (one larger retry, then ``reply_budget``); however often it
    happens, it never hands the hole back to be split."""
    truncated = [{**row(False, qualname=q), "fill": "truncated", "done_reason": "length"} for q in "abcd"]
    shipped({MODEL: {"holes:body": {"margin": 2.0, "rows": truncated}}})
    assert budget.route(MODEL, contract.MODELS[MODEL], "holes:body") == "call"


def test_the_profiles_own_rows_count_as_attempts(shipped):
    """The profile's rows, without harvest's newer fields, are measured attempts like any other."""
    failed = {"score": 10, "prompt_chars": 100, "thinking": False, "output_tokens": 50, "prompt_tokens": 40, "correct": False}
    record = profile(**{"choices": {"margin": 2.0, "rows": [dict(failed, score=s) for s in (10, 11, 12)]}})
    assert budget.route(MODEL, record, "choices") == "decompose"


def test_an_unreadable_calibration_never_decomposes(shipped):
    """No measurement, no routing: route calls, and the write call reports the calibration."""
    budget.SHIPPED.write_text("not json")
    assert budget.route(MODEL, contract.MODELS[MODEL], "holes:body") == "call"


# ── merge_rows ───────────────────────────────────────────────────────────────────────────────────────────────────


def test_rows_are_merged_per_form_once_and_the_shipped_object_is_unchanged():
    """Each measured row of the model lands under its form, a new form with DEFAULT_MARGIN; merging the same rows
    again adds nothing; the given object is never changed."""
    given = {MODEL: {"holes:expr": {"margin": 2.5, "rows": [row(True, form="holes:expr")]}}}
    before = copy.deepcopy(given)
    rows = [row(True, form="holes:expr"), row(False, form="holes:body"), row(False, form="holes:body", qualname="g")]
    merged = budget.merge_rows(given, MODEL, rows)
    assert given == before
    assert merged == {MODEL: {"holes:expr": {"margin": 2.5, "rows": [row(True, form="holes:expr")]}, "holes:body": {"margin": budget.DEFAULT_MARGIN, "rows": rows[1:]}}}
    assert budget.merge_rows(merged, MODEL, rows) == merged


def test_rows_that_carry_no_measurement_or_belong_to_another_model_are_not_shipped():
    """A row with no measured reply, no typed fill, no form, or another model's key is left out; a model with no row
    to ship gets no entry."""
    rows = [row(False, output_tokens=None), {**row(True), "correct": None}, {**row(True), "form": None}, row(True, model="other"), "x"]
    assert budget.merge_rows({}, MODEL, rows) == {}


def test_merge_rows_refuses_input_out_of_shape():
    assert budget.merge_rows({MODEL: {"ast": {"rows": None}}}, MODEL, []) == "invalid"
    assert budget.merge_rows({}, MODEL, None) == "invalid"


# ── calibrate_command ────────────────────────────────────────────────────────────────────────────────────────────


def runs_with(tmp_path: Path, *rounds: list) -> Path:
    run = tmp_path / "run"
    for i, rows in enumerate(rounds):
        folder = run / f"round_{i:02d}"
        folder.mkdir(parents=True)
        (folder / "calibration.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return run


def test_calibrate_summarises_each_setup_and_writes_only_when_asked(shipped, tmp_path, capsys):
    """One line per model, form and setup: the measured attempts, the correct ones, the route they give and the
    ratios calibrate measures. Without --write nothing is written; with it the rows merge into the shipped file, once."""
    run = runs_with(tmp_path, [row(False, qualname="a"), row(False, qualname="b")], [row(False, qualname="c"), row(True, form="holes:expr"), row(False, output_tokens=None)])
    assert budget.calibrate_command([run], False) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        f"{MODEL}\tholes:body\tplain\trows=3\tcorrect=0\troute=decompose\ttokens_per_point=None\tchars_per_token=3.000",
        f"{MODEL}\tholes:expr\tplain\trows=1\tcorrect=1\troute=call\ttokens_per_point=4.000\tchars_per_token=3.000",
    ]
    assert json.loads(budget.SHIPPED.read_text()) == {}
    assert budget.calibrate_command([run], True) == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"merged 4 rows into {budget.SHIPPED}"
    assert budget.route(MODEL, contract.MODELS[MODEL], "holes:body") == "decompose"
    assert budget.calibrate_command([run], True) == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"merged 0 rows into {budget.SHIPPED}"


def test_calibrate_exit_codes(shipped, tmp_path, capsys):
    """1 when the runs hold no measured row; 2 for a run that is not a folder, rows that are not JSON, or a shipped
    file out of shape under --write."""
    empty = runs_with(tmp_path, [row(False, output_tokens=None)])
    assert budget.calibrate_command([empty], False) == 1 and capsys.readouterr().out == "no_rows\n"
    assert budget.calibrate_command([tmp_path / "missing"], False) == 2
    broken = tmp_path / "broken" / "round_00"
    broken.mkdir(parents=True)
    (broken / "calibration.jsonl").write_text("{\n")
    assert budget.calibrate_command([broken.parent], False) == 2
    shipped({MODEL: []})
    assert budget.calibrate_command([runs_with(tmp_path / "x", [row(True)])], True) == 2

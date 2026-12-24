"""Authored regression obligations for calibration's observation/decision boundary.

These tests use the ordinary imports. verify_draft.py substitutes the isolated candidate only in its own process.
No model or Detective process is run; all durable writes belong to pytest's temporary folders.
"""

import copy
import json

import pytest

from uroboros.harness import budget, contract

MODEL = "calibration-observation-test"
FORM = "holes:body"
SIGMA = {"total_mutants": None, "killed": None, "minimal_test_count": None}


@pytest.fixture(autouse=True)
def isolated_shipped(tmp_path, monkeypatch):
    path = tmp_path / "shipped.json"
    path.write_text("{}")
    monkeypatch.setattr(budget, "SHIPPED", path)


def calls(fill="filled"):
    return [
        {
            "qualname": name,
            "fill": fill,
            "write_budget": {"form": FORM, "score": 10, "prompt_chars": 100, "thinking": False},
            "telemetry": {"output_tokens": 20, "prompt_tokens": 50, "done_reason": "length" if fill == "truncated" else "stop"},
        }
        for name in ("a", "b", "c")
    ]


def produced(route="handback", *, clear=False, fill="filled"):
    fates = {name: {"route": route, "ending": "converge:settled" if clear else "audit:fix_failing_test", "sigma": SIGMA, "clear": clear} for name in ("a", "b", "c")}
    return contract._calibration_rows(MODEL, calls(fill), fates, "written")


def profile(rows, thinking=False):
    return {"think": thinking, "write_calibration": {FORM: {"rows": rows, "margin": 2.0}}}


@pytest.mark.parametrize("fates", [{}, {name: {"route": "skipped", "ending": "incomplete", "sigma": SIGMA, "clear": False} for name in ("a", "b", "c")}])
def test_absent_or_skipped_fate_never_votes_as_behavioral_failure(fates):
    rows = contract._calibration_rows(MODEL, calls(), fates, "incomplete")
    before = copy.deepcopy(rows)
    assert [row["correct"] for row in rows] == [False] * 3
    assert budget.route(MODEL, profile(rows), FORM) == "call"
    assert [budget._attempt_status(row) for row in rows] == ["unmeasured"] * 3
    assert budget.merge_rows({}, MODEL, rows)[MODEL][FORM]["rows"] == rows
    assert budget.calibrate(rows, 2.0) == {"plain": None, "thinking": None, "chars_per_token": 2.0, "rows": 3, "skipped": 0, "missing": ["plain", "thinking"]}
    assert rows == before


@pytest.mark.parametrize("route", [None, "", "skipped", "unexpected", 1, [], {}])
def test_nonfinal_fate_on_filled_rows_does_not_vote(route):
    rows = [{**row, "route": route} for row in produced()]
    assert budget.route(MODEL, profile(rows), FORM) == "call"
    assert budget._attempt_status(rows[0]) == "unmeasured"


def test_missing_fate_field_on_a_filled_row_is_unmeasured():
    rows = produced()
    for row in rows:
        del row["route"]
    assert budget.route(MODEL, profile(rows), FORM) == "call"
    assert budget._attempt_status(rows[0]) == "unmeasured"


@pytest.mark.parametrize("row", [None, [], "wrong", {}])
def test_malformed_or_empty_rows_never_vote(row):
    assert budget._attempt_status(row) == "invalid"
    assert budget.route(MODEL, profile([row, row, row]), FORM) == "call"
    assert budget.route(MODEL, profile([]), FORM) == "call"


@pytest.mark.parametrize("correct", [None, 0, 1, "false", [], {}])
def test_invalid_correctness_is_not_a_failed_or_successful_vote(correct):
    rows = [{**row, "correct": correct} for row in produced()]
    assert budget.route(MODEL, profile(rows), FORM) == "call"
    assert budget._attempt_status(rows[0]) == "invalid"
    assert budget.merge_rows({}, MODEL, rows) == {}


def test_missing_correctness_is_invalid_and_cannot_rescue_real_failures():
    missing = produced("done", clear=True)[0]
    del missing["correct"]
    assert budget._attempt_status(missing) == "invalid"
    assert budget.route(MODEL, profile([*produced(), missing]), FORM) == "decompose"


@pytest.mark.parametrize(("tokens", "status"), [(None, "invalid"), (True, "invalid"), (False, "invalid"), (-1, "invalid"), (1.0, "invalid"), (0, "wrong"), (1, "wrong")])
def test_output_token_counts_keep_bool_and_integer_distinct(tokens, status):
    rows = [{**row, "output_tokens": tokens} for row in produced()]
    assert budget._attempt_status(rows[0]) == status
    assert budget.route(MODEL, profile(rows), FORM) == ("decompose" if status == "wrong" else "call")


@pytest.mark.parametrize("thinking", [None, 0, 1, "false"])
def test_invalid_setup_does_not_vote(thinking):
    rows = [{**row, "thinking": thinking} for row in produced()]
    assert budget._attempt_status(rows[0]) == "invalid"
    assert budget.route(MODEL, profile(rows), FORM) == "call"


def test_wrong_threshold_success_and_setup_boundaries_remain():
    wrong = produced()
    correct = produced("done", clear=True)[0]
    assert budget.route(MODEL, profile(wrong[:2]), FORM) == "call"
    assert budget.route(MODEL, profile(wrong), FORM) == "decompose"
    assert budget.route(MODEL, profile([*wrong, correct]), FORM) == "call"
    assert budget._attempt_status(correct) == "correct"
    assert budget.route(MODEL, profile(wrong, thinking=True), FORM) == "call"
    assert budget.route(MODEL, profile([{**row, "thinking": True} for row in wrong], thinking=True), FORM) == "decompose"


def test_unknown_success_bit_cannot_rescue_real_failures():
    unknown = {**produced("done", clear=True)[0], "route": "skipped"}
    assert budget._attempt_status(unknown) == "unmeasured"
    assert budget.route(MODEL, profile([*produced(), unknown]), FORM) == "decompose"


def test_typed_reply_refusals_remain_failures_even_when_the_function_is_skipped():
    rows = produced("skipped", fill="bad_reply:unparseable")
    assert budget.route(MODEL, profile(rows), FORM) == "decompose"


def test_truncation_keeps_its_tokens_and_never_votes_for_decomposition():
    rows = produced("skipped", fill="truncated")
    assert [budget._attempt_status(row) for row in rows] == ["truncated"] * 3
    assert budget.route(MODEL, profile(rows), FORM) == "call"
    assert budget.merge_rows({}, MODEL, rows)[MODEL][FORM]["rows"] == rows
    assert budget.calibrate(rows, 2.0)["rows"] == 3
    assert all(row["output_tokens"] == 20 and row["done_reason"] == "length" for row in rows)


def test_old_profile_rows_without_harvest_fields_keep_explicit_correctness():
    keys = ("score", "output_tokens", "prompt_chars", "prompt_tokens", "correct", "thinking")
    rows = [{key: row[key] for key in keys} for row in produced()]
    for index, row in enumerate(rows):
        row["score"] += index
    assert budget.route(MODEL, profile(rows), FORM) == "decompose"
    assert budget.route(MODEL, profile([*rows, {**rows[0], "correct": True}]), FORM) == "call"


def test_sigma_filters_and_observation_status_both_reach_the_route():
    rows = [{**row, "sigma_reference": 5, "sigma_regime": "examples:teaching"} for row in produced("skipped")]
    assert budget.route(MODEL, profile(rows), FORM, sigma=5, regime="examples:teaching") == "call"
    rows = [{**row, "route": "handback"} for row in rows]
    assert budget.route(MODEL, profile(rows), FORM, sigma=5, regime="examples:teaching") == "decompose"
    assert budget.route(MODEL, profile(rows), FORM, sigma=6, regime="examples:teaching") == "call"
    assert budget.route(MODEL, profile(rows), FORM, sigma=5, regime="examples:intent_calls") == "call"


def test_cli_calibration_reports_unknown_and_truncated_observations_without_losing_them(tmp_path, capsys):
    rows = [*produced("skipped"), *produced("skipped", fill="truncated")]
    run = tmp_path / "run"
    run.mkdir()
    (run / "calibration.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    assert contract.main(["calibrate", str(run), "--write"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "rows=6\tcorrect=0\troute=call" in lines[0]
    assert lines[0].endswith("\tunmeasured=3\ttruncated=3")
    assert json.loads(budget.SHIPPED.read_text())[MODEL][FORM]["rows"] == rows
    assert budget.route(MODEL, {"think": False}, FORM) == "call"


def test_actual_partial_play_keeps_filled_sibling_unmeasured(tmp_path):
    from tests.test_loop import EXCESS, WRITER, Wire, seated, written
    from uroboros.harness.model import TransportError

    def forbidden_detective(_argv):
        pytest.fail("an incomplete play must not start Detective")

    wire = Wire((EXCESS, "stop"), TransportError("scripted sibling failure"))
    out = tmp_path / "play"
    result = contract.play(written(tmp_path, seated("usage-bill.form.json")), out, WRITER, chat=wire, runner=forbidden_detective)
    assert result["outcome"] == "incomplete"
    rows = [json.loads(line) for line in (out / "calibration.jsonl").read_text().splitlines()]
    filled = next(row for row in rows if row["fill"] == "filled")
    assert (filled["route"], filled["ending"], filled["correct"]) == ("skipped", "incomplete", False)
    copies = [{**filled, "qualname": name} for name in ("a", "b", "c")]
    assert budget.route(MODEL, {"write_calibration": {filled["form"]: {"rows": copies, "margin": 2.0}}}, filled["form"]) == "call"
    assert budget._attempt_status(filled) == "unmeasured"

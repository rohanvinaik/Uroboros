"""Useful questions and transfer are exercised through actual confirmed contracts."""

import ast
import copy
import json
import subprocess
import sys

import pytest

from uroboros.harness import (
    authoring,
    learning,
    learning_project,
    learning_questions,
    premises,
    repair,
)
from uroboros.harness import contract as contracts


def _expr(text):
    status, tree = contracts.json_from_ast(ast.parse(text, mode="eval").body)
    assert status == "ok"
    return tree


def _unit(name="f", parameter="x", formula=None, samples=(0, 1), choices=None):
    formula = parameter if formula is None else formula
    spec = {"path": f"{name}_module.py", "doc": "A deliberately small learning family.", "functions": [
        {"name": name, "prose": f"Return {formula}.", "inputs": {parameter: "int"}},
    ]}
    drafted = authoring.draft(spec, {"kind": "model", "model": "local", "call": "author"})
    assert drafted["outcome"] == "drafted", drafted
    status, unit = premises.confirm(drafted["contract"], name, "independent fixture review",
                                    {"kind": "model", "model": "local", "call": "review"})
    assert status == "confirmed"
    finalized = authoring.finalize(unit)
    assert finalized["outcome"] == "written", finalized
    unit = finalized["contract"]
    template = unit["body"][0]["ast_template"]
    template.pop("holes")
    template.pop("syntax", None)
    template.pop("results", None)
    template["choices"] = {"result": {label: _expr(value) for label, value in
                                     (choices or {"identity": parameter, "zero": "0", "twice": f"{parameter} * 2"}).items()}}
    unit["body"][0]["intent_test"]["source"] = "def test_samples():\n" + "\n".join(f"    {name}({value!r})" for value in samples)
    assert contracts.contract_verdict(unit) == "ok"
    assert premises.state(unit, name) == "known"
    return unit


def _labels(replies):
    return [reply["choices"]["result"] for reply in replies]


def test_measured_question_beats_redundant_point_and_fixes_common_choice():
    unit = _unit()
    before = copy.deepcopy(unit)
    result = learning_questions.plan(unit, "f", learning.empty(), budget=2)
    assert unit == before
    assert result["question_count"] == 1
    question = result["questions"][0]
    assert question["call"] == "f(1)" and question["separated_pairs"] == 3
    assert {row["call"]: row["separated_pairs"] for row in question["alternatives"]} == {"f(0)": 0, "f(1)": 3}
    assert question["partition_scope"] == "exact_typed_outcome_representations"
    assert _labels(result["live"]) == ["identity"]
    assert set(_labels(result["rejected"])) == {"zero", "twice"}
    assert result["forced_choices"] == {"result": "identity"}
    assert result["family"] == {"scope": "choice_product", "complete": True, "total": 3, "live": 1, "rejected": 2}
    assert result["memory"]["rules"]
    assert "finite family" in result["guidance"]


def test_remaining_choice_cover_changes_the_next_question_then_replans_after_its_answer():
    unit = _unit(samples=(0, 1, 2, 3), choices={
        "identity": "x", "except_two": "x + (1 if x != 2 else 0)", "odd": "x + x % 2",
        "last_two": "x + (1 if x >= 2 else 0)", "only_two": "x + (1 if x == 2 else 0)",
    })
    plan = learning_questions.plan(unit, "f", learning.empty(), budget=3)
    first, second, third = plan["questions"]
    old_choice = min(first["alternatives"], key=lambda item: (-item["separated_pairs"], item["call"]))["call"]
    assert old_choice == "f(1)"
    assert first["call"] == "f(2)"
    basis = first["selection"]
    assert basis["policy"] == "live_choice_pair_cover" and basis["standing"] == "exact"
    assert basis["lower"] == basis["upper"] == 3
    assert set(basis["chosen_calls"]) == {"f(0)", "f(2)", "f(3)"}
    assert basis["separable_pairs"] == 10 and basis["unseparated_pairs"] == 0
    assert first["check"] == "checked" and first["live_after"] == 3
    after = second["selection"]
    assert after["candidates"] == sorted(set(basis["candidates"]) - set(first["rejected"]))
    assert first["call"] not in after["observed_partitions"]
    assert after["lower"] == after["upper"] == 2
    assert second["call"] in after["chosen_calls"]
    assert third["selection"]["lower"] == third["selection"]["upper"] == 1
    assert _labels(plan["live"]) == ["identity"]


def test_retained_point_rejects_unseen_body_and_renamed_parameters_with_fresh_intent():
    learned = learning_questions.plan(_unit(), "f", learning.empty(), budget=1)
    other = _unit("renamed", "y", samples=(0,), choices={"right": "y", "unseen_wrong": "y + 5"})
    transferred = learning_questions.plan(other, "renamed", learned["memory"], budget=0)
    assert _labels(transferred["live"]) == ["right"]
    assert _labels(transferred["rejected"]) == ["unseen_wrong"]
    assert transferred["question_count"] == 0
    changed = _unit("different", "z", formula="z plus 5", choices={"right": "z + 5", "old": "z"})
    refreshed = learning_questions.plan(changed, "different", learned["memory"], budget=0)
    assert _labels(refreshed["live"]) == ["right"]
    assert _labels(refreshed["rejected"]) == ["old"]


def test_correlated_assignments_stay_whole():
    unit = _unit(formula="x plus 1", samples=(1,))
    template = unit["body"][0]["ast_template"]
    template["choices"] = {"left": {"zero": _expr("0"), "one": _expr("1")},
                           "right": {"one": _expr("1"), "two": _expr("2")}}
    template["code"] = [{"_type": "Return", "value": {"_type": "BinOp", "left": {"$slot": "left"},
                                                   "op": "Add", "right": {"$slot": "right"}}}]
    result = learning_questions.plan(unit, "f", learning.empty(), budget=1)
    assert result["family"]["total"] == 4
    assert {repair.candidate_key(reply) for reply in result["live"]} == {
        repair.candidate_key({"choices": {"left": "zero", "right": "two"}}),
        repair.candidate_key({"choices": {"left": "one", "right": "one"}}),
    }
    assert result["forced_choices"] == {}


def test_unknown_observation_is_no_bucket_and_eliminates_nothing(monkeypatch):
    unit = _unit(samples=(1,))
    observe = learning.observe

    def unavailable(unit, qualname, reply, call):
        if reply["choices"]["result"] == "twice":
            return {"status": "unresolved", "code": "fixture_unobserved"}
        return observe(unit, qualname, reply, call)

    monkeypatch.setattr(learning, "observe", unavailable)
    result = learning_questions.plan(unit, "f", learning.empty(), budget=1)
    question = result["questions"][0]
    assert question["separated_pairs"] == 1 and question["known"] == 2
    assert len(question["partition"]) == 2 and len(question["unknown"]) == 1
    assert question["selection"]["separable_pairs"] == 1
    assert question["selection"]["unseparated_pairs"] == 2
    assert question["selection"]["unobserved_cells"] == 1
    assert set(_labels(result["live"])) == {"identity", "twice"}
    assert _labels(result["rejected"]) == ["zero"]
    assert any(row["code"] == "fixture_unobserved" for row in result["residuals"])


def test_explicit_sample_of_replies_keeps_its_open_family_standing():
    alternatives = [{"choices": {"result": value}} for value in ("identity", "twice")]
    result = learning_questions.plan(_unit(), "f", learning.empty(), budget=1, candidates=alternatives)
    assert not result["family"]["complete"]
    assert result["questions"][0]["selection"] == {"policy": "observed_pair_count", "family": "supplied"}


def test_unknown_only_has_no_question_judgment_or_retention(monkeypatch):
    unit = _unit()
    monkeypatch.setattr(learning, "observe", lambda *args: {"status": "unresolved", "code": "unavailable"})
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("unknown must not reach a judge"))
    result = learning_questions.plan(unit, "f", learning.empty())
    assert result["live"] and not result["rejected"]
    assert result["questions"] == [] and result["memory"] == learning.empty()
    assert {r["code"] for r in result["residuals"]} == {"unavailable", "learning_no_distinguishing_point"}


@pytest.mark.parametrize("budget", [None, True, -1, 9, 1.5, "2"])
def test_invalid_budgets_do_not_observe_or_judge(monkeypatch, budget):
    monkeypatch.setattr(learning, "observe", lambda *args: pytest.fail("invalid budget"))
    result = learning_questions.plan(None, "f", learning.empty(), budget=budget)
    assert result["residuals"] == [{"code": "learning_budget_invalid"}]
    assert result["memory"] == learning.empty() and not result["rejected"]
    result = learning_questions.project({"x": None}, budget=budget)
    assert result["residuals"] == [{"code": "learning_budget_invalid"}]


@pytest.mark.parametrize("memory", [None, {}, [], {"format": "uroboros.learning/1", "rules": [None]}])
def test_invalid_memory_never_becomes_a_fresh_ledger(memory):
    result = learning_questions.plan(None, "f", memory)
    assert result["memory"] is None
    assert result["residuals"] == [{"code": "learning_memory_invalid"}]


@pytest.mark.parametrize("unit", [None, {}, [], {"format": contracts.FORMAT, "body": [None]}])
def test_malformed_units_have_named_residuals(unit):
    result = learning_questions.plan(unit, "f", learning.empty())
    assert result["status"] == "unresolved" and result["residuals"]
    assert result["questions"] == [] and result["memory"] == learning.empty()


def test_open_ast_is_unenumerated_until_explicit_alternatives_supplied():
    unit = _unit()
    template = unit["body"][0]["ast_template"]
    template["choices"] = {}
    template["holes"] = {"result": "expr"}
    result = learning_questions.plan(unit, "f", learning.empty(), budget=0)
    assert result["family"]["scope"] == "unenumerated" and result["family"]["total"] is None
    assert result["status"] == "unresolved"
    supplied = [{"holes": {"result": _expr("x")}}, {"holes": {"result": _expr("x + 9")}}]
    result = learning_questions.plan(unit, "f", learning.empty(), candidates=supplied)
    assert result["family"]["scope"] == "supplied" and not result["family"]["complete"]
    assert result["live"] == supplied[:1]


def test_normalized_calls_and_retained_points_are_not_asked_twice():
    unit = _unit()
    unit["body"][0]["intent_test"]["source"] = "def test_points():\n    f( 1 )\n    f(x=1)\n    f(0)\n"
    first = learning_questions.plan(unit, "f", learning.empty())
    assert first["question_count"] == 1
    assert len(first["questions"][0]["alternatives"]) == 2
    second = learning_questions.plan(unit, "f", first["memory"])
    assert second["question_count"] == 0
    assert second["live"] == first["live"]


def test_measured_bool_and_int_distinctions_preserve_existing_decider_authority():
    unit = _unit(samples=(1,), choices={"integer": "1", "boolean": "True"})
    result = learning_questions.plan(unit, "f", learning.empty(), budget=1)
    assert {row["outcome"] for row in result["questions"][0]["partition"]} == {"returns:True", "returns:1"}
    assert result["questions"][0]["separated_pairs"] == 1
    question = result["questions"][0]
    records = [item["record"] for item in question["observations"]]
    check, judgments = premises.decide_records(unit, "f", records)
    assert check == "checked" and question["judgments"] == judgments
    contradicted = {item["candidate"] for item in question["observations"]
                    if judgments[item["record"]["id"]]["verdict"].startswith("contradicts:")}
    assert {repair.candidate_key(reply) for reply in result["rejected"]} == contradicted


def test_complete_family_requires_actual_writer_schema_boundary(monkeypatch):
    unit = _unit()
    actual = contracts.call_schema(unit, "f")
    actual["properties"]["objects"] = {"type": "object"}
    actual["required"].append("objects")
    monkeypatch.setattr(contracts, "call_schema", lambda *args: actual)
    monkeypatch.setattr(learning, "observe", lambda *args: pytest.fail("unsupported writer cells"))
    result = learning_questions.plan(unit, "f", learning.empty())
    assert result["family"]["total"] is None and not result["family"]["complete"]
    assert result["residuals"] == [{"code": "learning_writer_cells_unenumerated"}]


def test_same_invocation_keeps_exact_rejection_when_rule_frame_cannot_be_retained(monkeypatch):
    def unsupported(memory, *args, **kwargs):
        return {"status": "unresolved", "memory": copy.deepcopy(memory), "judgment": None,
                "check": "learning_frame_unsupported", "residuals": [{"code": "learning_frame_unsupported"}]}

    monkeypatch.setattr(learning, "retain", unsupported)
    result = learning_questions.project({"unit": _unit()}, budget=1)
    final = result["plans"]["unit"]["f"]
    assert _labels(final["live"]) == ["identity"]
    assert set(_labels(final["rejected"])) == {"zero", "twice"}
    assert result["memory"] == learning.empty()
    assert {r["code"] for r in final["residuals"]} == {"learning_frame_unsupported"}


@pytest.mark.parametrize("alternatives", [[], {}, (), [None], [{"choices": {"result": ("identity",)}}]])
def test_malformed_or_empty_supplied_family_does_not_manufacture_facts(alternatives):
    result = learning_questions.plan(_unit(), "f", learning.empty(), candidates=alternatives)
    assert result["status"] == "unresolved" and result["family"]["total"] is None
    assert result["memory"] == learning.empty() and not result["questions"]


def test_family_limit_is_unenumerated_not_a_truncated_complete_space(monkeypatch):
    unit = _unit(choices={f"v{value}": str(value) for value in range(33)})
    monkeypatch.setattr(learning, "observe", lambda *args: pytest.fail("family is outside bound"))
    result = learning_questions.plan(unit, "f", learning.empty())
    assert result["family"]["total"] is None and not result["family"]["complete"]
    assert result["residuals"] == [{"code": "learning_family_bound"}]


def test_authored_test_source_is_parsed_without_execution():
    unit = _unit()
    unit["body"][0]["intent_test"]["source"] += "\nraise RuntimeError('test source must not execute')\n"
    result = learning_questions.plan(unit, "f", learning.empty())
    assert _labels(result["live"]) == ["identity"]


def test_project_final_propagation_updates_earlier_units_and_global_budget():
    earlier = _unit("early", samples=(0,))
    later = _unit("later", "y", samples=(1,))
    result = learning_questions.project({"a": earlier, "b": later}, budget=1)
    assert result["questions_used"] == 1
    assert result["scheduling"] == "sorted_unit_then_function_order"
    assert _labels(result["plans"]["a"]["early"]["live"]) == ["identity"]
    assert _labels(result["plans"]["b"]["later"]["live"]) == ["identity"]
    assert result["plans"]["a"]["early"]["initial_residuals"] == [{"code": "learning_no_distinguishing_point", "measured": 1}]
    assert result["status"] == "ready"


def test_project_transferred_outside_domain_point_is_a_residual_not_an_exclusion():
    memory = learning_questions.plan(_unit(), "f", learning.empty(), budget=1)["memory"]
    unit = _unit("negative", samples=(-1,))
    unit["body"][0]["domain"] = "x < 0"
    status, unit = premises.confirm(unit, "negative", "review changed domain",
                                   {"kind": "model", "model": "local", "call": "changed-review"})
    assert status == "confirmed"
    result = learning_questions.project({"changed": unit}, memory, budget=0)
    assert result["status"] == "unresolved"
    assert {r["code"] for r in result["residuals"]} == {"outside_domain"}
    final = result["plans"]["changed"]["negative"]
    assert len(final["live"]) == 3 and final["rejected"] == []
    assert result["memory"] == memory


def test_open_signature_keeps_mapped_named_points_for_writer_guidance():
    memory = learning_questions.plan(_unit(), "f", learning.empty(), budget=1)["memory"]
    unit = _unit("open_function")
    unit["body"][0].pop("ast_template")
    status, unit = premises.confirm(unit, "open_function", "review open cells",
                                   {"kind": "model", "model": "local", "call": "open-review"})
    assert status == "confirmed"
    result = learning_questions.plan(unit, "open_function", memory, budget=0)
    assert result["constraints"] == [{"call": "open_function(x=1)"}]
    assert "open_function(x=1)" in result["guidance"]
    assert result["family"]["total"] is None
    assert result["residuals"] == [{"code": "learning_open_ast"}]


def test_real_project_command_writes_reusable_ledger_and_scoped_evidence(tmp_path):
    (tmp_path / "unit.json").write_text(json.dumps(_unit()))
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"units": {"example": "unit.json"}}))
    output = tmp_path / "out"
    invoked = subprocess.run([sys.executable, "-m", "uroboros.harness.learning_project", str(manifest),
                              "--out", str(output), "--budget", "1"], text=True, capture_output=True, check=False)
    assert invoked.returncode == 0, invoked.stdout + invoked.stderr
    receipt = json.loads(invoked.stdout)
    assert receipt["status"] == "ready" and receipt["questions_used"] == 1
    assert "memory" not in receipt and receipt["rule_count"] > 0
    compact_plan = receipt["plans"]["example"]["f"]
    assert set(compact_plan) == {"family", "forced_choices", "question_count", "residuals"}
    assert receipt["artifacts"] == {"memory": str(output / "learning.json"), "evidence": str(output / "project.json")}
    evidence = json.loads((output / "project.json").read_text())
    memory = learning.validate(json.loads((output / "learning.json").read_text()))
    assert evidence["questions_used"] == 1 and memory["rules"]
    assert "memory" not in evidence and evidence["memory_artifact"] == str(output / "learning.json")
    assert "memory" not in evidence["plans"]["example"]["f"]
    assert evidence["plans"]["example"]["f"]["memory_artifact"] == str(output / "learning.json")
    again = learning_project.run(manifest, output)
    assert again["residuals"][0]["code"] == "learning_out_exists"


@pytest.mark.parametrize("spec", [None, [], {}, {"units": []}, {"units": {}}, {"units": {"x": None}}])
def test_command_refuses_malformed_manifest_without_output(tmp_path, spec):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(spec))
    output = tmp_path / "out"
    result = learning_project.run(manifest, output)
    assert result["exit_code"] == 2 and not output.exists()


def test_command_invalid_options_and_memory_do_not_create_output(tmp_path):
    output = tmp_path / "out"
    assert learning_project.run(None, output, budget=True)["residuals"] == [{"code": "learning_budget_invalid"}]
    assert not output.exists()
    (tmp_path / "unit.json").write_text(json.dumps(_unit()))
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"units": {"example": "unit.json"}}))
    memory = tmp_path / "memory.json"
    memory.write_text("null")
    assert learning_project.run(manifest, output, memory_file=memory)["residuals"] == [{"code": "learning_memory_invalid"}]
    assert not output.exists()


@pytest.mark.parametrize("source", ['{"units": {"x": "a", "x": "b"}}', '{"units": {"x": NaN}}'])
def test_command_strict_json_does_not_silently_drop_declared_units(tmp_path, source):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(source)
    output = tmp_path / "out"
    result = learning_project.run(manifest, output)
    assert result["residuals"] == [{"code": "learning_manifest_unreadable"}]
    assert not output.exists()

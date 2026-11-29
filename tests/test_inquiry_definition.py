"""Replay control-13's real writer and repair packets without inference.

The CLI test scripts the model, Detective outcomes and last admission verdict.
Construction, compiler, witness observers, request decoding and line routing are real.
"""

import ast
import copy
import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from uroboros.harness import (
    admission,
    contract,
    daemon,
    inquiry,
    inquiry_definition,
    inquiry_schema,
    local_calls,
    model,
    premises,
)

ARCHIVE = Path(__file__).parents[1] / "experiments/project-20261118/results/local4b-control-13"


@pytest.fixture(scope="module")
def recorded():
    manifest = json.loads((ARCHIVE / "manifest.json").read_bytes())
    archive = ARCHIVE / "evidence.tar.gz"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == manifest["evidence_sha256"]
    prefix = "project/design_01/unit/"
    with tarfile.open(archive) as saved:
        def read(name):
            path = prefix + name
            src = saved.extractfile("campaign/" + path)
            assert src is not None
            data = src.read()
            assert hashlib.sha256(data).hexdigest() == manifest["files"][path]
            return data
        return (json.loads(read("contract_00.json")), json.loads(read("attempt_00/reissue_01.json")),
                json.loads(read("attempt_00/inquiry_01/inquiry.json"))["repair"],
                [json.loads(s) for s in read("attempt_00/round_00/calls.jsonl").splitlines()],
                json.loads(read("attempt_00/round_00/play.json"))["detective"])


def _answer(operation="try_definition"):
    info = {"relation": "r1"} if operation == "try_definition" else {"holes": {"result": "len(text) + 2"}}
    return {"operation": operation, **info, "claim": "Try the selected construction.", "revision_of": None}


def test_named_selection_and_an_open_choice_use_the_same_observer(recorded):
    _, repaired, repair, _, _ = recorded
    offer = inquiry_definition.offer(repaired, "charge", repair)
    assert offer["status"] == "offered" and offer["basis"] == repair["basis"]
    assert offer["previous"]["record"]["observed"] == {"raises": "TypeError"}
    assert offer["previous"]["judgment"]["expected"] == "3"
    assert offer["proposed"]["record"]["observed"] == {"returns": "3"}
    assert offer["proposed"]["judgment"]["verdict"] == "entailed"
    planned = inquiry_schema.request(repaired, "charge", definition=offer)
    assert local_calls.matches(_answer(), planned["form"]) and local_calls.matches(_answer("construct"), planned["form"])
    assert not local_calls.matches({**_answer(), "relation": "different"}, planned["form"])
    excluded = inquiry_schema.request(repaired, "charge", definition=offer, construction_exclusions=[offer["holes"]])
    assert not local_calls.matches(_answer(), excluded["form"])
    assert local_calls.matches(_answer("construct"), excluded["form"])


@pytest.mark.parametrize("bad", ["True", "bool(len(text))", "text * 3", "3 / len(text)", "text.__len__()", "len(text, 1)"])
def test_unrepresented_or_wrongly_typed_expressions_have_no_choice(recorded, bad):
    _, unit, _, _, _ = recorded
    compiled = premises.compile_premises(unit, "charge")
    compiled["relations"][0]["defines"] = bad
    assert inquiry_definition._operand(unit, "charge", compiled)["code"] == "inquiry_definition:expression"


@pytest.mark.parametrize("divisor", ["2", "+2", "-2", "1024", "-1024"])
def test_floor_division_admits_bounded_nonzero_integer_literals(recorded, divisor):
    _, unit, _, _, _ = recorded
    compiled = premises.compile_premises(unit, "charge")
    expression = f"len(text) // {divisor} * 3 + 1"
    compiled["relations"][0]["defines"] = expression
    assert inquiry_definition._operand(unit, "charge", compiled) == {
        "status": "eligible", "relation": "r1", "holes": {"result": expression},
    }


@pytest.mark.parametrize("expression", [
    "len(text) // 0", "len(text) // -0", "len(text) // +0",
    "len(text) // True", "len(text) // -True", "len(text) // 2.0", "True // 2",
    "len(text) // len(text)", "len(text) // (2 - 2)", "len(text) // (1 + 1)",
    "len(text) // 1025", "len(text) // -1025", "len(text) // 2" + " + 1" * 9,
    "len(text) % 2", "len(text) ** 2",
])
def test_floor_division_keeps_the_typed_expression_bounds(recorded, expression):
    _, unit, _, _, _ = recorded
    compiled = premises.compile_premises(unit, "charge")
    compiled["relations"][0]["defines"] = expression
    assert inquiry_definition._operand(unit, "charge", compiled)["code"] == "inquiry_definition:expression"


def test_floor_division_does_not_infer_nonzero_from_an_int_input():
    expression = ast.parse("count // divisor", mode="eval").body
    assert not inquiry_definition._integer_expression(expression, {"count": "int", "divisor": "int"})


@pytest.mark.parametrize("field,value", [("when", [["text", "==", ""]]), ("open", "len(text) == 0"),
                                          ("effect", True), ("refusal", {"exception": "ValueError"})])
def test_partial_conditions_exceptions_and_effects_have_no_choice(recorded, field, value):
    _, unit, _, _, _ = recorded
    compiled = premises.compile_premises(unit, "charge")
    compiled["relations"][0][field] = value
    assert inquiry_definition._operand(unit, "charge", compiled)["code"] == "inquiry_definition:partial_definition"


def test_basis_and_confirmed_single_obligation_required(recorded):
    _, unit, repair, _, _ = recorded
    assert inquiry_definition.offer(unit, "charge", {**repair, "basis": "stale"})["code"] == "inquiry_definition:authority"
    assert inquiry_definition.offer(unit, "charge", {**repair, "rejected": []})["code"] == "inquiry_definition:no_failed_candidate"
    draft = copy.deepcopy(unit)
    raw = contract._find(draft, "charge")[0]["premises"]
    raw.pop("confirmation")
    raw["status"] = "proposed"
    assert inquiry_definition.offer(draft, "charge", {**repair, "basis": contract.contract_digest(draft)})["code"] == "inquiry_definition:authority"
    compiled = premises.compile_premises(unit, "charge")
    compiled["relations"] *= 2
    assert inquiry_definition._operand(unit, "charge", compiled)["code"] == "inquiry_definition:competing_obligations"
    status, compatible = contract.json_from_ast(ast.parse("3", mode="eval").body)
    assert status == "ok"
    # Agreement at a former probe input cannot hide a different legal point.
    prior = {"holes": {"result": compatible}}
    found = inquiry_definition.offer(unit, "charge", {**repair, "rejected": [prior]})
    assert found["status"] == "offered"
    assert found["point_origin"]["kind"] == "teaching_point"
    assert found["previous"]["record"]["observed"] == {"returns": "3"}
    assert found["proposed"]["record"]["observed"] != {"returns": "3"}


def test_extra_dependency_domain_shadow_and_other_signatures_are_ineligible(recorded):
    _, original, _, _, _ = recorded
    compiled = premises.compile_premises(original, "charge")
    assert inquiry_definition._operand(original, "charge", {**compiled, "domain": "len(text) > 0"})["code"] == "inquiry_definition:frame"
    assert inquiry_definition._operand(original, "charge", {**compiled, "inputs": {"text": "bool"}})["code"] == "inquiry_definition:frame"
    unit = copy.deepcopy(original)
    node = contract._find(unit, "charge")[0]
    node["combines"] = ["charge_impl"]
    assert inquiry_definition._operand(unit, "charge", compiled)["code"] == "inquiry_definition:frame"
    del node["combines"]
    node["ast_template"]["signature"]["returns"]["id"] = "bool"
    assert inquiry_definition._operand(unit, "charge", compiled)["code"] == "inquiry_definition:signature"
    unit = copy.deepcopy(original)
    unit["body"].append({"class": "len", "members": []})
    assert inquiry_definition._operand(unit, "charge", compiled)["code"] == "inquiry_definition:signature"


def test_original_non_ascii_counterexample_against_both_archived_writer_replies(recorded):
    original, _, _, writers, _ = recorded
    for writer in writers:
        name = writer["qualname"]
        call = f"{name}('é')"
        result = inquiry_definition._check(original, name, json.loads(writer["reply"]), call)
        assert result["record"]["observed"] == {"raises": "TypeError"}
        assert result["judgment"]["verdict"] == "contradicts:relation:r1" and result["judgment"]["expected"] == "3"


@pytest.mark.parametrize("operation", ["try_definition", "construct", "recorded"])
def test_control_writer_replies_then_two_selected_repairs_reach_cli_admission(tmp_path, monkeypatch, recorded, operation):
    original, _, _, writers, initial_audit = recorded
    out = tmp_path / "line"
    source = tmp_path / "contract.json"
    source.write_text(json.dumps(original))
    pending = list(writers)
    offers = []
    selections = []
    live = json.loads((ARCHIVE.parent / "local4b-confirmed-unit-01/report.json").read_bytes())
    recorded_selections = {row["episodes"][0]["function"]: row["episodes"][0]["selected"] for row in live["inquiries"]}

    def send(_endpoint, payload, _timeout, _api):
        context = json.loads(payload["messages"][0]["content"])
        if "construction_task" in context:
            offer = context["construction"]["try_definition"]
            offers.append((context["function"], offer["holes"]))
            answer = _answer(operation)
            if operation == "construct":
                answer["holes"] = {"result": "(" + offer["holes"]["result"] + ")"}
            elif operation == "recorded":
                answer = recorded_selections[context["function"]]
            selections.append(answer)
            return json.dumps({"answer": answer}), {}
        if pending:
            row = pending.pop(0)
            intent = context["function"].pop("writer_intent")
            held = contract._find(original, row["qualname"])[0]["premises"]
            assert intent == {
                "parameters": [{"name": "text", "type": "str"}],
                "rules": [],
                "relations": [{field: relation[field] for field in ("id", "when", "holds", "clause")} for relation in held["relations"]],
                "restatement": held["confirmation"]["restatement"],
                "return_type": "int",
            }
            message = {**payload["messages"][0], "content": json.dumps(context, ensure_ascii=False, indent=1)}
            assert [message, *payload["messages"][1:]] == row["request"]["messages"]
            assert payload["format"] == row["request"]["format"]
            return row["reply"], {}
        return json.dumps({"decision": "code_wrong"}), {}

    monkeypatch.setattr(model, "chat", send)

    def measure(folder, *_args, **_options):
        report = copy.deepcopy(initial_audit)
        targets = {node.name: ast.unparse(node.body[-1]) for node in ast.parse((folder / original["path"]).read_text()).body
                   if isinstance(node, ast.FunctionDef)}
        for name, body in targets.items():
            if body in ("return 3 * len(text)", "return len(text) * 3"):
                report["functions"][name] = {"route": "done", "ending": "converge:done", "class": "clean", "runs": []}
        return report

    monkeypatch.setattr(daemon, "drive", measure)
    admissions = []
    def decline(folder, *_args, **_options):
        admissions.append(folder)
        return {"outcome": "refused", "code": "fixture:admission_refused"}

    monkeypatch.setattr(admission, "admit", decline)
    status = contract.main(["--model", "qwen3.5-4b", "line", str(source), "--out", str(out),
                            "--mode", "local", "--ceiling", "2", "--inquiry-budget", "2", "--learning-budget", "2"])
    assert status == 1 and json.loads((out / "line.json").read_bytes())["outcome"] == "admission_failed"
    assert admissions == [out / "round_02"] and not pending
    assert offers == [("charge", {"result": "3 * len(text)"}), ("charge_impl", {"result": "len(text) * 3"})]
    for stage, selected in zip(("01", "02"), selections, strict=True):
        report = json.loads((out / f"inquiry_{stage}/inquiry.json").read_bytes())
        candidate = json.loads((out / f"inquiry_{stage}/candidate.json").read_bytes())
        assert report["status"] == "construction_proposed" and len(report["episodes"]) == 1
        assert report["episodes"][0]["selection"]["value"] == selected
        assert candidate["status"] == "proposed" and candidate["disposition"] == "proposed_for_play"
        assert not (out / f"round_{stage}/calls.jsonl").exists()


@pytest.mark.parametrize("expression", ["3", "len(text) * 3"])
def test_different_ast_with_same_witness_value_keeps_next_inquiry(tmp_path, recorded, expression):
    _, unit, repair, _, _ = recorded
    choices = iter([
        {**_answer("construct"), "holes": {"result": expression}},
        {"operation": "stop", "source": "", "claim": "Finish this inquiry.", "revision_of": None},
    ])
    def ask(*_args):
        return json.dumps({"answer": next(choices)}), {}
    result = inquiry.investigate(unit, "charge", repair, tmp_path / "probe", "qwen3.5-4b", chat=ask, budget=2)
    assert result["status"] == "stopped"
    first, second = result["episodes"]
    assert first["observation"]["status"] == "compiled" and second["status"] == "stopped"

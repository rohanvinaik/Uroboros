"""Script the model wire and selected line receipts through the public project CLI.

Semantic compilation, premise confirmation, the unit controller, module assembly,
sandboxed integration and checkpoint reads are real. The line fixture supplies
checked admission as input to the composition tests. No model capability or new
mutation certificate follows from a successful fixture.
"""

from __future__ import annotations

import ast
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from tests.test_build import AGREE, MODEL
from tests.test_project import _line_result, _write
from uroboros.harness import contract, detective, line, model, module_project, premises, project_translation

BRIEF = (
    "Count the characters in text with width. Return that count plus one with measure. "
    "Export measure in the measure_cmd command. Print the result for one argument. "
    "For any other arity write bad argument to stderr and exit 9."
)
ABSTAIN = {"outcome": "abstain", "reason": "The requested project interface could not be represented."}


def source_choice(prose, exact, *, choice="parent", replaces=None):
    rows = project_translation.source_scope(prose)["residuals"]
    citation, = [f"S{index}" for index, row in enumerate(rows, 1) if row["source"]["text"] == exact]
    return {"choice": choice, "citation": citation, "reason": "The cited source selects the public premise.",
            **({"replaces": replaces} if replaces else {})}


def proposal(*, width="Return the length of text.", measure="Return width(text) plus 1.", cli_module="measure_cmd"):
    return {
        "outcome": "proposed",
        "public": {"name": "measure", "parameter": "text", "return_type": "int", "implementation_module": "measure_logic", "prose": measure},
        "helpers": [
            {"name": "width", "implementation_module": "width_logic", "inputs": [{"name": "text", "type": "str"}], "prose": width},
        ],
        "command": {"module": cli_module, "error_text": "bad argument", "error_exit": 9},
    }


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    """Every CLI call consumes the same bounded response queue; excess calls fail."""
    source = tmp_path / "brief.txt"
    source.write_text(BRIEF)
    root = tmp_path / "project"
    responses = []
    requests = []

    def send(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        assert responses, "The controller requested an unbudgeted or restored reply"
        response = responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return json.dumps({"answer": response}), {"scripted": True}

    monkeypatch.setattr(model, "chat", send)

    def invoke(*options, budget=1):
        status = contract.main(["--model", MODEL, "project", str(source), "--from-brief",
                                "--out", str(root), "--design-budget", str(budget), *options])
        return status, json.loads(capsys.readouterr().out)

    return source, root, responses, requests, invoke


def scripted_selection(monkeypatch, *, selected_expression="len(text)", measure_expression="width(text) + 1", decompose_first=False):
    """Script an optional design handback and two candidate snapshots with a selected source."""
    calls = []

    def run(source, out, *_args, **_opts):
        calls.append(source)
        if decompose_first and len(calls) == 1:
            result = _line_result(source, out, "escalated")
            result["escalated"] = [{"function": "measure", "why": "decompose"}]
            _write(out / "line.json", result)
            return result
        result = _line_result(source, out)
        original = json.loads(source.read_text())
        for directory, expression in ((Path(result["played"]), "len(text) + 100"), (out / "taste", selected_expression)):
            unit = original
            for name in contract.call_order(original):
                body = expression if name.endswith(".width") else measure_expression
                status, cell = contract.json_from_ast(ast.parse(body, mode="eval").body)
                assert status == "ok"
                status, unit = contract.fill(unit, name, {"holes": {"result": cell}})
                assert status == "filled", status
            status, source_text = contract.render_module(unit)
            assert status == "ok"
            _write(directory / "contract.json", unit)
            (directory / unit["path"]).write_text(source_text)
        selected = str(out / "taste")
        result.update(selected=selected, taste={"selected": selected, "admission": {"outcome": "checked"}})
        _write(out / "line.json", result)
        return result

    monkeypatch.setattr(line, "execute_line", run)
    return calls


def read_report(root, index):
    return json.loads((root / f"design_{index:02d}" / "report.json").read_text())


def test_revised_translation_uses_selected_source_integrates_and_restores(world, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Selected-module integration requires Detective's sandbox")
    source, root, responses, requests, invoke = world
    source.write_text(BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd.")
    line_calls = scripted_selection(monkeypatch)
    width_revision = {"outcome": "replace", "return_type": "int", "behavior": {"kind": "expression", "steps": [
        {"kind": "parameter", "name": "text"}, {"kind": "length"},
    ]}}
    responses.extend([proposal(width="Return the fanciness of text."), AGREE, width_revision, AGREE, AGREE, AGREE])
    seal = module_project._seal

    def interrupt_after_first(*args):
        seal(*args)
        if args[2].name == "design_00":
            raise KeyboardInterrupt

    with monkeypatch.context() as interrupted:
        interrupted.setattr(module_project, "_seal", interrupt_after_first)
        with pytest.raises(KeyboardInterrupt):
            invoke("--taste", "--source-expressions")
    assert len(requests) == 2
    status, first = invoke("--taste", "--source-expressions", "--resume")
    assert status == 0 and first["code"] == "project:checked", first
    assert len(requests) == 6 and len(line_calls) == 1 and not responses
    rejected = read_report(root, 0)
    assert rejected["code"] == "project:semantic_residual"
    assert rejected["translation"]["residuals"] and rejected["translation"]["stage"] == "draft"
    assert not (root / "design_00" / "unit").exists()
    report = read_report(root, 1)
    child = json.loads((root / "design_01/unit/project.json").read_text())
    assert child["basis"]["options"]["source_expressions"] is True
    term = report["translation"]
    assert term["interface_reading"]["status"] == "identified"
    assert term["interface_reading"]["return_type"] == term["cli"]["return_type"] == "int"
    assert [x["operation"] for x in term["calls"]] == [
        "project_behavior_revision", "project_translation_review", "build_confirm", "build_confirm",
    ]
    assert len({c["identity"]["call"] for c in term["calls"]}) == 4
    assert "the fanciness of text" in json.dumps(term["calls"][0]["request"])
    assert BRIEF in json.dumps(term["calls"][1]["request"])
    unit = json.loads((root / "design_01" / "contract.json").read_text())
    assert contract.call_order(unit) == ["measure.width", "measure"]
    assert all(premises.state(unit, q) == "known" for q in contract.call_order(unit))
    assert premises.authoring_gate(unit) == []
    assert report["selected_unit"].endswith("/taste")
    delivered = Path(first["delivery"])
    assert set(report["assembly"]["files"]) == {"measure_logic.py", "width_logic.py", "measure_cmd.py"}
    assert report["assembly"]["files"] == {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in delivered.iterdir()}
    owners = report["assembly"]["owners"]
    assert {name: row["owner"] for name, row in owners.items()} == {
        "measure": "measure_logic.py::measure", "measure.width": "width_logic.py::width",
    }
    assert all(row["source_sha256"] == report["assembly"]["files"][row["owner"].split("::")[0]] for row in owners.values())
    assert "100" not in (delivered / "width_logic.py").read_text()
    assert report["integration"]["code"] == "project:integration_checked"
    assert report["integration"]["intent"]["exit"] == 0
    assert report["integration"]["command"] == {"exit": 9, "stdout": "", "stderr": "bad argument\n"}
    examples = report["integration"]["examples"]
    observations = report["integration"]["observations"]
    assert examples["code"] == "project:examples_ready" and observations
    assert [row["case"] for row in observations] == examples["cases"]
    for row in observations:
        case = row["case"]
        assert case["kind"] == "returns" and case["value"] == len(case["argument"]) + 1
        assert row["passed"] and row["api"]["exit"] == 0 and row["api"]["stderr"] == ""
        assert json.loads(row["api"]["stdout"]) == {"kind": "returns", "value": case["value"], "type": "int",
                                                   "annotation_matches": True}
        assert row["command"] == {"exit": 0, "stdout": str(case["value"]) + "\n", "stderr": ""}
    status, mismatch = invoke("--taste", "--resume")
    assert status == 2 and mismatch["code"] == "project:checkpoint_basis_changed"
    status, restored = invoke("--taste", "--source-expressions", "--resume")
    assert status == 0 and restored == {**first, "restored": True}
    assert len(requests) == 6 and len(line_calls) == 1
    design = root / "design_01"
    paths = (design / "report.json", design / "assembly.json", root / "project.json")
    before = [path.read_bytes() for path in paths]
    try:
        owners["measure"]["owner"] = "measure_cmd.py::measure"
        paths[0].write_text(json.dumps(report))
        paths[1].write_text(json.dumps(report["assembly"]))
        state = json.loads(before[2])
        state["sealed"][1]["files"] = module_project._inventory(design)
        paths[2].write_text(json.dumps(state))
        status, refused = invoke("--taste", "--source-expressions", "--resume")
        assert status == 2 and refused["code"] == "project:delivery_owner_changed"
    finally:
        for path, content in zip(paths, before, strict=True):
            path.write_bytes(content)
    (delivered / "measure_logic.py").write_text("changed after completion\n")
    status, refusal = invoke("--taste", "--source-expressions", "--resume")
    assert status == 2 and refusal["code"] == "project:checkpoint_evidence_changed"
    assert len(requests) == 6 and len(line_calls) == 1


@pytest.fixture
def diagnostic_parent(world, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Diagnostic revision requires Detective's sandbox")
    _, root, responses, requests, invoke = world
    calls = scripted_selection(monkeypatch)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    status, parent = invoke("--taste", "--source-expressions", budget=0)
    assert status == 0 and parent["code"] == "project:checked", parent
    assert len(requests) == 4 and len(calls) == 1 and not responses
    return root, Path(parent["delivery"]), requests, calls


def _project_bytes(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_installed_diagnostic_revision_preserves_checked_delivery(diagnostic_parent, tmp_path):
    root, old, requests, calls = diagnostic_parent
    before = _project_bytes(root)
    change, out = tmp_path / "change.json", tmp_path / "revision"
    authored = '{"error_text": "entrée \\"incorrecte\\"", "error_exit": 19}\n'.encode("utf-8")
    change.write_bytes(authored)
    cmd = Path(sys.executable).parent / "uroboros"
    run = subprocess.run([str(cmd), "project", str(root), "--revise-diagnostic", str(change), "--out", str(out)],
                         capture_output=True, text=True, check=False)
    summary = json.loads(run.stdout)
    assert run.returncode == 0 and summary == {"outcome": "done", "code": "project:diagnostic_revised",
                                               "revision": str(out / "revision.json"), "delivery": str(out / "delivery")}, summary
    assert not (out / "project.json").exists()
    revision = json.loads((out / "revision.json").read_bytes())
    assert revision["parent"]["checkpoint_sha256"] == hashlib.sha256(before[Path("project.json")]).hexdigest()
    assert revision["parent"]["summary"]["cli"]["error_text"] == "bad argument"
    assert revision["parent"]["basis"]["options"]["source_expressions"] is True
    assert revision["parent"]["selected"]["directory"].endswith("/taste")
    assert revision["change"]["sha256"] == hashlib.sha256(authored).hexdigest()
    assert (out / "diagnostic.json").read_bytes() == authored
    delivered = Path(summary["delivery"])
    assert set(path.name for path in old.iterdir()) == set(revision["delivery_files"])
    assert revision["delivery_files"] == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in delivered.iterdir()}
    for name in ("measure_logic.py", "width_logic.py"):
        assert (delivered / name).read_bytes() == (old / name).read_bytes()
    checks = revision["checks"]
    assert checks["preservation"]["guard_only"] is True
    parent = checks["parent_integration"]
    checked = checks["integration"]
    assert parent["command"] == {"exit": 9, "stdout": "", "stderr": "bad argument\n"}
    assert checked["command"] == {"exit": 19, "stdout": "", "stderr": 'entrée "incorrecte"\n'}
    assert checked["intent"]["exit"] == 0 and checked["observations"] == parent["observations"]
    assert checks["preservation"]["public_observations"] is True
    command = detective.sandboxed([sys.executable, "-B", "-X", "utf8", "-m", "measure_cmd"], delivered)
    assert command[0] == detective.SANDBOX_EXEC
    observed = subprocess.run(command, cwd=delivered, capture_output=True, timeout=45, check=False)
    assert (observed.returncode, observed.stdout, observed.stderr) == (19, b"", 'entrée "incorrecte"\n'.encode())
    assert _project_bytes(root) == before
    assert len(requests) == 4 and len(calls) == 1


@pytest.mark.parametrize(("raw", "code"), [
    (None, "change_missing"),
    (b'{"function":"other"}', "change_invalid"),
    (b'{"error_exit":true}', "change_invalid"),
    (b'{"error_exit":9.0}', "change_invalid"),
    (b'{"error_exit":126}', "change_invalid"),
    (b'{"error_exit":1,"error_exit":2}', "change_invalid"),
    (b'{"error_text":"a\\nb"}', "change_invalid"),
    (b'{"error_text":"\\ud800"}', "change_invalid"),
    (b'{"error_text":""}', "change_invalid"),
    (json.dumps({"error_text": "x" * 501}).encode(), "change_invalid"),
])
def test_diagnostic_patch_refuses_non_authority(raw, code, tmp_path, capsys):
    change, out = tmp_path / "change.json", tmp_path / "revision"
    if raw is not None:
        change.write_bytes(raw)
    assert contract.main(["project", str(tmp_path / "unused"), "--out", str(out),
                          "--revise-diagnostic", str(change)]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result == {"outcome": "refused", "code": "project:diagnostic_" + code}
    assert not out.exists()


def test_diagnostic_refuses_unchanged_stale_and_unsafe_output(diagnostic_parent, tmp_path, capsys):
    root, old, requests, calls = diagnostic_parent
    change = tmp_path / "change.json"
    before = _project_bytes(root)

    def invoke(out, *opts):
        status = contract.main(["project", str(root), "--out", str(out), "--revise-diagnostic", str(change), *opts])
        return status, json.loads(capsys.readouterr().out)

    change.write_text('{"error_text":"bad argument"}')
    status, result = invoke(tmp_path / "unchanged")
    assert status == 2 and result["code"] == "project:diagnostic_change_unchanged"
    change.write_text('{"error_exit": 7}')
    for opts in (("--resume",), ("--from-brief",), ("--target", str(root)), ("--semantic-contract", str(change))):
        status, result = invoke(tmp_path / "conflict", *opts)
        assert status == 2 and result["code"] == "project:diagnostic_options"
    status, result = invoke(root / "unsafe")
    assert status == 2 and result["code"] == "project:diagnostic_out_unsafe"
    assert _project_bytes(root) == before and not (root / "unsafe.invocations").exists()
    (old / "measure_logic.py").write_text("# modified after completion\n")
    status, result = invoke(tmp_path / "stale")
    assert status == 2 and result["code"] == "project:diagnostic_parent_stale"
    assert not (tmp_path / "stale" / "delivery").exists()
    assert len(requests) == 4 and len(calls) == 1


def test_diagnostic_fresh_old_check_rejects_a_resealed_public_receipt(diagnostic_parent, tmp_path, capsys):
    root, old, _, _ = diagnostic_parent
    design = old.parent
    report = read_report(root, 0)
    report["integration"]["command"]["exit"] = 10
    _write(design / "integration.json", report["integration"])
    _write(design / "report.json", report)
    checkpoint = root / "project.json"
    state = json.loads(checkpoint.read_bytes())
    state["sealed"][0]["files"] = module_project._inventory(design)
    _write(checkpoint, state)
    change, out = tmp_path / "change.json", tmp_path / "revision"
    change.write_text('{"error_exit": 7}')
    assert contract.main(["project", str(root), "--revise-diagnostic", str(change), "--out", str(out)]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["code"] == "project:diagnostic_parent_stale" and "delivery" not in result
    checks = json.loads((out / "revision.json").read_bytes())["checks"]
    assert checks["parent_integration"]["command"]["exit"] == 9 and "assembly" not in checks
    assert not (out / "delivery").exists()


def test_diagnostic_rechecks_earlier_public_contract_after_a_layout_replan(world, monkeypatch, tmp_path, capsys):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Diagnostic revision requires Detective's sandbox")
    _, root, responses, requests, invoke = world
    calls = scripted_selection(monkeypatch, decompose_first=True)
    revised = proposal()
    revised["helpers"][0]["implementation_module"] = "different_width"
    responses.extend([proposal(), AGREE, AGREE, AGREE, revised, AGREE, AGREE, AGREE])
    status, parent = invoke("--learning-budget", "0")
    assert status == 0, parent
    report = read_report(root, 1)
    assert report["parent"]["design"] == "design_00"
    change, out = tmp_path / "change.json", tmp_path / "revision"
    change.write_text('{"error_exit": 7}')
    assert contract.main(["project", str(root), "--revise-diagnostic", str(change), "--out", str(out)]) == 0
    assert json.loads(capsys.readouterr().out)["code"] == "project:diagnostic_revised"
    receipt = json.loads((out / "revision.json").read_bytes())
    assert receipt["parent"]["prior_public_contract"] == report["parent"]
    old, new = (receipt["checks"][key] for key in ("parent_integration", "integration"))
    assert new["parent_intent"]["exit"] == 0
    assert new["parent_observations"] == old["parent_observations"] and new["parent_observations"]
    assert new["command"] == {"exit": 7, "stdout": "", "stderr": "bad argument\n"}
    assert len(requests) == 8 and len(calls) == 2 and not responses


@pytest.mark.parametrize("unobserved", [False, True])
def test_diagnostic_failed_check_retains_evidence_without_delivery(diagnostic_parent, tmp_path, capsys, monkeypatch,
                                                                  unobserved):
    from uroboros.harness import module_layout

    root, _, _, _ = diagnostic_parent
    change, out = tmp_path / "change.json", tmp_path / "revision"
    change.write_text('{"error_exit": 7}')
    if unobserved:
        monkeypatch.setattr(detective, "sandbox_state", lambda: "unavailable")
    else:
        render = module_layout._main_guard

        def wrong_guard(cli):
            return render(cli).replace("raise SystemExit(7)", "raise SystemExit(8)")

        monkeypatch.setattr(module_layout, "_main_guard", wrong_guard)
    status = contract.main(["project", str(root), "--revise-diagnostic", str(change), "--out", str(out)])
    result = json.loads(capsys.readouterr().out)
    receipt = json.loads((out / "revision.json").read_bytes())
    assert "delivery" not in result and not (out / "delivery").exists()
    if unobserved:
        assert status == 1 and result["outcome"] == "unobserved"
        assert result["code"] == "project:diagnostic_unobserved"
        assert receipt["checks"]["parent_integration"]["code"] == "project:sandbox_unavailable"
    else:
        assert status == 2 and result["outcome"] == "refused"
        assert result["code"] == "project:diagnostic_checks_failed"
        assert receipt["checks"]["parent_integration"]["command"]["exit"] == 9
        assert receipt["checks"]["integration"]["command"]["exit"] == 8


def test_module_cycle_then_exact_repeat_spends_one_new_proposal_only(world, monkeypatch):
    _, root, responses, requests, invoke = world
    line_calls = scripted_selection(monkeypatch)
    cycle = proposal(cli_module="width_logic")
    responses.extend([cycle, AGREE, cycle])
    status, first = invoke()
    assert status == 1 and first["code"] == "project:repeated_translation"
    assert read_report(root, 0)["code"] == "layout:module_cycle"
    assert len(read_report(root, 1)["translation"]["calls"]) == 1
    assert not line_calls and len(requests) == 3
    status, restored = invoke("--resume")
    assert status == 1 and restored == {**first, "restored": True}
    assert not line_calls and len(requests) == 3


@pytest.mark.parametrize("change", ["behavior", "behavior_without_questions", "interface", "return_type"])
def test_reviewed_replan_preserves_first_confirmed_public_contract(world, monkeypatch, change):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Parent obligations require Detective's sandbox")
    _, root, responses, requests, invoke = world
    revised = proposal()
    expression = "width(text) + 1"
    if change in ("behavior", "behavior_without_questions"):
        revised = proposal(measure="Return width(text) plus 2.")
        expression = "width(text) + 2"
    elif change == "return_type":
        revised = proposal(measure="Return width(text).", width="Return text.")
        revised["public"]["return_type"] = "str"
    else:
        revised["command"]["error_exit"] = 8
    line_calls = scripted_selection(monkeypatch, measure_expression=expression, decompose_first=True)
    responses.extend([proposal(), AGREE, AGREE, AGREE, revised, AGREE, AGREE, AGREE])
    if change == "behavior":
        responses.append(source_choice(BRIEF, "Return that count plus one with measure."))
    options = ("--taste", "--learning-budget", "0" if change == "behavior_without_questions" else "2")
    status, receipt = invoke(*options)
    initial = read_report(root, 0)
    assert initial["translation"]["code"] == "project:ready"
    assert initial["revisable"] and initial["code"] == "design:budget"
    assert initial["unit"]["decisions"][-1]["action"] == "propose"
    approved = json.loads((root / "design_00" / "contract.json").read_text())
    assert premises.state(approved, "measure") == "known"
    later = read_report(root, 1)
    assert later["translation"]["calls"][1]["value"]["decision"] == "confirm"
    original_hash = hashlib.sha256((root / "design_00" / "contract.json").read_bytes()).hexdigest()
    assert later["parent"]["contract_sha256"] == original_hash
    if change == "behavior":
        assert len(line_calls) == 1
        assert receipt["code"] == later["design_learning"]["code"] == "project:design_contradicts_parent"
        assert not any(key in later for key in ("unit", "assembly", "integration"))
    elif change == "behavior_without_questions":
        assert len(line_calls) == 2
        assert later["unit"]["outcome"] == "done" and later["assembly"]["outcome"] == "written"
        assert receipt["code"] == "project:source_dispute_open", receipt
        checked = later["integration"]
        assert checked["intent"]["exit"] == 0
        if checked["code"] == "project:parent_intent_failed":
            assert checked["parent_intent"]["exit"] == 1 and "AssertionError" in checked["parent_intent"]["stdout"]
        else:
            assert checked["parent_intent"]["exit"] == 0 and any(not case["passed"] for case in checked["parent_observations"])
    else:
        assert receipt["code"] == "project:parent_interface_changed", receipt
        assert len(line_calls) == 1
    assert status == 1 and receipt["outcome"] == "unresolved" and "delivery" not in receipt
    counts = len(requests), len(line_calls)
    status, restored = invoke(*options, "--resume")
    assert status == 1 and restored == {**receipt, "restored": True}
    assert (len(requests), len(line_calls)) == counts


@pytest.mark.parametrize("choice", ["candidate", "open"])
def test_conflicting_derived_parent_defers_to_scoped_source_review(world, monkeypatch, choice):
    _, root, responses, requests, invoke = world
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Parent definitions require Detective's sandbox")
    scripted_selection(monkeypatch, decompose_first=True)
    responses.extend([proposal(measure="Return width(text) plus 2."), AGREE, AGREE, AGREE,
                      proposal(), AGREE, AGREE, AGREE])
    responses.append(source_choice(BRIEF, "Return that count plus one with measure.", choice="candidate", replaces="r1")
                     if choice == "candidate" else {"choice": "open", "reason": "Scoped authority withdrawn."})
    status, result = invoke("--learning-budget", "1", budget=1)
    report = read_report(root, 1)
    assert report["design_learning"]["witness"]["call"] == "measure('')"
    assert "semantic_epoch" not in report and "design_memory" not in report
    prompt = json.loads(requests[-1]["messages"][0]["content"])
    assert prompt["protocol"] == "project_source_dispute/1" and "observations" not in prompt
    if choice == "candidate":
        assert status == 0 and result["code"] == "project:checked", result
        assert report["integration"]["parent_obligations"]["retired"] == ["r1"]
    else:
        assert status == 1 and result["code"] == "project:source_dispute_open", result
        assert "assembly" not in report
    assert invoke("--resume", "--learning-budget", "1", budget=1) == (status, {**result, "restored": True})
    assert len(requests) == 9


@pytest.mark.parametrize("latest", ["parent", "open"])
def test_source_supersession_governs_next_design_and_v3_record(world, monkeypatch, latest):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Definition comparisons require Detective's sandbox")
    source, root, responses, requests, invoke = world
    line_calls = []

    def defer(candidate, out, *_args, **_options):
        line_calls.append(candidate)
        assert len(line_calls) <= 2, "The third design should stop before writing"
        result = _line_result(candidate, out, "escalated")
        result["escalated"] = [{"function": "measure", "why": "decompose"}]
        _write(out / "line.json", result)
        return result

    monkeypatch.setattr(line, "execute_line", defer)
    citation = "Return that count plus one with measure."
    replacement = source_choice(BRIEF, citation, choice="candidate", replaces="r1")
    if latest == "parent":
        final_review = source_choice(BRIEF, citation)
    else:
        final_review = {"choice": "open", "reason": "The source reviewer leaves the point unresolved."}
    responses.extend([
        proposal(measure="Return width(text) plus 2."), AGREE, AGREE, AGREE,
        proposal(), AGREE, AGREE, AGREE, replacement,
        proposal(measure="Return width(text) plus 3."), AGREE, AGREE, AGREE, final_review,
    ])
    options = ("--learning-budget", "2")
    status, result = invoke(*options, budget=2)
    assert status == 1
    second, third = read_report(root, 1), read_report(root, 2)
    supersession = second["source_dispute"]["authority"]
    assert supersession["choice"] == "candidate"
    assert (second["code"], second["revisable"]) == ("design:budget", True)
    assert "design_memory" not in second
    assert third["parent"]["design"] == "design_01"
    assert third["source_dispute"]["authority"]["parent"] == supersession["candidate"]
    assert third["source_dispute"]["authority"]["choice"] == latest
    assert result["code"] == (
        "project:design_contradicts_parent" if latest == "parent" else "project:source_dispute_open"
    )
    assert invoke(*options, "--resume", budget=2) == (status, {**result, "restored": True})
    assert not responses and len(requests) == 14 and len(line_calls) == 2

    raw = root.parent / "raw"
    raw.mkdir()
    shutil.copytree(root, raw / "project")
    shutil.copy2(source, raw / "brief.txt")
    _write(raw / "provenance.json", {"argv": [
        "uroboros", "--model", MODEL, "project", str(source), "--from-brief",
        "--out", str(root), "--design-budget", "2", *options,
    ]})
    case = root.parent / "case.json"
    _write(case, {"project_id": "test", "family_id": "project-source", "run_id": "supersession",
                  "split": "development", "mode": "scripted", "entrypoint": "project",
                  "inputs": ["brief.txt"], "execution_roots": ["project"], "provenance": "provenance.json"})
    bundle = root.parent / "bundle"
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    assert record["format"] == record_run.FORMAT
    channels = record["trajectory"]["channels"]
    for index, review in ((1, replacement), (2, final_review)):
        report = read_report(root, index)
        scope = f"project/design_{index:02d}"
        ordinal = len(report["translation"]["calls"])
        event = f"{scope}:design_call:{ordinal}"
        question = session_arc.question(bundle, record, event)
        [wire] = question["requests"]
        prompt = json.loads(wire["messages"][0]["content"])
        assert prompt["protocol"] == "project_source_dispute/1"
        assert review["reason"] not in json.dumps(question)
        assert "source_dispute" not in question and "design_learning" not in question
        answer = session_arc.outcome(bundle, record, event)
        assert answer["answers"]["value"][0]["value"] == review
        outcome = session_arc.outcome(bundle, record, f"project:project_design:{index}")
        assert outcome["answers"]["source_dispute"][0]["value"] == report["source_dispute"]
        assert {"artifact": f"{scope}/source-dispute.json"} in channels["contract"]
        assert {"artifact": f"{scope}/design-learning.json"} in channels["inquiry"]
    assert [ref for ref in channels["retained_learning"] if ref["artifact"].endswith("design-learning-memory.json")] == (
        [{"artifact": "project/design_02/design-learning-memory.json"}] if latest == "parent" else []
    )


def test_source_question_restores_with_unchanged_organization(world):
    source, root, responses, requests, invoke = world
    source.write_text("Expose measure(text: str) -> int from the importable module measure_cmd. "
                      "The invalid-input exit status is undecided between 8 and 2.")
    organization = root.parent / "organization.json"
    organization.write_text(json.dumps({"module_count": 2, "owners": {"measure": "measure_logic"}}))
    status, first = invoke("--organization", str(organization))
    assert status == 1 and first["code"] == "project:source_intent_open"
    assert invoke("--resume") == (1, {**first, "restored": True})
    assert not requests and not responses


def test_checked_line_receipt_cannot_override_failed_module_integration(world, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Selected-module integration requires Detective's sandbox")
    _, root, responses, requests, invoke = world
    calls = scripted_selection(monkeypatch, selected_expression="len(text) + 1")
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    status, first = invoke("--taste", budget=0)
    assert status == 1 and first["code"] == "project:integration_intent_failed", first
    report = read_report(root, 0)
    assert report["unit"]["outcome"] == "done" and report["assembly"]["outcome"] == "written"
    assert report["integration"]["intent"]["exit"] == 1 and "delivery" not in first
    status, restored = invoke("--taste", "--resume", budget=0)
    assert status == 1 and restored == {**first, "restored": True}
    assert len(calls) == 1 and len(requests) == 4


def test_abstention_and_basis_changes_consume_no_new_calls(world):
    source, root, responses, requests, invoke = world
    responses.append(ABSTAIN)
    status, first = invoke()
    assert status == 1 and first["code"] == "project:translation_abstained"
    assert not (root / "design_01").exists()
    status, restored = invoke("--resume")
    assert status == 1 and restored == {**first, "restored": True}
    for opts in (("--taste",), ("--inquiry-budget", "0")):
        status, changed = invoke("--resume", *opts)
        assert status == 2 and changed["code"] == "project:checkpoint_basis_changed"
    source.write_text(BRIEF + " New request.")
    status, changed = invoke("--resume")
    assert status == 2 and changed["code"] == "project:checkpoint_basis_changed"
    source.write_text(BRIEF)
    (root / "design_00" / "report.json").write_text("{}")
    status, changed = invoke("--resume")
    assert status == 2 and changed["code"] == "project:checkpoint_evidence_changed"
    assert len(requests) == 1 and not responses


def test_review_dissent_reaches_next_translation_as_the_recorded_distinction(world):
    _, root, responses, requests, invoke = world
    counterexample = "A direct measure('abc') call should return 4. This proposal instead permits 3."
    objection = {"surface": "python_call", "brief_quote": "Return that count plus one with measure.",
                 "witness": {"function": "measure", "argument": "abc", "proposal_quote": "Return width(text)."},
                 "expected": "4", "discrepancy": "3"}
    responses.extend([proposal(measure="Return width(text)."),
                      {"decision": "dissent", "reason": counterexample, "objection": objection}, ABSTAIN])
    status, receipt = invoke()
    assert status == 1 and receipt["code"] == "project:translation_abstained" and len(requests) == 3
    first = read_report(root, 0)
    assert first["code"] == "build:project_translation_review:dissent" and (root / "design_00" / "calls.json").is_file()
    next_request = json.loads(requests[2]["messages"][0]["content"])
    [previous] = next_request["previous_attempts"]
    assert previous["residuals"] == first["translation"]["residuals"]
    assert previous["residuals"][0]["detail"] == counterexample
    assert previous["residuals"][0]["objection"] == objection
    assert previous["identity"] == first["translation"]["identity"]


def test_rehashed_success_without_selection_or_integration_is_inconsistent(world):
    """Digest equality alone cannot supply the missing construction evidence."""
    _, root, responses, requests, invoke = world
    responses.append(ABSTAIN)
    assert invoke(budget=0)[0] == 1
    report = read_report(root, 0)
    report.update(outcome="done", code="project:checked", delivery="delivery")
    changed = _write(root / "design_00" / "report.json", report)
    checkpoint = root / "project.json"
    state = json.loads(checkpoint.read_text())
    state["sealed"][0]["files"]["report.json"] = hashlib.sha256(changed.read_bytes()).hexdigest()
    _write(checkpoint, state)
    status, receipt = invoke("--resume", budget=0)
    assert status == 2 and receipt["outcome"] == "refused" and "delivery" not in receipt, receipt
    assert len(requests) == 1


def test_installed_project_entry_refuses_an_empty_original_brief(tmp_path):
    source = tmp_path / "empty.txt"
    source.write_text(" \n")
    out = tmp_path / "unopened"
    executable = Path(sys.executable).parent / "uroboros"
    run = subprocess.run([str(executable), "--model", MODEL, "project", "--from-brief",
                          str(source), "--out", str(out)], capture_output=True, text=True, check=False)
    assert run.returncode == 2 and json.loads(run.stdout)["code"] == "project:brief"
    assert not out.exists()


@pytest.mark.parametrize("budget", [0, 1])
def test_interrupted_proposal_spends_its_slot_and_preserves_partial_evidence(world, budget):
    _, root, responses, requests, invoke = world
    responses.append(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        invoke(budget=budget)
    state = json.loads((root / "project.json").read_text())
    assert state["running"] == "design_00" and not state["sealed"]
    marker = root / "design_00" / "partial.txt"
    marker.write_text("partial, never admitted")
    if budget:
        responses.append(ABSTAIN)
    status, result = invoke("--resume", budget=budget)
    assert status == 1 and result["code"] == ("project:translation_abstained" if budget else "project:interrupted")
    assert read_report(root, 0)["code"] == "project:interrupted"
    assert marker.read_text() == "partial, never admitted"
    assert len(requests) == 1 + budget and not responses
    status, final = invoke("--resume", budget=budget)
    assert status == 1 and final == {**result, "restored": True}
    assert len(requests) == 1 + budget


@pytest.mark.parametrize(("options", "exposed", "post_taste"), [
    (("--taste", "--project-guidance", "off"), False, True),
    (("--taste", "--project-guidance", "on"), True, True),
    (("--project-guidance", "on"), True, False),
    (("--taste",), True, True),
])
def test_project_guidance_is_independent_of_child_taste(world, monkeypatch, options, exposed, post_taste):
    from uroboros.harness import project

    _, root, responses, requests, invoke = world
    children = []

    run_child = project.run

    def observe_child(*args, **kwargs):
        children.append(kwargs)
        return run_child(*args, **kwargs)

    def stop(source, out, *_args, **_kwargs):
        return _line_result(source, out, "escalated", why="second_machine_fault")

    monkeypatch.setattr(project, "run", observe_child)
    monkeypatch.setattr(line, "execute_line", stop)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    _, first = invoke(*options, budget=0)
    assert first["code"] == "design:unresolved"
    assert ["design_guidance" in json.loads(request["messages"][0]["content"]) for request in requests] == [
        exposed, False, False, False,
    ]
    assert [child["taste"] for child in children] == [post_taste]
    basis = json.loads((root / "project.json").read_bytes())["basis"]
    assert basis["project_guidance"] is exposed and basis["options"]["taste"] is post_taste
    assert invoke(*options, "--resume", budget=0)[1]["restored"]
    changed = (("--taste",) if post_taste else ()) + ("--project-guidance", "off" if exposed else "on")
    assert invoke(*changed, "--resume", budget=0)[1]["code"] == "project:checkpoint_basis_changed"
    assert len(children) == 1 and not responses


def test_contract_input_refuses_project_guidance_without_creating_a_checkpoint(tmp_path):
    executable = Path(sys.executable).parent / "uroboros"
    out = tmp_path / "unopened"
    run = subprocess.run([str(executable), "project", "unused.json", "--out", str(out), "--project-guidance", "on"],
                         capture_output=True, text=True, check=False)
    assert run.returncode == 2 and json.loads(run.stdout)["code"] == "project:guidance_requires_brief"
    assert not out.exists()


@pytest.mark.parametrize(("budget", "initially_refused"), [(0, False), (1, False), (1, True), (2, True)])
def test_project_cli_controls_design_inquiry_and_restores_its_observations(world, budget, initially_refused):
    from tests.test_project_behavior_repair import BRIEF as repair_brief
    from tests.test_project_behavior_repair import HELPER, LEGACY

    source, root, responses, requests, invoke = world
    source.write_text(repair_brief)
    responses.extend([LEGACY, AGREE, HELPER])
    valid = {"outcome": "experiment", "definition": "def total(label: str) -> int:\n    return len(label)", "calls": ["total('abc')"]}
    if initially_refused:
        responses.append({**valid, "definition": "def total(label: str) -> int:\n    return len(label.upper())"})
    if budget and (not initially_refused or budget == 2):
        responses.append(valid)
    responses.append({"outcome": "abstain", "reason": "The remaining behavior is unsettled."})
    options = ["--inquiry-budget", str(budget)]
    _, first = invoke(*options)
    assert first["code"] == "project:behavior_revision_abstained" and not responses
    report = json.loads((root / "design_01/report.json").read_bytes())
    receipt = report["translation"]["behavior_revision"]
    assert receipt["inquiry_budget"] == budget
    records = receipt.get("inquiries", [])
    if initially_refused:
        assert records[0]["observations"][0]["observation"] == {"status": "refused", "code": "inquiry:call_not_allowed"}
    if budget == 2:
        assert len(records) == 2 and records[1]["revision_of"] == records[0]["origin"]
        assert receipt["refusal_revision"]["origin"] == records[0]["origin"]
    else:
        assert len(records) == budget and "refusal_revision" not in receipt
    if budget and (not initially_refused or budget == 2):
        assert records[-1]["observations"][0]["observation"] == {"status": "returned", "value": {"type": "int", "value": "3"}}
    if not budget:
        assert "inquiries" not in receipt and "python_experiment" not in json.loads(requests[-1]["messages"][0]["content"])
    used = len(requests)
    assert invoke(*options, "--resume")[1]["restored"] and len(requests) == used


def test_project_cli_brings_an_actual_objection_back_to_the_model(world):
    from tests.test_project_behavior_repair import BRIEF as repair_brief
    from tests.test_project_behavior_repair import HELPER, LEGACY

    source, root, responses, requests, invoke = world
    source.write_text(repair_brief)
    objection = {"outcome": "abstain", "reason": "The obligation seems undecided."}
    responses.extend([LEGACY, AGREE, HELPER, objection, {"outcome": "uphold", "reason": "Intent remains open."}])
    _, first = invoke("--inquiry-budget", "1")
    assert first["code"] == "project:behavior_revision_abstained" and not responses
    calls = json.loads((root / "design_01/calls.json").read_bytes())
    initial, review = calls[-2:]
    question = json.loads(requests[-1]["messages"][0]["content"])
    assert review["operation"] == "project_behavior_objection" and initial["value"] == objection
    assert question["objection"]["origin"] == initial["identity"] and question["objection"]["selection"] == objection
    assert question["roles"]["target_role"] == "public_callable"
    used = len(requests)
    assert invoke("--inquiry-budget", "1", "--resume")[1]["restored"] and len(requests) == used


def test_prose_project_facts_reach_real_wire_and_selected_assembly(world, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Selected-module integration requires Detective's sandbox")
    source, root, responses, requests, invoke = world
    original = (
        BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd. "
        "Use exactly two flat Python modules. The module measure_cmd owns measure and the command. "
        "A second module named width_logic owns the reusable string measurement, "
        "and measure_cmd must import width_logic and use it. "
        "The module width_logic must not import measure_cmd or any other project module. "
        'On invalid input or wrong arity, the command prints nothing to standard output, '
        'writes exactly "bad argument" followed by a newline to standard error, and exits 9.'
    )
    source.write_text(original)
    choice = proposal()
    choice["public"]["implementation_module"] = "measure_cmd"
    responses.extend([choice, AGREE, AGREE, AGREE])
    scripted_selection(monkeypatch)

    status, result = invoke(budget=0)
    assert status == 0 and result["code"] == "project:checked", result
    report = read_report(root, 0)
    facts = report["translation"]["source_reading"]
    assert facts["organization"]["owners"] == {"measure": "measure_cmd"}
    assert facts["organization"]["requires_edges"] == [["measure_cmd", "width_logic"]]
    assert facts["forbids_project_imports"] == ["width_logic"]
    for item in [*facts["facts"], *facts["residuals"]]:
        span = item["source"]
        assert original[span["start"]:span["end"]] == span["text"]
    assert any(item["source"]["text"] == "the reusable string measurement" for item in facts["residuals"])
    assert set(report["assembly"]["edges"]["measure_cmd"]) == {"width_logic"}
    assert report["assembly"]["edges"]["width_logic"] == []
    assert report["integration"]["command"] == {"exit": 9, "stdout": "", "stderr": "bad argument\n"}
    form = requests[0]["format"]["properties"]["answer"]["anyOf"][0]["properties"]
    assert form["public"]["properties"]["implementation_module"] == {"enum": ["measure_cmd"]}
    assert form["command"]["properties"]["error_exit"] == {"enum": [9]}
    review = json.loads(requests[1]["messages"][0]["content"])
    assert review["source_reading"] == facts and review["original"] == original
    restored_status, restored = invoke("--resume", budget=0)
    assert restored_status == 0 and restored["restored"] and len(requests) == 4


@pytest.mark.parametrize("case", ["legacy", "legacy_scope_mismatch", "legacy_conflict", "stored_reading_mismatch"])
def test_same_format_checkpoint_rechecks_source_scope_with_legacy_reading(world, monkeypatch, case):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Selected-module integration requires Detective's sandbox")
    source, root, responses, requests, invoke = world
    original = BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd."
    source.write_text(original)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    scripted_selection(monkeypatch)
    status, result = invoke(budget=0)
    assert status == 0 and result["code"] == "project:checked"

    folder = root / "design_00"
    report_path, state_path = folder / "report.json", root / "project.json"
    report, state = read_report(root, 0), json.loads(state_path.read_bytes())
    if case == "stored_reading_mismatch":
        report["translation"]["source_reading"]["facts"] = []
        report["translation"]["source_reading"]["source_sha256"] = "0" * 64
    else:
        report["translation"].pop("source_reading")
        report["translation"]["confirmation_basis"].pop("source", None)
    if case in {"legacy_scope_mismatch", "legacy_conflict"}:
        original += " Use exactly two flat Python modules."
        if case == "legacy_conflict":
            original += " Use exactly three flat Python modules."
        for path in (source, root / "brief.txt"):
            path.write_text(original)
        state["basis"]["source"] = hashlib.sha256(original.encode()).hexdigest()
    _write(report_path, report)
    state["sealed"][0]["files"]["report.json"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    _write(state_path, state)

    status, result = invoke("--resume", budget=0)
    assert len(requests) == 4
    if case == "legacy":
        assert status == 0 and result["restored"] and result["code"] == "project:checked"
    else:
        expected = "project:source_reading_changed" if case == "stored_reading_mismatch" else "project:source_scope_changed"
        assert status != 0 and result["code"] == expected, result

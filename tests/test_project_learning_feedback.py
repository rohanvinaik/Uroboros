"""Project design evidence moves from a measured family to the next actual request."""

import copy
import hashlib
import json

import pytest

from tests.test_build import AGREE
from tests.test_module_project import (  # noqa: F401 — shared CLI fixture
    BRIEF,
    proposal,
    read_report,
    scripted_selection,
    source_choice,
    world,
)
from tests.test_project import _line_result, _write
from uroboros.harness import detective, learning, line, project_design_learning


@pytest.fixture(autouse=True)
def sandbox():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Project design questions require Detective containment")


def replies(responses, *choices):
    for choice in choices:
        responses.extend([choice, AGREE, AGREE, AGREE])


def relocated(module, *, width="Return the length of text."):
    choice = proposal(width=width)
    choice["helpers"][0]["implementation_module"] = module
    return choice


def test_helper_only_bad_revision_rechecks_public_caller_then_replans_and_restores(request, monkeypatch):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    parent = proposal()
    wrong = proposal(width="Return the length of text times 2.")
    replacement = relocated("new_width")
    line_calls = scripted_selection(monkeypatch, decompose_first=True)
    replies(responses, parent, wrong)
    responses.append(source_choice(BRIEF, "Count the characters in text with width."))
    replies(responses, replacement)
    status, delivered = invoke("--learning-budget", "1", budget=2)
    assert status == 0 and delivered["code"] == "project:checked", delivered
    rejected, tried = read_report(root, 1), read_report(root, 2)
    receipt = rejected["design_learning"]
    assert rejected["code"] == "project:design_contradicts_parent"
    assert receipt["callers"] == [
        {"function": "measure", "status": "impacted", "changed_dependencies": ["width"]},
        {"function": "width", "status": "changed", "changed_dependencies": []},
    ]
    [question] = receipt["questions"]
    observed = receipt["points"][question["point"]]
    assert observed["parent"]["status"] == observed["candidate"]["status"] == "observed"
    assert observed["parent"]["outcome"] != observed["candidate"]["outcome"]
    assert receipt["witness"]["candidate"] == observed["candidate"]["outcome"]
    assert receipt["witness"]["judgment"]["verdict"].startswith("contradicts:")
    next_prompt = json.loads(requests[9]["messages"][0]["content"])
    assert next_prompt["previous_attempts"][1]["residuals"] == rejected["residuals"]
    assert "retained_project_distinctions" not in next_prompt
    [point] = tried["design_learning"]["points"]
    assert point["origin"] == "retained" and point["status"] == "same_outcome"
    assert tried["integration"]["code"] == "project:integration_checked"
    assert len(requests) == 13 and len(line_calls) == 2
    status, restored = invoke("--resume", "--learning-budget", "1", budget=2)
    assert status == 0 and restored == {**delivered, "restored": True}
    assert len(requests) == 13 and len(line_calls) == 2


def test_historical_only_exclusion_is_exposed_on_real_translation_wire(request, monkeypatch):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    first = proposal()
    historical = proposal(width="Return the length of text times 2.")
    compatible = relocated("third_width")
    replacement = relocated("final_width")
    written = scripted_selection(monkeypatch)
    checked_line = line.execute_line
    routed, retained = [], []

    def checked_then_replan(source, out, *args, **options):
        routed.append(source)
        if len(routed) == 4:
            assert json.loads(options["learning_memory_file"].read_text())["rules"][0]["id"] == retained[0]
            return checked_line(source, out, *args, **options)
        result = _line_result(source, out, "escalated")
        result["escalated"] = [{"function": "measure", "why": "decompose"}]
        _write(out / "line.json", result)
        if len(routed) == 2:
            # The earlier hypothesis learns what its own confirmed reference
            # returns. The parent later resolves the same point independently.
            unit = json.loads(source.read_text())
            observation = project_design_learning._observe(unit, "measure", ["abc"])["abc"]
            evidence = learning.retain(learning.empty(), unit, "measure", {
                "id": "own-point", "call": "measure('abc')", "observed": observation["outcome"],
            })
            assert evidence["status"] == "retained" and evidence["judgment"]["verdict"] == "entailed"
            retained.append(evidence["rule"])
            _write(out / "learning-memory.json", evidence["memory"])
        return result

    monkeypatch.setattr(line, "execute_line", checked_then_replan)
    replies(responses, first, historical, compatible, replacement)
    status, delivered = invoke("--learning-budget", "0", budget=3)
    assert status == 0 and delivered["code"] == "project:checked", delivered
    older = read_report(root, 1)
    assert older["design_learning"]["code"] == "project:design_no_points"
    receipt = read_report(root, 2)["design_learning"]
    assert receipt["questions_used"] == 0
    assert receipt["family"]["after"] == ["candidate"]
    assert set(receipt["family"]["ruled_out"]) == {"design_01"}
    witness = receipt["family"]["ruled_out"]["design_01"]
    prompt = json.loads(requests[12]["messages"][0]["content"])
    feedback = prompt["retained_project_distinctions"]
    assert feedback["standing"] == "historical_checks"
    [relayed] = feedback["witnesses"]
    assert relayed["parent"] == receipt["parent"] and relayed["candidate"] == receipt["family"]["start"]["design_01"]
    assert relayed["retained_rule"] == retained[0] and relayed["call"] == witness["call"]
    assert relayed["judgment"] == witness["judgment"] and relayed["observed"] == witness["candidate"]
    assert relayed["parent_observation"]["outcome"] != relayed["observed"]
    assert "family" not in feedback and "points" not in feedback and "family" not in prompt["previous_attempts"][2]
    assert all("retained_project_distinctions" not in json.loads(call["messages"][0]["content"]) for call in requests[13:])
    assert read_report(root, 3)["integration"]["code"] == "project:integration_checked"
    assert len(requests) == 16 and len(routed) == 4 and len(written) == 1
    status, restored = invoke("--resume", "--learning-budget", "0", budget=3)
    assert status == 0 and restored == {**delivered, "restored": True}
    assert len(requests) == 16 and len(routed) == 4 and len(written) == 1

    parent_unit = json.loads((root / "design_00" / "contract.json").read_text())
    ledger_path = root / "design_01" / older["memory"]
    memory = json.loads(ledger_path.read_text())
    history = [{"design_learning": receipt}]
    assert project_design_learning.feedback(parent_unit, "measure", learning.empty(), history) is None
    assert project_design_learning.feedback(parent_unit, "measure", memory, history) == feedback
    changed = copy.deepcopy(receipt)
    changed["parent"] = "other"
    assert project_design_learning.feedback(parent_unit, "measure", memory, [{"design_learning": changed}]) is None
    changed = copy.deepcopy(receipt)
    changed["points"][0]["alternatives"]["design_01"]["status"] = "silent"
    assert project_design_learning.feedback(parent_unit, "measure", memory, [{"design_learning": changed}]) is None


def test_new_historical_distinction_reaches_child_and_later_translation(request, monkeypatch):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    historical = proposal(width="Return the length of text times 2.")
    written = scripted_selection(monkeypatch)
    finish = line.execute_line
    routed = []

    def replan_then_finish(source, out, *args, **options):
        memory = options["learning_memory_file"]
        routed.append(json.loads(memory.read_text()) if memory is not None else None)
        if len(routed) == 4:
            return finish(source, out, *args, **options)
        result = _line_result(source, out, "escalated")
        result["escalated"] = [{"function": "measure", "why": "decompose"}]
        _write(out / "line.json", result)
        return result

    observe = project_design_learning._observe
    injected = False

    def unavailable_once(unit, name, arguments):
        nonlocal injected
        width = project_design_learning._functions(unit)["width"][1]
        if not injected and "times 2" in width["doc"]["prose"] and arguments:
            injected = True
            return {arg: {"status": "teaching:timeout"} for arg in arguments}
        return observe(unit, name, arguments)

    monkeypatch.setattr(line, "execute_line", replan_then_finish)
    monkeypatch.setattr(project_design_learning, "_observe", unavailable_once)
    replies(responses, proposal(), historical, relocated("third_width"), relocated("final_width"))
    options = ("--learning-budget", "1")
    status, result = invoke(*options, budget=3)
    assert status == 0 and result["code"] == "project:checked", result
    prior, checked = (read_report(root, index) for index in (1, 2))
    assert prior["design_learning"]["questions_used"] == 0
    assert any(row["candidate"]["status"] == "teaching:timeout" for row in prior["design_learning"]["points"])
    assert set(checked["design_learning"]["family"]["ruled_out"]) == {"design_01"}
    rule = checked["design_learning"]["retained_rule"]
    assert rule
    assert routed[:2] == [None, None]
    assert routed[2] == routed[3]
    assert [row["id"] for row in routed[3]["rules"]] == [rule]
    feedback = json.loads(requests[12]["messages"][0]["content"])["retained_project_distinctions"]
    assert [(row["design"], row["retained_rule"]) for row in feedback["witnesses"]] == [("design_01", rule)]
    assert invoke(*options, "--resume", budget=3) == (0, {**result, "restored": True})
    assert len(requests) == 16 and len(routed) == 4 and len(written) == 1
    checkpoint = root / "project.json"
    state = json.loads(checkpoint.read_text())
    report_file = root / "design_02" / "report.json"
    report_source = report_file.read_bytes()
    missing_child = json.loads(report_source)
    del missing_child["unit"]
    _write(report_file, missing_child)
    state["sealed"][2]["files"]["report.json"] = hashlib.sha256(report_file.read_bytes()).hexdigest()
    _write(checkpoint, state)
    status, invalid = invoke(*options, "--resume", budget=3)
    assert status == 2 and invalid["code"] == "project:child_evidence_changed"
    report_file.write_bytes(report_source)
    state["sealed"][2]["files"]["report.json"] = hashlib.sha256(report_source).hexdigest()
    child_checkpoint = root / "design_02" / "unit/project.json"
    child = json.loads(child_checkpoint.read_text())
    child["basis"]["initial_learning"] = None
    _write(child_checkpoint, child)
    state["sealed"][2]["files"]["unit/project.json"] = hashlib.sha256(child_checkpoint.read_bytes()).hexdigest()
    _write(checkpoint, state)
    status, invalid = invoke(*options, "--resume", budget=3)
    assert status == 2 and invalid["code"] == "design:checkpoint_basis_changed"
    assert len(requests) == 16 and len(routed) == 4 and len(written) == 1


@pytest.mark.parametrize("surviving_ground", [False, True])
def test_source_supersession_rejudges_historical_exclusion(request, monkeypatch, surviving_ground):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    scripted_selection(monkeypatch)
    finish = line.execute_line
    routed = []

    def replan_then_finish(source, out, *args, **options):
        routed.append(source)
        if len(routed) == 3:
            return finish(source, out, *args, **options)
        result = _line_result(source, out, "escalated")
        result["escalated"] = [{"function": "measure", "why": "decompose"}]
        _write(out / "line.json", result)
        return result

    monkeypatch.setattr(line, "execute_line", replan_then_finish)
    original = proposal(measure="Return width(text) plus 2.")
    older = relocated("older_width", width="Return the length of text times 2." if surviving_ground
                      else "Return the length of text.")
    cite = "Return that count plus one with measure."
    replies(responses, original, older)
    responses.append(source_choice(BRIEF, cite))
    replies(responses, relocated("new_width"))
    responses.append(source_choice(BRIEF, cite, choice="candidate", replaces="r1"))
    replies(responses, relocated("final_width"))
    options = ("--learning-budget", "1")
    status, result = invoke(*options, budget=3)
    assert status == 0 and result["code"] == "project:checked", result

    prior, earlier, newest = (read_report(root, index) for index in (1, 2, 3))
    assert prior["code"] == "project:design_contradicts_parent"
    assert earlier["source_dispute"]["authority"]["choice"] == "candidate"
    family = newest["design_learning"]["family"]
    checked = family["revalidated"]["design_01"]
    [ground] = checked["grounds"]
    assert checked["authority"] == family["authority"] == earlier["design_learning"]["candidate"]
    assert ground["historical_authority"] == prior["design_learning"]["parent"]
    assert ground["witness"] == prior["design_learning"]["witness"]
    by_call = {row["call"]: row["judgment"]["verdict"] for row in ground["judgments"]}
    assert by_call[ground["witness"]["call"]] == "entailed"
    assert any(verdict.startswith("contradicts:") for verdict in by_call.values()) == surviving_ground
    assert ("design_01" in family["unavailable"]) == surviving_ground
    assert ("design_01" in family["start"]) != surviving_ground
    previous = json.loads(requests[14]["messages"][0]["content"])["previous_attempts"][1]
    assert previous["authority_revalidation"]["authority"] == checked["authority"]
    assert previous["authority_revalidation"]["historical"]["residuals"] == prior["residuals"]
    assert previous["code"] == ("project:design_contradicts_parent" if surviving_ground else "project:design_eligible")
    assert bool(previous["residuals"]) == surviving_ground
    assert invoke(*options, "--resume", budget=3) == (0, {**result, "restored": True})
    assert len(requests) == 18 and len(routed) == 3


def test_supersession_transfers_only_still_warranted_rules(request, monkeypatch):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    scripted_selection(monkeypatch)
    finish = line.execute_line
    routed = []

    def replan_then_finish(source, out, *args, **options):
        memory = options["learning_memory_file"]
        routed.append(json.loads(memory.read_text()) if memory else None)
        if len(routed) == 4:
            return finish(source, out, *args, **options)
        result = _line_result(source, out, "escalated")
        result["escalated"] = [{"function": "measure", "why": "decompose"}]
        _write(out / "line.json", result)
        return result

    observe = project_design_learning._observe
    injected = False

    def unavailable_once(unit, name, arguments):
        nonlocal injected
        width = project_design_learning._functions(unit)["width"][1]
        if not injected and "times 2" in width["doc"]["prose"] and arguments:
            injected = True
            return {arg: {"status": "teaching:timeout"} for arg in arguments}
        return observe(unit, name, arguments)

    monkeypatch.setattr(line, "execute_line", replan_then_finish)
    monkeypatch.setattr(project_design_learning, "_observe", unavailable_once)
    replies(responses, proposal(measure="Return width(text) plus 2."),
            relocated("older_width", width="Return the length of text times 2."), relocated("new_width"))
    responses.append(source_choice(BRIEF, "Return that count plus one with measure.", choice="candidate", replaces="r1"))
    replies(responses, relocated("final_width"))
    options = ("--learning-budget", "1")
    status, result = invoke(*options, budget=3)
    assert status == 0 and result["code"] == "project:checked", result

    report = read_report(root, 2)
    comparison, transfer = report["design_learning"], report["design_transfer"]
    assert set(comparison["family"]["ruled_out"]) == {"candidate", "design_01"}
    [question] = comparison["questions"]
    candidate_rule, older_rule = question["retained_rules"]
    assert transfer["retained_rules"] == [older_rule]
    assert transfer["judgments"][candidate_rule]["verdict"] == "entailed"
    assert transfer["judgments"][older_rule]["verdict"].startswith("contradicts:")
    assert routed[:2] == [None, None] and routed[2] == routed[3]
    assert [rule["id"] for rule in routed[3]["rules"]] == [older_rule]
    [witness] = json.loads(requests[13]["messages"][0]["content"])["retained_project_distinctions"]["witnesses"]
    assert witness["design"] == "design_01" and witness["retained_rule"] == older_rule
    assert witness["parent"] == comparison["parent"] and witness["current_authority"] == transfer["authority"]
    assert witness["current_judgment"] == transfer["judgments"][older_rule]
    assert invoke(*options, "--resume", budget=3) == (0, {**result, "restored": True})
    assert len(requests) == 17 and len(routed) == 4

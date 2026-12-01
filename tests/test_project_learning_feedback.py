"""Project design evidence moves from a measured family to the next actual request."""

import copy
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

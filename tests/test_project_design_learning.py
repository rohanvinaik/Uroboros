"""Compare independently reviewed design contracts in the real premise sandbox."""

import hashlib
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import (  # noqa: F401 — shared CLI fixture
    BRIEF,
    proposal,
    read_report,
    scripted_selection,
    source_choice,
    world,
)
from uroboros.harness import (
    contract,
    detective,
    learning,
    premises,
    project_design_learning,
    project_translation,
)


@pytest.fixture(autouse=True)
def sandbox():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Design observations require Detective's sandbox")


def ready(root, choice):
    root.mkdir()
    receipt = project_translation.translate(BRIEF, root, MODEL, [], _chat(choice, AGREE, AGREE, AGREE))
    assert receipt["code"] == "project:ready", receipt["residuals"]
    return json.loads((root / "contract.json").read_text())


def test_unchanged_caller_is_impacted_by_a_changed_helper(tmp_path):
    parent = ready(tmp_path / "parent", proposal())
    candidate = ready(tmp_path / "child", proposal(width="Return the length of text times 2."))
    receipt, ledger = project_design_learning.compare(parent, candidate, "measure", learning.empty(), budget=1)
    assert receipt["code"] == "project:design_contradicts_parent", receipt
    assert receipt["questions_used"] == 1
    assert receipt["callers"] == [
        {"function": "measure", "status": "impacted", "changed_dependencies": ["width"]},
        {"function": "width", "status": "changed", "changed_dependencies": []},
    ]
    [rule] = ledger["rules"]
    assert receipt["retained_rule"] == rule["id"]
    assert rule["source"]["digest"] == receipt["parent"] and rule["origin"]["candidate"] == receipt["candidate"]


def test_retained_point_rejudges_a_new_alternative_at_zero_budget(tmp_path):
    parent = ready(tmp_path / "parent", proposal())
    first = ready(tmp_path / "first", proposal(measure="Return width(text) plus 2."))
    untouched, _ = project_design_learning.compare(parent, first, "measure", learning.empty(), budget=0)
    assert untouched["code"] == "project:design_no_points" and untouched["questions_used"] == 0
    _, ledger = project_design_learning.compare(parent, first, "measure", learning.empty(), budget=1)
    revised = ready(tmp_path / "revised", proposal(measure="Return width(text) plus 3."))
    receipt, again = project_design_learning.compare(parent, revised, "measure", ledger, budget=0)
    assert receipt["code"] == "project:design_contradicts_parent", receipt
    assert receipt["questions_used"] == 0 and receipt["retained_rule"] is None and again == ledger
    [point] = receipt["points"]
    assert point["origin"] == "retained" and point["parent"]["outcome"] != point["candidate"]["outcome"]


def test_parent_domain_excludes_unadmitted_questions(tmp_path):
    parent = ready(tmp_path / "parent", proposal())
    node = contract._find(parent, "measure")[0]
    node["domain"] = "text == 'a string outside the teaching fixtures'"
    status, parent = premises.confirm(parent, "measure", "Validate the narrowed fixture domain.",
                                      {"kind": "person", "model": None, "call": "domain-fixture"})
    assert status == "confirmed"
    candidate = ready(tmp_path / "child", proposal(measure="Return width(text) plus 2."))
    receipt, ledger = project_design_learning.compare(parent, candidate, "measure", learning.empty(), budget=2)
    assert receipt["code"] == "project:design_comparison_unresolved", receipt
    assert receipt["points"] and all(point["parent"]["status"] == "outside_domain" for point in receipt["points"])
    assert receipt["questions_used"] == 0 and not ledger["rules"]


@pytest.mark.parametrize("budget", [0, 1])
def test_cli_excludes_comparison_before_writer_and_rechecks_on_restore(request, monkeypatch, budget):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    first = proposal()
    second = proposal(measure="Return width(text) plus 2.")
    options = ["--learning-budget", str(budget)]
    if budget == 0:
        parent = ready(root.parent / "donor-parent", first)
        candidate = ready(root.parent / "donor-candidate", second)
        _, ledger = project_design_learning.compare(parent, candidate, "measure", learning.empty(), budget=1)
        seed = root.parent / "seed.json"
        seed.write_text(json.dumps(ledger))
        options += ["--learning-memory", str(seed)]
    line_calls = scripted_selection(monkeypatch, decompose_first=True)
    responses.extend([first, AGREE, AGREE, AGREE, second, AGREE, AGREE, AGREE])
    responses.append(source_choice(BRIEF, "Return that count plus one with measure."))
    status, result = invoke(*options)
    assert status == 1 and result["code"] == "project:design_contradicts_parent", result
    receipt = read_report(root, 1)
    assert receipt["design_learning"]["questions_used"] == budget
    assert bool(receipt.get("design_memory")) is bool(budget)
    assert len(requests) == 9 and len(line_calls) == 1
    status, restored = invoke("--resume", *options)
    assert status == 1 and restored == {**result, "restored": True}
    assert len(requests) == 9 and len(line_calls) == 1

    checkpoint = root / "project.json"
    state = json.loads(checkpoint.read_text())
    report = root / "design_01" / "report.json"
    evidence = root / "design_01" / "design-learning.json"
    receipt["design_learning"]["witness"]["candidate"] = {"returns": "42"}
    report.write_text(json.dumps(receipt))
    evidence.write_text(json.dumps(receipt["design_learning"]))
    for file in (report, evidence):
        state["sealed"][1]["files"][file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
    checkpoint.write_text(json.dumps(state))
    status, changed = invoke("--resume", *options)
    assert status == 2 and changed["code"] == "project:design_learning_evidence_changed"
    assert len(requests) == 9 and len(line_calls) == 1


def test_family_question_revisits_an_older_viable_design(tmp_path):
    parent = ready(tmp_path / "parent", proposal())
    earlier = ready(tmp_path / "earlier", proposal(width="Return the length of text times 2."))
    current = ready(tmp_path / "current", proposal(cli_module="measure_cmd", width="Return the length of text."))
    receipt, ledger = project_design_learning.compare(
        parent, current, "measure", learning.empty(), budget=1,
        alternatives={"design_01": earlier}, unavailable={"design_02": {"code": "project:translation_abstained"}},
    )
    assert receipt["code"] == "project:design_comparison_unresolved", receipt
    assert receipt["available_points"] > len(receipt["points"]) and receipt["witness"] is None
    [question] = receipt["questions"]
    assert question["separated_pairs"] == 2 and question["ruled_out"] == ["design_01"]
    family = receipt["family"]
    assert set(family["start"]) == {"candidate", "design_01"} and family["after"] == ["candidate"]
    assert family["unavailable"] == {"design_02": {"code": "project:translation_abstained"}}
    assert set(family["ruled_out"]) == {"design_01"} and family["tested"]["design_01"] > 0
    [rule] = ledger["rules"]
    assert rule["origin"]["candidate"] == family["start"]["design_01"]


def test_controller_loads_prior_viable_design_into_next_family(request, monkeypatch):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    parent = proposal()
    earlier = proposal()
    earlier["helpers"][0]["implementation_module"] = "earlier_logic"
    current = proposal(measure="Return width(text) plus 2.")
    line_calls = scripted_selection(monkeypatch)
    from tests.test_project import _line_result, _write
    from uroboros.harness import line

    def unresolved(source, out, *_args, **_options):
        line_calls.append(source)
        result = _line_result(source, out, "escalated")
        result["escalated"] = [{"function": "measure", "why": "decompose"}]
        _write(out / "line.json", result)
        return result

    monkeypatch.setattr(line, "execute_line", unresolved)
    for choice in (parent, earlier, current):
        responses.extend([choice, AGREE, AGREE, AGREE])
    responses.append(source_choice(BRIEF, "Return that count plus one with measure."))
    status, result = invoke("--learning-budget", "1", budget=2)
    assert status == 1 and result["code"] == "project:design_contradicts_parent"
    previous, latest = read_report(root, 1), read_report(root, 2)
    assert previous["design_learning"]["questions_used"] == 0
    comparison = latest["design_learning"]
    assert comparison["questions_used"] == 1
    assert set(comparison["family"]["start"]) == {"candidate", "design_01"}
    assert comparison["family"]["after"] == ["design_01"]
    assert comparison["questions"][0]["separated_pairs"] == 2
    assert len(line_calls) == 2 and len(requests) == 13
    status, restored = invoke("--resume", "--learning-budget", "1", budget=2)
    assert status == 1 and restored == {**result, "restored": True}
    assert len(line_calls) == 2 and len(requests) == 13

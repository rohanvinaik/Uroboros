"""Exercise the installed project route with a scripted model and native Python probes."""

import ast
import json
import shutil
from pathlib import Path

import pytest

from tests.test_build import AGREE
from tests.test_learning_line import _runner
from tests.test_module_project import BRIEF, proposal, read_report, scripted_selection
from tests.test_module_project import (
    world as world,  # noqa: PLC0414 - pytest fixture re-export
)
from tests.test_semantic_public import _frame
from uroboros.harness import (
    admission,
    contract,
    detective,
    line,
    local_calls,
    model,
    module_project,
    project,
    sigma,
)
from uroboros.semantics import formal

ARGUMENT = "semantic-only-input"
EXPECTED = len(ARGUMENT) + 1
DECLARATION = " Expose measure(text: str) -> int from the importable module measure_cmd."


def _semantic(root, frame=None):
    path = root.parent / "semantic.json"
    path.write_text(json.dumps(frame or _frame([ARGUMENT], EXPECTED, name="measure", mode="project")))
    return str(path)


def _expression(expression):
    status, cell = contract.json_from_ast(ast.parse(expression, mode="eval").body)
    assert status == "ok"
    return {"holes": {"result": cell}}


def _prompt(path):
    for text in path.read_text().splitlines():
        wire = json.loads(text)["request"]
        prompt, _ = json.JSONDecoder().raw_decode(wire["messages"][0]["content"])
        yield prompt


def _native_writer(monkeypatch, replies):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Assembled observations require the configured sandbox")
    native_calls = []
    monkeypatch.setattr(detective, "run", lambda argv, *_args, **_opts: _runner(native_calls)(argv))
    monkeypatch.setattr(sigma, "measure", lambda *_args, **_opts: {
        "sigma": None, "why": sigma.STAND_IN, "digest": None, "regime": None,
    })
    sent = []

    def chat(_endpoint, payload, *_opts):
        sent.append(payload)
        assert replies, "Checkpoint restore or construction requested an unbudgeted reply"
        return json.dumps(replies.pop(0)), {"done_reason": "stop"}

    monkeypatch.setattr(model, "chat", chat)
    return sent


def test_project_scoped_inquiry_reaches_typed_replacement_and_public_writer(world, monkeypatch):
    source, root, _, _, invoke = world
    original = BRIEF.replace(
        "Count the characters in text with width.",
        "Count the characters in text with width and add two if there are more than two characters.",
    ) + DECLARATION
    source.write_text(original)
    expected = EXPECTED + 2
    authored = _semantic(root, _frame([ARGUMENT], expected, name="measure", mode="project"))
    first = proposal()
    first["outcome"] = "composed"
    first["public"].pop("prose")
    first["public"]["behavior"] = {"kind": "prose", "text": "Return width(text) plus 1."}
    helper, = first["helpers"]
    helper.pop("prose")
    helper.update(return_type="int", behavior={"kind": "prose", "text": "Return the adjusted measurement."})
    experiment = {
        "outcome": "experiment", "definition": "def width(text: str) -> int:\n    return len(text.upper())",
        "calls": ["width('a')", "width('abc')"],
    }
    control = {**experiment, "definition": "def width(text: str) -> int:\n    return len(text) + 2 if len(text) > 2 else len(text)"}
    replacement = {"outcome": "replace", "behavior": {
        "kind": "prose", "text": formal.RETURN + "size(text) + 2 if size(text) > 2 else size(text)",
    }}
    replies = [{"answer": choice} for choice in (first, AGREE, experiment, control, replacement, AGREE, AGREE, AGREE)]
    replies.extend([_expression("len(text) + 2 if len(text) > 2 else len(text)"), _expression("width(text) + 1")])
    sent = _native_writer(monkeypatch, replies)
    monkeypatch.setattr(admission, "admit", lambda *_args, **_opts: {"outcome": "checked"})
    status, result = invoke("--semantic-contract", authored)
    assert status == 0 and result["code"] == "project:checked", result
    assert not replies and not (root / "design_00" / "unit").exists()
    design = root / "design_01"
    report = read_report(root, 1)
    initial, retry, final = report["translation"]["calls"][:3]
    request, retried, decided = [
        json.loads(call["request"]["payload"]["messages"][0]["content"]) for call in (initial, retry, final)
    ]
    assert request["typed_behavior"] == decided["typed_behavior"] == json.loads(sent[0]["messages"][0]["content"])["typed_behavior"]
    assert retried["python_experiment"] == request["python_experiment"]
    assert not local_calls.matches({"answer": experiment}, retry["request"]["payload"]["format"])
    assert local_calls.matches({"answer": control}, retry["request"]["payload"]["format"])
    assert "python_experiment" not in decided
    assert not local_calls.matches({"answer": control}, final["request"]["payload"]["format"])
    assert local_calls.matches({"answer": replacement}, final["request"]["payload"]["format"])
    assert [row["observation"]["value"]["value"] for row in decided["python_observations"]["observations"]] == ["1", "5"]
    assert decided["public_authority"]["standing"] == "reviewed_public_dependency"
    assert "export_checks" not in decided["public_authority"]
    child_wires = list(_prompt(design / "unit" / "attempt_00" / "round_00" / "calls.jsonl"))
    assert "derived" not in child_wires[0]["function"]["intent_test"]
    assert child_wires[1]["function"]["intent_test"]["derived"][0]["witness"]["allowed"] == [expected]
    assert report["semantic"]["measurements"][0]["observed"]["value"] == expected
    used = len(sent)
    assert invoke("--resume") == (0, {**result, "restored": True}) and len(sent) == used


def test_project_writes_public_only_and_rechecks_changed_source_on_retry(world, monkeypatch):
    source, root, _, _, invoke = world
    source.write_text(BRIEF + DECLARATION)
    authored = _semantic(root)
    init = [{"answer": choice} for choice in (proposal(), AGREE, AGREE, AGREE)]
    wrong = f"width(text) + (2 if text == {ARGUMENT!r} else 1)"
    replies = [*init, _expression("len(text)"), _expression(wrong), _expression("width(text) + 1")]
    sent = _native_writer(monkeypatch, replies)
    monkeypatch.setattr(admission, "admit", lambda *_args, **_opts: {"outcome": "checked"})
    options = ("--inquiry-budget", "0", "--learning-budget", "0")

    status, result = invoke("--semantic-contract", authored, *options, budget=0)
    assert status == 0 and result["code"] == "project:checked", result
    assert not replies
    report = read_report(root, 0)
    assert report["semantic"]["measurements"][0]["observed"]["value"] == EXPECTED
    preparation = report["semantic_construction"]
    first, review, helper, public = [json.loads(wire["messages"][0]["content"]) for wire in sent[:4]]
    assert first["public_authority"] == review["public_authority"] == public["sheet"]["public_authority"]
    assert "public_authority" not in helper["sheet"]
    assert first["public_authority"]["basis"] == preparation["authority_basis"]
    assert preparation["original_contract"] != preparation["construction_contract"]
    design = root / "design_00"
    attempt = design / "unit" / "attempt_00"
    writer = list(_prompt(attempt / "round_00" / "calls.jsonl"))
    assert "derived" not in writer[0]["function"]["intent_test"]
    for sent_check in writer[1]["function"]["intent_test"]["derived"]:
        assert sent_check["witness"]["allowed"] == [EXPECTED]
    retry = list(_prompt(attempt / "round_01" / "calls.jsonl"))[-1]
    proof = retry["public_observations"][0]
    assert proof["observation"] == {"kind": "returns", "type": "int", "value": EXPECTED + 1}
    assert proof["assertion"]["witness"]["allowed"] == [EXPECTED]
    assert retry["repair"]["rejected"] == [_expression(wrong)]
    child = project._load(design / "unit" / "project.json")
    before, after = child["line"]["semantic_checks"]
    assert before["source_sha256"] == proof["source_sha256"] != after["source_sha256"]
    assert after["source_sha256"] not in report["semantic"]["files"].values()

    assert invoke("--resume", *options, budget=0) == (0, {**result, "restored": True})
    assert len(sent) == 7

    # Reseal two matching successor projections without changing the observed source.
    child_path = design / "unit" / "project.json"
    state_path = root / "project.json"
    entry_path = attempt / "round_01" / "entry.json"
    log_path = attempt / "round_01" / "calls.jsonl"
    original = {path: path.read_bytes() for path in (child_path, state_path, entry_path, log_path)}
    entry = project._load(entry_path)
    entry["repairs"]["measure"]["public_checks"][0]["observation"]["value"] = 999999
    project._save(entry_path, entry)
    [record] = [json.loads(raw) for raw in log_path.read_text().splitlines()]
    wire = record["request"]["messages"][0]
    prompt, end = json.JSONDecoder().raw_decode(wire["content"])
    prompt["public_observations"][0]["observation"]["value"] = 999999
    wire["content"] = json.dumps(prompt) + wire["content"][end:]
    log_path.write_text(json.dumps(record) + "\n")
    for path in (entry_path, log_path):
        child["artifacts"][path.relative_to(design / "unit").as_posix()] = project._hash(path)
    project._save(child_path, child)
    state = project._load(state_path)
    state["sealed"][0]["files"] = module_project._inventory(design)
    project._save(state_path, state)
    status, changed = invoke("--resume", *options, budget=0)
    assert status == 2 and changed["code"] == "design:public_successor_evidence_changed", changed
    for path, saved in original.items():
        path.write_bytes(saved)

    # Keep stored call and report mutually consistent after removing the constraint.
    calls_path = design / "calls.json"
    calls = project._load(calls_path)
    payload = calls[0]["request"]["payload"]["messages"][0]
    altered = json.loads(payload["content"])
    altered.pop("public_authority")
    payload["content"] = json.dumps(altered)
    project._save(calls_path, calls)
    report["translation"]["calls"] = calls
    project._save(design / "report.json", report)
    state = project._load(root / "project.json")
    state["sealed"][0]["files"] = module_project._inventory(design)
    project._save(root / "project.json", state)
    status, result = invoke("--resume", *options, budget=0)
    assert status == 2 and result["code"] == "project:semantic_request_changed"
    assert len(sent) == 7


def test_project_partial_authority_keeps_independent_assembly_and_withholds_placement(world, monkeypatch):
    source, root, _, _, invoke = world
    source.write_text(BRIEF + DECLARATION)
    frame = _frame([ARGUMENT], EXPECTED, name="measure", mode="project")
    frame["probes"].append({"id": "unsupported", "mode": "project", "bind": {}, "output": "result",
                            "execution": {"name": "measure", "args": [], "kwargs": {"unknown": ARGUMENT}}})
    authored = _semantic(root, frame)
    init = [{"answer": choice} for choice in (proposal(), AGREE, AGREE, AGREE)]
    replies = [*init, _expression("len(text)"), _expression("width(text) + 1")]
    sent = _native_writer(monkeypatch, replies)
    target = root.parent / "target"
    target.mkdir()
    options = ("--target", str(target), "--inquiry-budget", "0", "--learning-budget", "0")

    status, result = invoke("--semantic-contract", authored, *options, budget=0)
    assert status == 1 and result["code"] == "project:semantic_probe_unsupported", result
    assert not replies
    report = read_report(root, 0)
    assert report["assembly"]["outcome"] == "written"
    assert report["semantic"]["measurements"][0]["standing"] == "passed"
    assert report["semantic"]["pending"] == result["code"]
    assert "delivery" not in result and "placement" not in result
    child = project._load(root / "design_00" / "unit" / "project.json")
    assert child["line"][contract.PUBLIC_AUTHORITY_PENDING]["code"] == result["code"]
    copied = root.parent / "standalone"
    shutil.copytree(Path(child["line"]["played"]), copied)
    standalone = admission.admit(copied, target)
    assert standalone["outcome"] == contract.PUBLIC_AUTHORITY_PENDING
    assert list(target.iterdir()) == []

    assert invoke("--resume", *options, budget=0) == (1, {**result, "restored": True})
    assert len(sent) == 6


def test_assembled_contradiction_reaches_translator_at_public_scope(world, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Assembled observations require the configured sandbox")
    source, root, responses, requests, invoke = world
    source.write_text(BRIEF + DECLARATION)
    authored = _semantic(root)
    changed = proposal()
    changed["helpers"][0]["implementation_module"] = "width_new"
    responses.extend([proposal(), AGREE, AGREE, AGREE, changed, AGREE, AGREE, AGREE])
    wrong = f"width(text) + (2 if text == {ARGUMENT!r} else 1)"
    first_calls = scripted_selection(monkeypatch, measure_expression=wrong)
    first = line.execute_line
    next_calls = scripted_selection(monkeypatch)
    later = line.execute_line
    monkeypatch.setattr(line, "execute_line", lambda *args, **kw: (first if "design_00" in args[0].parts else later)(*args, **kw))

    status, result = invoke("--semantic-contract", authored, budget=1)
    assert status == 0 and result["code"] == "project:checked", result
    trace, = [json.loads(wire["messages"][0]["content"]) for wire in requests
              if "checked_public_revision" in json.loads(wire["messages"][0]["content"])]
    revision = trace["checked_public_revision"]
    assert revision["surface"] == "assembled_public_callable"
    assert "target" not in revision
    failed = read_report(root, 0)["semantic"]
    passed = read_report(root, 1)["semantic"]
    assert revision["observation"]["files"] == failed["files"] != passed["files"]
    assert revision["observation"]["measurements"][0]["observed"]["value"] == EXPECTED + 1
    assert passed["measurements"][0]["observed"]["value"] == EXPECTED
    assert invoke("--resume", budget=1) == (0, {**result, "restored": True})
    assert len(requests) == 8 and len(first_calls) == len(next_calls) == 1


def test_no_child_checkpoint_keeps_launch_refusal_without_restoring_a_line(world, monkeypatch):
    _, root, responses, requests, invoke = world
    refusal = {"outcome": "refused", "code": "design:invalid_or_unavailable", "detail": "Cannot open child directory."}
    monkeypatch.setattr(project, "run", lambda *_args, **_kw: refusal)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    status, stopped = invoke(budget=0)
    report = read_report(root, 0)
    assert status == 1 and stopped["code"] == refusal["code"]
    assert report["child_launch"] == {"standing": "child_checkpoint_unavailable", "code": refusal["code"],
                                      "detail": refusal["detail"]}
    assert not (root / "design_00" / "unit").exists()
    assert invoke("--resume", budget=0) == (1, {**stopped, "restored": True})
    assert len(requests) == 4


@pytest.mark.parametrize(("relation", "standing"), [
    ("unresolved", "outside_helper_scope"),
    ("transforms", "reviewed_public_dependency"),
    ("identity", "reviewed_identity_dependency"),
])
def test_scoped_helper_only_sees_warranted_relation(world, relation, standing):
    source, root, responses, requests, invoke = world
    source.write_text(BRIEF + DECLARATION)
    authored = _semantic(root)
    choice = proposal()
    choice["outcome"] = "composed"
    choice["public"].pop("prose")
    steps = [{"kind": "parameter", "name": "text"}, {"kind": "call", "name": "width"}]
    choice["public"]["behavior"] = {
        "unresolved": {"kind": "prose", "text": "Return the wondrous metric."},
        "transforms": {"kind": "prose", "text": "Return width(text) plus 1."},
        "identity": {"kind": "expression", "steps": steps},
    }[relation]
    choice["helpers"][0].pop("prose")
    choice["helpers"][0].update(return_type="int", behavior={"kind": "prose", "text": "Return the fanciness of text."})
    responses.extend([choice, AGREE, {"outcome": "abstain", "reason": "The helper reading is still open."}])
    options = ("--inquiry-budget", "0")
    status, stopped = invoke("--semantic-contract", authored, *options, budget=1)
    assert status == 1 and stopped["code"] == "project:behavior_revision_abstained", stopped
    sent = json.loads(requests[-1]["messages"][0]["content"])
    assert sent["function"]["name"] == "width"
    scope = sent["public_authority"]
    assert scope["standing"] == standing and "checks" not in scope
    assert ("clauses" in scope) == (relation != "unresolved")
    if relation == "identity":
        assert scope["argument"] == {"text": "text"}
        assert scope["export_checks"][0]["allowed"] == [EXPECTED]
    else:
        assert "export_checks" not in scope and ARGUMENT not in json.dumps(scope)
    assert invoke("--resume", *options, budget=1) == (1, {**stopped, "restored": True})
    assert len(requests) == 3
    if relation == "unresolved":
        design = root / "design_01"
        calls_path = design / "calls.json"
        calls = project._load(calls_path)
        payload = calls[0]["request"]["payload"]["messages"][0]
        sent["public_authority"] = project._load(root / "design_00" / "report.json")["translation"]["public_authority"]
        payload["content"] = json.dumps(sent)
        project._save(calls_path, calls)
        report = read_report(root, 1)
        report["translation"]["calls"] = calls
        project._save(design / "report.json", report)
        state = project._load(root / "project.json")
        state["sealed"][1]["files"] = module_project._inventory(design)
        project._save(root / "project.json", state)
        status, result = invoke("--resume", *options, budget=1)
        assert status == 2 and result["code"] == "project:semantic_request_changed"
        assert len(requests) == 3


def test_archived_protocol_uses_the_legacy_project_observer(world, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Archive observation requires the configured sandbox")
    source, root, responses, requests, invoke = world
    source.write_text(BRIEF + DECLARATION)
    scripted_selection(monkeypatch)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    status, _ = invoke(budget=0)
    assert status == 0
    state_path = root / "project.json"
    state = project._load(state_path)
    basis = state["basis"]
    manifest = json.loads(basis["implementation"])
    del manifest["harness/project_public.py"]
    basis["implementation"] = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
    frame = _frame([ARGUMENT], EXPECTED, name="measure", mode="project")
    attachment = root / "semantic-contract.json"
    project._save(attachment, frame)
    basis["semantic"] = project._hash(attachment)
    design = root / "design_00"
    child_path = design / "unit" / "project.json"
    child = project._load(child_path)
    child["basis"]["implementation"] = basis["implementation"]
    project._save(child_path, child)
    report = read_report(root, 0)
    selected = design / report["selected_unit"]
    unit = project._load(selected / "contract.json")
    observed = module_project._semantic_receipt(frame, unit, report["translation"]["cli"], design / "delivery",
                                               report["assembly"]["files"], legacy=True)
    report["semantic"] = observed
    project._save(design / "report.json", report)
    project._save(design / "semantic.json", observed)
    state["sealed"][0]["files"] = module_project._inventory(design)
    project._save(state_path, state)

    restored_state, [restored] = module_project._restore(root.resolve(), basis, semantic_frame=frame)
    assert restored_state == state and restored == report
    assert restored["semantic"]["measurements"][0]["observed"]["value"] == EXPECTED
    assert len(requests) == 4
    # The live CLI reconstructs its own installed implementation basis.
    status, refused = invoke("--resume", budget=0)
    assert status == 2 and refused["code"] == "project:checkpoint_basis_changed"

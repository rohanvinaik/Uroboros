import hashlib
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat, _spec
from tests.test_module_project import BRIEF, proposal, read_report, scripted_selection
from tests.test_module_project import world as world
from uroboros.harness import contract, detective, model, project_integration, semantic_public


def _frame(arguments, expected, *, name, mode):
    """One finite distinction whose effect can be followed through either public command."""
    alternative = expected + 1
    predicate = {"op": "eq", "args": [{"ref": "result"}, {"literal": expected}]}
    probe = {"id": "distinguish_return", "mode": mode, "bind": {}, "output": "result"}
    if mode != "intent":
        probe["execution"] = {"name": name, "args": arguments, "kwargs": {}}
    return {
        "contract": {
            "format": "semantic.contract/1",
            "id": "public_return",
            "roles": {"result": {"sort": "int", "domain": [expected, alternative]}},
            "definitions": {},
            "obligations": [{"id": "return_value", "predicate": predicate, "source": "Authored public return."}],
        },
        "authority": {"kind": "authored", "source": "Public return example supplied with the brief"},
        "probes": [probe],
        "policy": {
            "format": "semantic.policy/1",
            "sites": [{
                "id": "other_return",
                "operator": "replace_relation",
                "owner": "obligation",
                "name": "return_value",
                "path": [],
                "alternatives": [
                    {"literal": True} if mode == "intent"
                    else {"op": "eq", "args": [{"ref": "result"}, {"literal": alternative}]},
                ],
            }],
        },
    }


def _build(tmp_path, monkeypatch, frame):
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps({**_spec(), "semantic": frame}))
    monkeypatch.setattr(model, "chat", _chat(AGREE))
    run = tmp_path / "run"
    status = contract.main(["--model", MODEL, "build", str(brief), "--out", str(run), "--design-budget", "0"])
    return status, json.loads((run / "build.json").read_text())


@pytest.mark.parametrize("interrupt", [False, True], ids=["terminal", "interrupted"])
def test_public_build_renders_and_executes_the_seated_exact_scalar(tmp_path, monkeypatch, interrupt):
    families, decisions = [], []
    generate = semantic_public.semantic_operators.generate
    advance = semantic_public.semantic_epoch.advance

    def generate_family(*args):
        family = generate(*args)
        families.append(family)
        return family

    def advance_question(*args):
        decision = advance(*args)
        decisions.append(decision)
        return decision

    monkeypatch.setattr(semantic_public.semantic_operators, "generate", generate_family)
    monkeypatch.setattr(semantic_public.semantic_epoch, "advance", advance_question)

    def play(source, folder, _model_key, **_options):
        unit = json.loads(source.read_text())
        node, _, _ = contract._find(unit, "offset")
        source_text = contract._derived_tests(node)
        test_path = f"tests/test_{(folder / unit['path']).stem}.py"
        failing_tests = []
        for expression, passes in (("x + 7", True), ("x + 8", False), ("True", False)):
            namespace = {}
            exec(f"def offset(x):\n    return {expression}\n", namespace)
            exec(compile(source_text, "<projected intent tests>", "exec"), namespace)
            tests = {name: check for name, check in namespace.items() if name.startswith("test_offset_derived_")}
            assert tests, source_text
            failed = []
            for name, check in tests.items():
                try:
                    check()
                except AssertionError:
                    failed.append(f"{test_path}::{name}")
            assert (not failed) == passes
            if expression == "x + 8":
                failing_tests = failed

        folder.mkdir()
        (folder / "contract.json").write_text(source.read_text())
        (folder / unit["path"]).write_text("def offset(x):\n    return x + 8\n")
        (folder / test_path).parent.mkdir()
        (folder / test_path).write_text(source_text)
        if not interrupt:
            handback = {"function": "offset", "ending": "transport", "decision": None,
                        "doctor": None, "receivers": ["admission"]}
            (folder / "handbacks.jsonl").write_text(json.dumps(handback) + "\n")
        return {"done": False, "detective": {"functions": {"offset": {"runs": [{"failing_tests": failing_tests}]}}}}

    monkeypatch.setattr(contract, "play", play)
    _, result = _build(tmp_path, monkeypatch, _frame([-6], 1, name="offset", mode="call"))
    assert result["stage"] == "line", result
    run = tmp_path / "run"
    planning = json.loads((run / "semantic.json").read_text())
    assert len(families) == 1 and planning["family"] == json.loads(json.dumps(families[0]))
    assert planning["family"]["code"] == "semantic_variants:ready"
    assert planning["question_decisions"] == json.loads(json.dumps(decisions))
    assert len(decisions) == len(planning["plans"])
    assert decisions[0]["action"] == "observe" and decisions[0]["epoch"] and decisions[0]["evidence"]
    lowered, = planning["lowered"]
    probe = lowered["probe"]
    assert probe["expected"] == 1

    folder = run / "line" / "round_00"
    snapshot = json.loads((folder / "contract.json").read_text())
    source = snapshot["path"]
    test_path = f"tests/test_{(folder / source).stem}.py"
    receipt = json.loads((folder / "semantic-checks.json").read_text())
    standings = {"type:int": "unverified", "1": "failed"}
    assert receipt == {
        "round": str(folder), "contract_digest": contract.contract_digest(snapshot), "sandbox": None,
        "source": source, "source_sha256": hashlib.sha256((folder / source).read_bytes()).hexdigest(),
        "test_file": test_path, "test_sha256": hashlib.sha256((folder / test_path).read_bytes()).hexdigest(),
        "checks": [{"probe": probe["id"], "basis": probe["basis"], "tests": {
            test: standings[item["expected"]] for test, item in lowered["tests"].items()
        }}],
    }
    terminal = run / "line" / "line.json"
    if interrupt:
        assert not terminal.exists()
    else:
        assert json.loads(terminal.read_text())["semantic_checks"][0] == receipt
    assert "semantic_checks" not in planning


def test_public_prepare_keeps_only_successful_native_question_decisions(monkeypatch):
    advance = semantic_public.semantic_epoch.advance
    decisions = []

    def advance_with_wrong_basis_after_selection(epoch, event, seated):
        if epoch is not None:
            event = {**event, "basis": "wrong-basis"}
        decision = advance(epoch, event, seated)
        decisions.append(decision)
        return decision

    monkeypatch.setattr(semantic_public.semantic_epoch, "advance", advance_with_wrong_basis_after_selection)
    frame = _frame([-6], 1, name="offset", mode="call")
    prepared = semantic_public.prepare(frame, {"offset": "offset(x: int) -> int"}, mode="call")
    accepted, refused = decisions
    assert accepted["code"] == "semantic_epoch:ready" and refused["code"] != "semantic_epoch:ready"
    assert prepared["family"]["code"] == "semantic_variants:ready"
    assert prepared["question_decisions"] == [accepted]
    assert prepared["code"] == "semantic_public:epoch"
    assert prepared["residuals"][-1] == {"code": "semantic_public:epoch", "finding": refused}


@pytest.mark.parametrize("mode, name, reason", [
    ("intent", "offset", "semantic_public:intent"),
    ("project", "offset", "semantic_public:scope"),
    ("call", "unrelated", "semantic_public:seat"),
])
def test_public_build_keeps_open_intent_and_unsupported_calls_out_of_admission(
        tmp_path, monkeypatch, mode, name, reason):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Open or unsupported evidence reached the line")

    monkeypatch.setattr(contract, "play", forbidden)
    status, result = _build(tmp_path, monkeypatch, _frame([-6], 1, name=name, mode=mode))
    assert status != 0 and result["stage"] == "semantic", result
    assert reason in json.dumps(result["residuals"]), result
    planning = json.loads((tmp_path / "run" / "semantic.json").read_text())
    if mode == "intent":
        assert planning["family"]["code"] == "semantic_variants:ready"
        assert planning["question_decisions"][0]["action"] == "ask_intent"
        assert planning["checks"] == []
    else:
        assert "family" not in planning and planning["question_decisions"] == []


def test_authored_semantics_require_the_prose_project_entry(tmp_path, capsys):
    status = contract.main(["--model", MODEL, "project", str(tmp_path / "unit.json"),
                            "--semantic-contract", str(tmp_path / "semantic.json"), "--out", str(tmp_path / "run")])
    result = json.loads(capsys.readouterr().out)
    assert status == 2 and result["code"] == "project:semantic_contract_requires_brief", result
    assert not (tmp_path / "run").exists()


def test_public_project_observes_assembled_source_and_reobserves_pinned_frame(world, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Public project observations require Detective's sandbox")
    source, root, responses, requests, invoke = world
    source.write_text(BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd.")
    line_calls = scripted_selection(monkeypatch)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    argument = "semantic-only-input"
    expected = len(argument) + 1
    frame = _frame([argument], expected, name="measure", mode="project")
    authored = root.parent / "semantic.json"
    authored.write_text(json.dumps(frame))

    observe = project_integration._semantic_call
    calls = []
    failed = False

    def record(work, declaration, execution):
        observed, cause = observe(work, declaration, execution)
        calls.append((execution, observed, cause))
        if failed and cause is None:
            return {**observed, "value": expected + 1}, None
        return observed, cause

    monkeypatch.setattr(project_integration, "_semantic_call", record)
    status, first = invoke("--semantic-contract", str(authored), "--taste")
    assert status == 0 and first["code"] == "project:checked", first
    assert not responses and len(line_calls) == 1
    assert (root / "semantic-contract.json").read_bytes() == authored.read_bytes()
    assert calls == [(frame["probes"][0]["execution"], {
        "kind": "returns", "value": expected, "type": "int", "annotation_matches": True,
    }, None)]
    report = read_report(root, 0)
    assert report["integration"]["code"] == "project:integration_checked"
    assert report["integration"]["observations"] and all(row["passed"] for row in report["integration"]["observations"])
    count = len(calls)
    model_calls = len(requests)

    authored.unlink()
    status, restored = invoke("--resume", "--taste")
    assert status == 0 and restored == {**first, "restored": True}, restored
    assert len(calls) > count and len(requests) == model_calls and len(line_calls) == 1

    authored.write_text(json.dumps({**frame, "authority": {**frame["authority"], "source": "Different authority"}}))
    status, changed = invoke("--semantic-contract", str(authored), "--resume", "--taste")
    assert status != 0 and changed["code"] == "project:checkpoint_basis_changed", changed

    failed = True
    count = len(calls)
    status, rejected = invoke("--resume", "--taste")
    assert status != 0 and rejected["code"] != "project:checked", rejected
    assert len(calls) > count and len(requests) == model_calls and len(line_calls) == 1

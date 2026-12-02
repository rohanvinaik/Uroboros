import ast
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _capture_line, _chat, _spec
from tests.test_learning_line import _runner
from tests.test_module_project import BRIEF, proposal, read_report, scripted_selection
from tests.test_module_project import world as world
from uroboros.harness import admission, contract, detective, line, model, project_integration, semantic_public, sigma, taste_run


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


def _build(tmp_path, monkeypatch, frame, *, chat=None, options=()):
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps({**_spec(), "semantic": frame}))
    monkeypatch.setattr(model, "chat", chat or _chat(AGREE))
    run = tmp_path / "run"
    status = contract.main(["--model", MODEL, "build", str(brief), "--out", str(run), "--design-budget", "0", *options])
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
        (folder / test_path).write_text(f"from {Path(unit['path']).stem} import offset\n\n" + source_text)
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
    observer = receipt.pop("observer")
    assert observer["status"] == "ran"
    standings = {"type:int": "passed", "1": "failed"}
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
        assert json.loads(terminal.read_text())["semantic_checks"][0] == {**receipt, "observer": observer}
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


def _eq(role, value):
    return {"op": "eq", "args": [{"ref": role}, {"literal": value}]}


def _allows(*values):
    predicate = _eq("result", values[0])
    for value in values[1:]:
        predicate = {"op": "or", "args": [predicate, _eq("result", value)]}
    return predicate


def _when(role, value, holds):
    return {"op": "implies", "args": [_eq(role, value), holds]}


def _law(name, predicate):
    return {"id": name, "predicate": predicate, "source": f"Authored requirement {name}."}


@pytest.mark.parametrize("case, allowed, supports", [
    ("agrees", [1], ["distinguish_return", "same_call"]),
    ("overlap", [1, 2], ["distinguish_return", "same_call"]),
    ("withdrawn", [1, 2, 3], ["distinguish_return"]),
    ("infeasible_rival", [1], ["distinguish_return"]),
    ("conflict", None, []),
    ("infeasible_target", None, []),
    ("mismatched_argument", None, []),
])
def test_build_combines_authored_checks_at_bound_calls(tmp_path, monkeypatch, case, allowed, supports):
    frame = _frame([-6], 1, name="offset", mode="call")
    document = frame["contract"]
    document["roles"].update(result={"sort": "int", "domain": [1, 2, 3, 4, 5]},
                             flag={"sort": "bool", "domain": [False, True]})
    primary = frame["probes"][0]
    primary["bind"] = {"flag": True}
    first, second = {
        "agrees": (_allows(1), _allows(1)),
        "overlap": (_allows(1, 2, 3), _allows(1, 2, 4)),
        "withdrawn": (_allows(1, 2, 3), _allows(1, 2, 4)),
        "infeasible_rival": (_allows(1), _allows(1)),
        "conflict": (_allows(1), _allows(2)),
        "infeasible_target": ({"literal": False}, _allows(1)),
        "mismatched_argument": (_allows(1), _allows(1)),
    }[case]
    document["obligations"] = [
        _law("return_value", _when("flag", True, first)),
        _law("other_binding", _when("flag", False, second)),
    ]
    if case in {"agrees", "overlap", "conflict"}:
        frame["probes"].append({
            **primary, "id": "same_call", "bind": {"flag": False},
            "execution": {"name": "offset", "args": [], "kwargs": {"x": -6}},
        })
    if case == "infeasible_rival":
        frame["policy"]["sites"][0]["alternatives"].append({"literal": False})
    if case == "mismatched_argument":
        document["roles"]["x"] = {"sort": "int", "domain": [-6, -5]}
        primary["bind"]["x"] = -5

    issued = []

    def play(snapshot, _folder, _model, **_options):
        assert allowed is not None
        unit = json.loads(snapshot.read_bytes())
        intent = contract.call_context(unit, "offset")["function"]["intent_test"]["derived"]
        issued.extend(intent)
        for item in intent:
            witness = item["witness"]
            assert witness["arguments"] == {"x": -6} and witness["allowed"] == allowed
            assert [support["probe"] for support in witness["supports"]] == supports
            assert all("return_value" in support["premises"] for support in witness["supports"])
        for value in (1, 2, 3, 4, True):
            namespace = {"offset": lambda _x: value}
            tests = contract._derived_tests(contract._find(unit, "offset")[0])
            exec(tests, namespace)
            checks = [check for name, check in namespace.items() if name.startswith("test_")]
            assert checks
            failures = 0
            for check in checks:
                try:
                    check()
                except AssertionError:
                    failures += 1
            assert (failures == 0) == (type(value) is int and value in allowed)
        return {"done": False}

    monkeypatch.setattr(contract, "play", play)
    _, result = _build(tmp_path, monkeypatch, frame)
    receipt = json.loads((tmp_path / "run" / "semantic.json").read_text())
    if allowed is not None:
        assert result["stage"] == "line" and issued
        check, = receipt["checks"]
        assert check["allowed"] == allowed
        assert [item["probe"] for item in check["supports"]] == supports
        if case == "infeasible_rival":
            reading, = receipt["plans"][0]["comparisons"]
            assert [] in reading["rivals"].values()
            assert any(row["code"] == "semantic_questions:infeasible_prediction" and "variant" in row
                       for row in receipt["residuals"])
    else:
        error = "unsupported_call" if case == "mismatched_argument" else case
        assert result["stage"] == "semantic" and receipt["code"] == f"semantic_public:{error}"
        assert not issued and receipt["checks"] == []
        if case == "conflict":
            conflict = next(row for row in receipt["residuals"] if row["code"] == receipt["code"])
            assert [item["bindings"] for item in conflict["supports"]] == [{"flag": True}, {"flag": False}]
            assert [item["allowed"] for item in conflict["supports"]] == [[1], [2]]


@pytest.mark.parametrize("condition", ["agreement", "separation", "withdrawn", "unknown", "mixed_fault"])
def test_project_obligation_survives_rival_agreement(world, monkeypatch, condition):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Public project observations require Detective's sandbox")
    source, root, responses, _requests, invoke = world
    source.write_text(BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd.")
    scripted_selection(monkeypatch)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    first, extra = "semantic-only-input", "semantic-extra-input"
    frame = _frame([first], 20, name="measure", mode="project")
    document = frame["contract"]
    document["roles"] = {"text": {"sort": "str", "domain": [first, extra]},
                         "result": {"sort": "int", "domain": [19, 20, 21, 22]}}
    first_probe = frame["probes"][0]
    first_probe["bind"] = {"text": first}
    frame["probes"].append({**first_probe, "id": "extra", "bind": {"text": extra},
                            "execution": {"name": "measure", "args": [extra], "kwargs": {}}})
    document["obligations"] = [
        _law("return_value", _when("text", first, _allows(20))),
        _law("extra_authority", _when("text", extra, _allows(22))),
    ]
    site = frame["policy"]["sites"][0]
    site["alternatives"] = [_when("text", first, _allows(19))]
    if condition == "separation":
        frame["policy"]["sites"].append({**site, "id": "extra_rival", "name": "extra_authority",
                                        "alternatives": [_when("text", extra, _allows(21))]})
    if condition == "withdrawn":
        document["obligations"].pop()
    if condition == "unknown":
        evaluate = semantic_public.semantic_questions.relational_eval.evaluate

        def bounded(contract_, facts, query, limits):
            if facts[0]["bindings"] == {"text": extra}:
                return {"code": "semantic_eval:bounded", "support": []}
            return evaluate(contract_, facts, query, limits)

        monkeypatch.setattr(semantic_public.semantic_questions.relational_eval, "evaluate", bounded)
    if condition == "mixed_fault":
        observe = project_integration._semantic_call

        def unavailable(work, declaration, execution):
            if execution["args"] == [first]:
                return None, {"code": "project:observer_launch_unavailable", "errno": 2}
            return observe(work, declaration, execution)

        monkeypatch.setattr(project_integration, "_semantic_call", unavailable)
    authored = root.parent / "semantic.json"
    authored.write_text(json.dumps(frame))

    status, result = invoke("--semantic-contract", str(authored), "--taste", budget=0)
    receipt = read_report(root, 0)["semantic"]
    primary, *rest = receipt["measurements"]
    if condition == "mixed_fault":
        assert [row["standing"] for row in receipt["measurements"]] == ["unavailable", "contradicted"]
        assert status == 1 and result["code"] == "project:semantic_probe_contradicted"
        assert invoke("--resume", "--taste", budget=0) == (1, {**result, "restored": True})
        assert "semantic_retries" not in json.loads((root / "project.json").read_text())
        return
    assert primary["standing"] == "passed" and primary["allowed"] == [20]
    if condition == "unknown":
        assert status != 0 and result["code"] == "semantic_public:unknown_target" and not rest
        return
    secondary, = rest
    assert secondary["observed"]["value"] == 21
    # The candidate normally returns 21 on this input. Use a different authored
    # value to test contradiction and then withdraw only that authority.
    assert (status == 0) == (condition == "withdrawn"), result
    assert secondary["standing"] == ("passed" if condition == "withdrawn" else "contradicted")
    assert bool(secondary["plan"]["separates"]) == (condition == "separation")
    assert secondary["allowed"] == ([19, 20, 21, 22] if condition == "withdrawn" else [22])


@pytest.mark.parametrize("reading", ["target", "rival"])
def test_build_keeps_independent_check_when_one_prediction_is_bounded(tmp_path, monkeypatch, reading):
    frame = _frame([-6], 1, name="offset", mode="call")
    frame["contract"]["roles"]["x"] = {"sort": "int", "domain": [-6, -5]}
    first = frame["probes"][0]
    first["bind"] = {"x": -6}
    frame["probes"].append({**first, "id": "bounded", "bind": {"x": -5},
                            "execution": {**first["execution"], "args": [-5]}})
    evaluate = semantic_public.semantic_questions.relational_eval.evaluate
    bounded_predicate = _allows(1 if reading == "target" else 2)

    def bounded(contract_, facts, query, limits):
        if (facts[0]["bindings"] == {"x": -5}
                and contract_["contract"]["obligations"][0]["predicate"] == bounded_predicate):
            return {"code": "semantic_eval:bounded", "support": []}
        return evaluate(contract_, facts, query, limits)

    monkeypatch.setattr(semantic_public.semantic_questions.relational_eval, "evaluate", bounded)
    calls = _capture_line(monkeypatch)
    status, result = _build(tmp_path, monkeypatch, frame)
    receipt = json.loads((tmp_path / "run" / "semantic.json").read_text())
    assert receipt["plans"][0]["code"] == "semantic_questions:bounded"
    call, = calls
    ids = [check["probe"]["id"] for check in call["public_checks"]]
    if reading == "target":
        assert status != 0 and result["outcome"] == "unresolved"
        assert receipt["pending"] == "semantic_public:unknown_target" and ids == [first["id"]]
    else:
        assert status == 0 and result["outcome"] == "done"
        assert receipt["pending"] is None and ids == [first["id"], "bounded"]


@pytest.mark.parametrize("case", ["bad_keyword", "valid_keyword", "body_type_error"])
def test_project_binds_arguments_before_grading_body(world, monkeypatch, case):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Public project observations require Detective's sandbox")
    source, root, responses, _requests, invoke = world
    source.write_text(BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd.")
    argument = "semantic-only-input"
    expression = f"width(text) + (None if text == {argument!r} else 1)" if case == "body_type_error" else "width(text) + 1"
    scripted_selection(monkeypatch, measure_expression=expression)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    frame = _frame([], 20, name="measure", mode="project")
    keyword = "not_text" if case == "bad_keyword" else "text"
    frame["probes"][0]["execution"]["kwargs"] = {keyword: argument}
    authored = root.parent / "semantic.json"
    authored.write_text(json.dumps(frame))

    status, result = invoke("--semantic-contract", str(authored), "--taste", budget=0)
    receipt = read_report(root, 0)["semantic"]
    if case == "bad_keyword":
        assert status != 0 and result["code"] == "project:semantic_probe_unsupported"
        assert not receipt["checks"] and "measurements" not in receipt
    else:
        row, = receipt["measurements"]
        if case == "valid_keyword":
            assert status == 0 and row["standing"] == "passed" and row["observed"]["value"] == 20
        else:
            assert status != 0 and result["code"] == "project:semantic_probe_contradicted"
            assert row["observed"]["kind"] == "raises" and row["observed"]["value"] == "TypeError"


def test_project_resume_retries_only_the_unavailable_semantic_observer(request, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Public project observations require Detective's sandbox")
    source, root, responses, requests, invoke = request.getfixturevalue("world")
    source.write_text(BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd.")
    line_calls = scripted_selection(monkeypatch)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    argument = "semantic-only-input"
    expected = len(argument) + 1
    frame = _frame([argument], expected, name="measure", mode="project")
    authored = root.parent / "semantic.json"
    authored.write_text(json.dumps(frame))
    observe = project_integration._semantic_call
    attempts = []
    fault = True

    def run_observer(work, declaration, execution):
        attempts.append(execution)
        if fault:
            return None, {"code": "project:observer_launch_unavailable", "errno": 2}
        return observe(work, declaration, execution)

    monkeypatch.setattr(project_integration, "_semantic_call", run_observer)
    status, first = invoke("--semantic-contract", str(authored), budget=0)
    assert status == 1 and first["code"] == "project:semantic_observation_unavailable", first
    sealed = root / "design_00" / "report.json"
    original = sealed.read_bytes()
    initial_state = json.loads((root / "project.json").read_text())
    assert "semantic_retries" not in initial_state
    assert json.loads(original)["semantic"]["measurements"][0]["observed"] is None
    status, still_unavailable = invoke("--resume", budget=0)
    assert status == 1 and still_unavailable == {**first, "restored": True}

    fault = False
    fingerprint = project_integration._observer_basis
    with monkeypatch.context() as changed:
        changed.setattr(project_integration, "_observer_basis",
                        lambda: {**fingerprint(), "program": "different observer"})
        status, refused = invoke("--resume", budget=0)
        assert status == 2 and refused["code"] == "project:semantic_evidence_changed"
    status, delivered = invoke("--resume", budget=0)
    assert status == 0 and delivered["code"] == "project:checked", delivered
    assert delivered["delivery"] == str(root / "design_00" / "delivery")
    assert sealed.read_bytes() == original
    final_state = json.loads((root / "project.json").read_text())
    assert final_state["sealed"] == initial_state["sealed"]
    failed, successful = final_state["semantic_retries"]
    assert failed["observation"]["measurements"][0]["observed"] is None
    assert successful["observation"]["measurements"][0]["observed"]["value"] == expected
    assert successful["report_sha256"] == initial_state["sealed"][0]["files"]["report.json"]

    assert invoke("--resume", budget=0) == (0, delivered)
    assert json.loads((root / "project.json").read_text()) == final_state
    assert len(attempts) == 5 and len(requests) == 4 and len(line_calls) == 1


@pytest.mark.parametrize("failure, code", [
    ("binding", "semantic_public:unsupported_call"),
    ("descriptor", "semantic_public:seat"),
    ("conflict", "semantic_public:conflict"),
])
def test_build_checks_independent_calls_and_keeps_unresolved_authority_in_the_round(
        tmp_path, monkeypatch, failure, code):
    frame = _frame([-6], 1, name="offset", mode="call")
    first = frame["probes"][0]
    extra = {**first, "id": "extra", "execution": {"name": "offset", "args": [], "kwargs": {"wrong": -5}}}
    if failure == "descriptor":
        extra["execution"].pop("kwargs")
    if failure == "conflict":
        frame["contract"]["roles"]["flag"] = {"sort": "bool", "domain": [False, True]}
        frame["contract"]["obligations"] = [
            _law("return_value", _when("flag", True, _allows(1))),
            _law("other_context", _when("flag", False, _allows(2))),
        ]
        first["bind"] = {"flag": True}
        extra.update(bind={"flag": True}, execution={"name": "offset", "args": [-5], "kwargs": {}})
        frame["probes"].append({**extra, "id": "other_context", "bind": {"flag": False}})
    frame["probes"].append(extra)

    # Exercise ordinary confirmation and play, with scripted native decisions.
    encoded, cell = contract.json_from_ast(ast.parse("x + 7", mode="eval").body)
    assert encoded == "ok"
    responses = iter(({"answer": AGREE}, {"holes": {"result": cell}}))

    def chat(*_args):
        return json.dumps(next(responses)), {"done_reason": "stop"}

    native_calls = []
    runner = _runner(native_calls)
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    monkeypatch.setattr(sigma, "measure", lambda *_args, **_opts: {
        "sigma": None, "why": sigma.STAND_IN, "digest": None, "regime": None,
    })
    monkeypatch.setattr(detective, "run", lambda argv, *_args, **_opts: runner(argv))

    real_admit = admission.admit

    def forbidden(*_args, **_opts):
        pytest.fail("Unresolved public authority reached the automatic admission or taste pass")

    monkeypatch.setattr(admission, "admit", forbidden)
    real_taste = taste_run.run_taste
    monkeypatch.setattr(taste_run, "run_taste", forbidden)
    target = tmp_path / "target"
    target.mkdir()
    status, result = _build(tmp_path, monkeypatch, frame, chat=chat, options=("--target", str(target), "--taste"))
    assert status != 0 and result["outcome"] == "unresolved", result
    line_result = result["line"]
    assert native_calls and line_result["outcome"] == "unresolved"
    assert "admission" not in line_result and "taste" not in line_result and "selected" not in line_result
    assert "resolve the authored public attachment" in line.do_this(line_result)
    key = contract.PUBLIC_AUTHORITY_PENDING
    app = tmp_path / "run"
    plan = json.loads((app / "semantic.json").read_text())
    assert plan["pending"] == code and [check["id"] for check in plan["checks"]] == [first["id"]]
    pending = line_result[key]
    assert pending["code"] == code and pending["basis"] == plan["authority_basis"]
    folder = app / "line" / "round_00"
    snapshot = json.loads((folder / "contract.json").read_text())
    played = json.loads((folder / "play.json").read_text())
    assert snapshot[key] == played[key] == pending
    assert played["done"] and line_result["semantic_checks"][0]["checks"][0]["probe"] == first["id"]
    logged = json.loads((folder / "calls.jsonl").read_text())
    wire, _ = json.JSONDecoder().raw_decode(logged["request"]["messages"][0]["content"])
    assert {test["witness"]["semantic_probe"] for test in wire["function"]["intent_test"]["derived"]} == {first["id"]}

    copied = tmp_path / "copied"
    shutil.copytree(folder, copied)
    restarted = line.execute_line(copied / "contract.json", tmp_path / "restarted", MODEL, "local", 1,
                                  target=target, taste=True)
    assert restarted["outcome"] == "unresolved" and restarted[key] == pending
    assert "admission" not in restarted and "taste" not in restarted
    monkeypatch.setattr(admission, "admit", real_admit)
    assert admission.main(["admit", str(copied), "--target", str(target)]) != 0
    receipt = json.loads((copied / "admission.json").read_text())
    assert receipt["outcome"] == key and receipt[key] == pending
    assert receipt["contract_digest"] == contract.contract_digest(snapshot)
    assert real_taste(copied, tmp_path / "taste", MODEL)["reason"] == key
    assert admission.place(copied, snapshot, [], target, "test") == (key, "")
    assert list(target.iterdir()) == []


def test_duplicate_identity_remains_a_global_public_refusal(tmp_path, monkeypatch):
    frame = _frame([-6], 1, name="offset", mode="call")
    frame["probes"].append({**frame["probes"][0], "execution": {}})
    calls = _capture_line(monkeypatch)
    status, result = _build(tmp_path, monkeypatch, frame)
    assert status != 0 and result["stage"] == "semantic" and not calls
    assert result["residuals"][0]["finding"]["code"] == "semantic_seat:duplicate_probe"


def test_form_and_public_attachment_have_separate_authority(tmp_path, capsys):
    brief = tmp_path / "brief.json"
    frame = _frame([-6], 1, name="offset", mode="call")
    brief.write_text(json.dumps({**_spec(), "form": {}, "semantic": frame}))
    run = tmp_path / "run"
    status = contract.main(["--model", MODEL, "build", str(brief), "--out", str(run)])
    assert status != 0 and not run.exists()
    assert "build:form:ambiguous_authority" in capsys.readouterr().out


@pytest.mark.parametrize("failure, code", [("binding", "project:semantic_probe_unsupported"),
                                            ("descriptor", "semantic_public:seat")])
def test_project_observes_legal_sibling_then_returns_scoped_inapplicability(world, monkeypatch, failure, code):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Public project observations require Detective's sandbox")
    source, root, responses, _requests, invoke = world
    source.write_text(BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd.")
    scripted_selection(monkeypatch)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    frame = _frame(["semantic-only-input"], 20, name="measure", mode="project")
    first = frame["probes"][0]
    execution = {"name": "measure", "args": [], "kwargs": {"not_text": "irrelevant"}}
    if failure == "descriptor":
        execution.pop("args")
    frame["probes"].append({**first, "id": "extra", "execution": execution})
    authored = root.parent / "semantic.json"
    authored.write_text(json.dumps(frame))

    status, result = invoke("--semantic-contract", str(authored), "--taste", budget=0)
    assert status != 0 and result["code"] == code and "delivery" not in result
    receipt = read_report(root, 0)["semantic"]
    [observed] = receipt["measurements"]
    assert observed["standing"] == "passed" and observed["probe"] == first["id"]
    assert receipt["preparation"]["pending"] == code

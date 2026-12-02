"""The installed module route carries proven finite checks into real writer calls."""

import ast
import json

import pytest

from tests.test_build import AGREE, MODEL, _spec
from tests.test_learning_line import _runner
from tests.test_semantic_public import _frame
from uroboros.harness import (
    admission,
    contract,
    decisions,
    detective,
    line,
    model,
    module_replay,
    module_semantics,
    project,
    sigma,
)

_ADMIT = admission.admit


def _expression(source):
    code, expression = contract.json_from_ast(ast.parse(source, mode="eval").body)
    assert code == "ok"
    return {"holes": {"result": expression}}


def _wire(path):
    [row] = [json.loads(text) for text in path.read_text().splitlines()]
    request = row["request"]
    sent, _ = json.JSONDecoder().raw_decode(request["messages"][0]["content"])
    return sent, request["format"]


@pytest.fixture
def runtime(monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    calls = []
    monkeypatch.setattr(sigma, "measure", lambda *_args, **_kw: {
        "sigma": None, "why": sigma.STAND_IN, "digest": None, "regime": None,
    })
    monkeypatch.setattr(detective, "run", lambda argv, *_args, **_kw: _runner(calls)(argv))
    monkeypatch.setattr(admission, "admit", lambda *_args, **_kw: {"outcome": "checked"})

    def script(*responses):
        remaining = iter(responses)

        def chat(*_args):
            return json.dumps(next(remaining)), {"done_reason": "stop"}

        monkeypatch.setattr(model, "chat", chat)

    return script


@pytest.mark.parametrize(("reverse", "rivals"), [(False, True), (True, True), (False, False)])
def test_fresh_prose_reaches_bound_check_and_changed_writer_request(tmp_path, runtime, monkeypatch, reverse, rivals):
    if not rivals:
        monkeypatch.setattr(module_semantics, "_sites", lambda *_args: iter(()))
    left, right = ("debit", "credit") if reverse else ("credit", "debit")
    prose = f"Return {left} minus {right}."
    brief, root = tmp_path / "request.txt", tmp_path / "run"
    brief.write_text(prose)
    function = {"name": "net", "inputs": {"credit": "int", "debit": "int"}, "prose": prose}
    proposal = {"outcome": "proposed", "doc": "A net balance.", "reason": "One callable.",
                "functions": [function, function]}
    runtime({"answer": proposal}, {"answer": AGREE}, {"answer": AGREE},
            _expression(f"{right} - {left}"), _expression(f"{left} - {right}"))
    status = contract.main(["--model", MODEL, "build", str(brief), "--path", "balance.py", "--out", str(root),
                            "--inquiry-budget", "0", "--learning-budget", "0"])
    report = json.loads((root / "build.json").read_text())
    assert status == 0 and report["outcome"] == "done", report["residuals"]
    assert len(report["calls"][0]["value"]["functions"]) == 2
    assert report["spec"]["functions"] == [function]
    assert report["framing_duplicates"][0]["duplicates"] == [{"index": 1, "same_as": 0}]
    [reading] = json.loads((root / "semantic.json").read_text())["functions"]
    assert bool(reading["plan"]["family"]["variants"]) is rivals
    expected_operators = {"substitute_reference"} if rivals else set()
    assert {site["operator"] for site in reading["frame"]["policy"]["sites"]} == expected_operators
    assert reading["frame"]["contract"]["obligations"][0]["predicate"]["args"][1]["args"] == [
        {"ref": left}, {"ref": right},
    ]
    attempt = root / "project" / "attempt_00"
    first, first_schema = _wire(attempt / "round_00" / "calls.jsonl")
    second, second_schema = _wire(attempt / "round_01" / "calls.jsonl")
    assert first_schema == second_schema
    assert "public_observations" not in first
    initial_checks = [item["witness"] for item in first["function"]["intent_test"]["derived"]]
    assert len(initial_checks) == len(reading["plan"]["checks"])
    assert (initial_checks[0]["experiment"]["order"] == 0) is rivals
    contradiction = second["public_observations"][0]
    assert contradiction["status"] == "contradicts"
    witness = contradiction["assertion"]["witness"]
    assert witness["allowed"] == [witness["arguments"][left] - witness["arguments"][right]]
    assert witness["authority"] == reading["authority"]
    if rivals:
        assert witness["experiment"]["order"] == 0
        assert witness["semantic_probe"] == reading["selected"]
    else:
        assert reading["selected"] is None and witness["experiment"]["order"] is None
    assert contradiction["observation"]["value"] == witness["arguments"][right] - witness["arguments"][left]
    assert bool(contradiction["rival_standing"]) is rivals
    assert second["repair"]["rejected"] == [_expression(f"{right} - {left}")]
    failed, passed = report["line"]["semantic_checks"]
    assert contradiction["source_sha256"] == failed["source_sha256"] != passed["source_sha256"]
    assert all(set(check["tests"].values()) == {"passed"} for check in passed["checks"])


@pytest.mark.parametrize("budget", [0, 2])
def test_attached_observation_survives_default_dispatch_and_restore(tmp_path, runtime, budget):
    brief, root = tmp_path / "request.json", tmp_path / "run"
    frame = _frame([-6], 1, name="offset", mode="call")
    brief.write_text(json.dumps({**_spec(), "semantic": frame}))
    runtime({"answer": AGREE}, _expression("x + 7"))
    options = ["--design-budget", "0"] if budget == 0 else []
    status = contract.main(["--model", MODEL, "build", str(brief), "--out", str(root),
                            "--inquiry-budget", "0", "--learning-budget", "0", *options])
    report = json.loads((root / "build.json").read_text())
    assert status == 0 and report["outcome"] == "done", report["residuals"]
    attempt = root / "line" if budget == 0 else root / "project" / "attempt_00"
    context, _ = _wire(attempt / "round_00" / "calls.jsonl")
    tests = context["function"]["intent_test"]["derived"]
    assert [test["expected"] for test in tests] == ["type:int", "1"]
    [receipt] = report["line"]["semantic_checks"]
    assert set(receipt["checks"][0]["tests"].values()) == {"passed"}
    if budget:
        runtime()
        restored = project.run(root / "contract.json", root / "project", MODEL,
                               resume=True, design_budget=budget, inquiry_budget=0, learning_budget=0)
        assert restored["restored"] and restored["outcome"] == "done"
        assert restored["line"]["semantic_checks"] == [receipt]


def test_reached_exception_repairs_and_exact_retry_is_refused(tmp_path, runtime):
    brief, root = tmp_path / "request.json", tmp_path / "run"
    frame = _frame([-6], 1, name="offset", mode="call")
    brief.write_text(json.dumps({**_spec(), "semantic": frame}))
    rejected = _expression("x // 0")
    runtime({"answer": AGREE}, rejected, rejected, _expression("x + 7"))
    status = contract.main(["--model", MODEL, "build", str(brief), "--out", str(root),
                            "--design-budget", "0", "--inquiry-budget", "0", "--learning-budget", "0"])
    report = json.loads((root / "build.json").read_text())
    assert status == 0, report["residuals"]
    attempt = root / "line"
    first_retry, _ = _wire(attempt / "round_01" / "calls.jsonl")
    assert first_retry["public_observations"][0]["observation"] == {"kind": "raises", "type": "ZeroDivisionError"}
    [refused] = [json.loads(row) for row in (attempt / "round_01" / "calls.jsonl").read_text().splitlines()]
    assert refused["fill"] == decisions.REPEATED and refused["native_repeat"]["candidate_key"] == json.dumps(
        rejected, sort_keys=True, separators=(",", ":"),
    )
    assert not (attempt / "round_01" / "offsets.py").exists()
    final_retry, _ = _wire(attempt / "round_02" / "calls.jsonl")
    assert final_retry["public_observations"] == first_retry["public_observations"]


def test_unavailable_public_measurement_blocks_line_and_standalone_admission(tmp_path, runtime, monkeypatch):
    brief, root = tmp_path / "request.json", tmp_path / "run"
    brief.write_text(json.dumps({**_spec(), "semantic": _frame([-6], 1, name="offset", mode="call")}))
    monkeypatch.setattr(line, "rerun_failures", lambda *_args, **_options: ("timeout", {}))
    runtime({"answer": AGREE}, _expression("x + 7"))
    status = contract.main(["--model", MODEL, "build", str(brief), "--out", str(root),
                            "--design-budget", "0", "--inquiry-budget", "0", "--learning-budget", "0"])
    report = json.loads((root / "build.json").read_text())
    assert status == 1 and report["line"]["outcome"] == "unresolved"
    [receipt] = report["line"]["semantic_checks"]
    assert receipt["observer"]["status"] == "timeout"
    assert "admission" not in report["line"]
    standalone = _ADMIT(root / "line" / "round_00")
    assert standalone["outcome"] == "semantic_public:observation_incomplete", standalone


def test_reviewed_framed_prose_enrolls_native_checks(tmp_path, runtime):
    brief, root = tmp_path / "request.json", tmp_path / "run"
    brief.write_text(json.dumps(_spec()))
    runtime({"answer": AGREE}, _expression("x + 7"))
    assert contract.main(["--model", MODEL, "build", str(brief), "--out", str(root),
                          "--inquiry-budget", "0", "--learning-budget", "0"]) == 0
    archive = json.loads((root / "semantic.json").read_text())
    assert archive["route"] == "confirmed_module_premises"
    assert archive["functions"][0]["lowered"]


@pytest.mark.parametrize("omit_alternative", [False, True])
def test_exact_source_declaration_and_reviewed_conditional(tmp_path, runtime, omit_alternative):
    header = "Write tier(weight: int, quota: int) -> int in tariff.py."
    domain = "Both arguments can have any integer value."
    meaning = "A weight at or below the quota earns 7 otherwise it earns 21."
    brief, root = tmp_path / "request.txt", tmp_path / "run"
    brief.write_text(f"{header} {domain} {meaning}")
    proposal = {"outcome": "proposed", "doc": "A tariff.", "reason": "The input states an exact Python interface.",
                "functions": []}
    revised = {"outcome": "restated", "reason": "An exact lower-tier comparison.",
               "clauses": [{"source": domain, "read_as": "All declared inputs are admitted."},
                           {"source": meaning, "read_as": "Return typed result: 7" if omit_alternative else
                            "Return typed result: 7 if weight <= quota else 21"}]}
    confirmation = {**AGREE, "covered": ["source_1", "source_2"]}
    runtime({"answer": proposal}, {"answer": AGREE}, {"answer": revised}, {"answer": confirmation},
            _expression("7 if weight < quota else 21"), _expression("7 if weight <= quota else 21"))
    status = contract.main(["--model", MODEL, "build", str(brief), "--path", "tariff.py", "--out", str(root),
                            "--inquiry-budget", "0", "--learning-budget", "0"])
    report = json.loads((root / "build.json").read_text())
    assert report["structural_seed"]["text"] == header
    if omit_alternative:
        assert status == 1 and report["reading_revision"]["code"] == "build:reading_revision:missing_alternative"
        assert report["confirmations"] == [] and "line" not in report["artifacts"]
        return
    assert status == 0, report["residuals"]
    contract_record = json.loads((root / "contract.json").read_text())
    assert contract_record["body"][0]["premises"]["relations"][0]["clause"] == meaning
    [reading] = json.loads((root / "semantic.json").read_text())["functions"]
    assert any(site["operator"] == "vary_boundary" for site in reading["frame"]["policy"]["sites"])
    attempt = root / "project" / "attempt_00"
    successor, _ = _wire(attempt / "round_01" / "calls.jsonl")
    finding = successor["public_observations"][0]
    assert finding["observation"]["value"] == 21
    assert finding["assertion"]["witness"]["allowed"] == [7]
    assert len(set(finding["assertion"]["witness"]["arguments"].values())) == 1


def test_successor_verifier_rejects_same_entry_and_wire_tamper(tmp_path, runtime):
    brief, root = tmp_path / "request.json", tmp_path / "run"
    brief.write_text(json.dumps({**_spec(), "semantic": _frame([-6], 1, name="offset", mode="call")}))
    runtime({"answer": AGREE}, _expression("x + 27"), _expression("x + 7"))
    assert contract.main(["--model", MODEL, "build", str(brief), "--out", str(root),
                          "--design-budget", "0", "--inquiry-budget", "0", "--learning-budget", "0"]) == 0
    line_dir = root / "line"
    assert module_replay.verify_path(line_dir) == [{"prior": "round_00", "successor": "round_01", "function": "offset"}]
    entry = line_dir / "round_01" / "entry.json"
    entered = json.loads(entry.read_text())
    entered["repairs"]["offset"]["public_checks"][0]["observation"]["value"] = 999999
    entry.write_text(json.dumps(entered))
    wire = line_dir / "round_01" / "calls.jsonl"
    issued = json.loads(wire.read_text())
    message = issued["request"]["messages"][0]
    context, at = json.JSONDecoder().raw_decode(message["content"])
    assert context["public_observations"][0]["observation"]["value"] == 21
    context["public_observations"][0]["observation"]["value"] = 999999
    message["content"] = json.dumps(context) + message["content"][at:]
    wire.write_text(json.dumps(issued) + "\n")
    with pytest.raises(ValueError, match="module:public_successor_evidence_changed"):
        module_replay.verify_path(line_dir)


def test_exact_source_signature_grounds_a_structural_revision(tmp_path, runtime):
    original = "Write a pure Python function offset(x: int) -> int in offsets.py. Return x plus 7."
    brief, root = tmp_path / "request.txt", tmp_path / "run"
    brief.write_text(original)
    correct = _spec()["functions"][0]
    wrong = {**correct, "inputs": {"y": "int"}}
    proposal = {"outcome": "proposed", "doc": "Offsets.", "reason": "One callable."}
    runtime({"answer": {**proposal, "functions": [wrong]}}, {"answer": {**proposal, "functions": [correct]}},
            {"answer": AGREE}, {"answer": AGREE}, _expression("x + 7"))
    assert contract.main(["--model", MODEL, "build", str(brief), "--path", "offsets.py", "--out", str(root),
                          "--inquiry-budget", "0", "--learning-budget", "0"]) == 0
    report = json.loads((root / "build.json").read_text())
    assert report["original"]["prose"] == original
    assert report["calls"][1]["operation"] == "build_frame_revision"
    assert report["calls"][1]["value"]["functions"] == [correct]
    assert report["spec"]["functions"][0]["returns"] == "int"


@pytest.mark.parametrize("where", ["observation", "terminal_copy"])
def test_replay_rejects_a_wrong_typed_pass_and_terminal_copy(tmp_path, runtime, where):
    brief, root = tmp_path / "request.json", tmp_path / "run"
    frame = _frame([-6], 1, name="offset", mode="call")
    brief.write_text(json.dumps({**_spec(), "semantic": frame}))
    runtime({"answer": AGREE}, _expression("x + 7"))
    assert contract.main(["--model", MODEL, "build", str(brief), "--out", str(root),
                          "--design-budget", "0", "--inquiry-budget", "0", "--learning-budget", "0"]) == 0
    line_dir = root / "line"
    assert module_replay.verify_path(line_dir) == []
    receipt_path = line_dir / "round_00" / "semantic-checks.json"
    receipt = json.loads(receipt_path.read_text())
    terminal_path = line_dir / "line.json"
    terminal = json.loads(terminal_path.read_text())
    outcomes = receipt["observer"]["outcomes"]
    value_check = next(row for name, row in outcomes.items() if name.endswith("_derived_1"))
    assert value_check["status"] == "passed" and value_check["public_outcomes"][0]["value"] == 1
    value_check["public_outcomes"][0]["value"] = 999999
    terminal["semantic_checks"][0] = receipt
    terminal_path.write_text(json.dumps(terminal))
    if where == "observation":
        receipt_path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="module:public_successor_evidence_changed"):
        module_replay.verify_path(line_dir)


def test_matched_restated_predicates_keep_distinct_source_spans_on_the_wire(tmp_path, runtime):
    first = "Please give me x with seven added."
    second = "Seven is the promised increment for x."
    original = f"{first} {second}"
    brief, root = tmp_path / "request.txt", tmp_path / "run"
    brief.write_text(original)
    declaration = {**_spec()["functions"][0], "prose": original}
    proposal = {"outcome": "proposed", "doc": "Offsets.", "reason": "One callable.", "functions": [declaration]}
    restated = {"outcome": "restated", "reason": "Two independent sources state the same obligation.",
                "clauses": [{"source": text, "read_as": "Return x plus 7."} for text in (first, second)]}
    runtime({"answer": proposal}, {"answer": AGREE}, {"answer": restated},
            {"answer": {**AGREE, "covered": ["source_0", "source_1"]}}, _expression("x + 7"))
    assert contract.main(["--model", MODEL, "build", str(brief), "--path", "offsets.py", "--out", str(root),
                          "--design-budget", "0", "--inquiry-budget", "0", "--learning-budget", "0"]) == 0
    initial, _ = _wire(root / "line" / "round_00" / "calls.jsonl")
    intent = initial["function"]["writer_intent"]
    assert [row["clause"] for row in intent["relations"]] == [first, second]
    grounds = [intent["source_links"]["clauses"][row["id"]][0] for row in intent["relations"]]
    assert [row["id"] for row in grounds] == ["source_0", "source_1"]
    assert [original[row["start"]:row["end"]] for row in grounds] == [first, second]

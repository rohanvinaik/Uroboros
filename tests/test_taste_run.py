"""The optional taste path keeps behavior proof and design improvement independent.

Tests run the public orchestrator, real contract.play, local call decoding and
admission. Only external model transport and Detective subprocesses are replaced;
their scripts use the actual CLI argument and payload contracts. These tests
establish routing and isolation, not Detective's or a model's measured ability.
"""

import json
import shlex
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from tests.test_harness import _written_contract
from uroboros.harness import (
    admission,
    contract,
    detective,
    local_calls,
    premises,
    taste_run,
)

MODEL = contract.DEFAULT_MODEL
REGION = "unit.py::polarity"


def source_contract():
    """Intent fixes both outcomes over the integer domain, independently confirmed."""
    source = _written_contract()
    source["body"][0]["premises"] = {
        "status": "proposed",
        "authored": {"kind": "person", "model": None, "call": "test-author"},
        "inputs": {"clause_sign": "int", "prefix_code": "str"},
        "results": ["returns:'positive'", "returns:'negative'"],
        "rules": [
            {"id": "positive", "when": [["clause_sign", ">", 0]], "then": "returns:'positive'", "clause": "Positive signs are positive"},
            {"id": "negative", "when": [["clause_sign", "<=", 0]], "then": "returns:'negative'", "clause": "Other signs are negative"},
        ],
    }
    code, source = premises.confirm(source, "polarity", "test teacher", {"kind": "person", "model": None, "call": "test-teacher"})
    assert code == "confirmed"
    return source


def row(**updates):
    result = {
        "region": REGION, "verdict": "CONSTRUCTIVE", "reason": "no_template",
        "status": "pinned", "clean": "not_clean", "template": None,
        "gate": None, "judgment": None, "unmeasured": [],
        "smells": [{"lens": "complexity", "detail": "measured branching burden"}],
    }
    return {**result, **updates}


def clean_row():
    return row(verdict="SILENT", reason="silent", clean="clean", smells=[])


def plan_payload(read):
    reads = [] if read is None else [read]
    return {"kind": "plan", "regions": len(reads), "funded": [r for r in reads if r["reason"] == "funded"], "excluded": [r for r in reads if r["reason"] != "funded"]}


class Engine:
    """A deterministic CLI script, with files that real play/admission consume."""

    def __init__(self, before=None, after=None, verification=None):
        self.before = row() if before is None else before
        self.after = clean_row() if after is None else after
        self.verification = {"verdict": "PRESERVED"} if verification is None else verification
        self.calls = []
        self.judgments = {}
        self.plan_override = False
        self.plan_result = None
        self.fail_certification = False
        self.admission_missing_label = False
        self.proofs = {}

    def __call__(self, argv, cwd):
        cwd = Path(cwd)
        self.calls.append((list(argv), cwd))
        verb = argv[0]
        result = {"exit": 0, "stderr": f"complete stderr for {verb}", "ledger": {}, "sandbox": "stand_in"}
        if verb == "plan":
            assert "--json" in argv and argv[-2:] == ["--project-root", str(cwd)]
            if self.plan_override:
                return {**result, "payload": self.plan_result, "stdout": json.dumps(self.plan_result)}
            read = deepcopy(self.after if cwd.name == "candidate" else self.before)
            if cwd in self.judgments:
                disposition = self.judgments[cwd]
                read.update(judgment=disposition, reason="judged_leave" if disposition == "leave" else "no_template")
            payload = plan_payload(read)
        elif verb == "flag":
            assert argv[1] == REGION and "--style" in argv
            disposition = "leave" if "--leave" in argv else "proceed"
            self.judgments[cwd] = disposition
            payload = {"verdict": "RECORDED", "kind": "style_judgment", "region": REGION, "disposition": disposition}
        elif verb == "receipt":
            assert argv[1] == REGION
            self.proofs[cwd] = {str(p.relative_to(cwd)): p.read_bytes() for p in (cwd / "tests").rglob("*") if p.is_file()}
            receipt = {"proof_status": "passed", "functionally_complete": True, "original_source": (cwd / "unit.py").read_text()}
            Path(argv[argv.index("-o") + 1]).write_text(json.dumps(receipt))
            payload = None
        elif verb == "verify-rewrite":
            assert argv[2] == REGION and "--json" in argv and "--learn" in argv
            receipt = json.loads(Path(argv[1]).read_text())
            assert receipt["original_source"] != (cwd / "unit.py").read_text()
            assert self.proofs[cwd] == {str(p.relative_to(cwd)): p.read_bytes() for p in (cwd / "tests").rglob("*") if p.is_file()}
            payload = self.verification
            result["exit"] = 0 if isinstance(payload, dict) and payload.get("verdict") == "PRESERVED" else 1
        elif verb == "regime":
            payload = {"decision": {"verb": verb, "code": "clean", "step": {"kind": "done"}}}
        elif verb == "audit":
            if "--check" in argv:
                assert argv == ["audit", REGION, "--check", "--two-sign", "--project-root", str(cwd.resolve())]
                assert (cwd / "unit.py").is_file() and (cwd / "tests/test_unit.py").is_file()
                payload = {
                    "function": REGION, "exit_code": 0, "exit_causes": [],
                    "gate": {"exit": 0, "strict": False, "causes": [], "spec_gap": False, "measurement_incomplete": False},
                }
            else:
                payload = {"decision": {"verb": verb, "code": "continue", "step": {"kind": "run", "argv": ["converge", REGION]}}}
        elif verb == "converge":
            digests = detective.definition_digests(cwd, "unit.py", [REGION], detective.engine())
            assert digests is not None
            digest = digests[REGION]
            if not self.admission_missing_label:
                labels = cwd / "tests/detective/certificates.json"
                labels.parent.mkdir(parents=True, exist_ok=True)
                labels.write_text(json.dumps({REGION: {"standing": "complete", "function_digest": digest}}))
            step = {"kind": "stop"} if self.fail_certification else {"kind": "done"}
            payload = {"written_path": None, "function_digest": digest, "decision": {"verb": verb, "code": "settled", "step": step, "final": f"FINAL {REGION}: COMPLETE in scripted regime"}}
        elif verb == "doctor":
            payload = {"kind": "doctor", "note": "scripted certification refusal"}
        else:
            raise AssertionError(f"unexpected CLI call {argv}")
        return {**result, "payload": payload, "stdout": json.dumps(payload)}


class Chat:
    """Separate decoded choice and typed writer replies over the real model wire."""

    def __init__(self, source, disposition="proceed", change="body"):
        self.source = source
        self.disposition = disposition
        self.change = change
        self.calls = []

    def __call__(self, endpoint, request, timeout, api):
        self.calls.append(deepcopy(request))
        if "answer" in request["format"].get("properties", {}):
            reply = {"answer": {"disposition": self.disposition, "reason": "The supplied lens supports a bounded attempt."}}
        else:
            node = self.source["body"][0]
            original = node["code"][0]["value"]
            code = [
                {"_type": "If", "test": original["test"], "body": [{"_type": "Return", "value": original["body"]}], "orelse": []},
                {"_type": "Return", "value": original["orelse"]},
            ]
            reply = {"signature": deepcopy(node["signature"]), "code": code}
            if self.change == "none":
                reply["code"] = deepcopy(node["code"])
            elif self.change == "signature":
                reply["signature"]["args"]["args"][1]["arg"] = "different_name"
            elif self.change == "import":
                reply["imports"] = [{"_type": "Import", "names": [{"name": "math", "asname": None}]}]
            elif self.change == "malformed":
                return "not JSON", {"done_reason": "stop"}
        return json.dumps(reply), {"done_reason": "stop", "eval_count": 17}


@pytest.fixture
def scripted_admission(monkeypatch):
    """Run admission's current audit through the deterministic CLI boundary."""
    engine = Engine()
    monkeypatch.setattr(detective, "run", lambda argv, cwd, _eng: engine(argv, cwd))


@pytest.fixture
def baseline(tmp_path, scripted_admission):
    source = source_contract()
    input_path = tmp_path / "input.json"
    input_path.write_text(json.dumps(source))
    played = tmp_path / "played"
    engine = Engine()
    result = contract.play(input_path, played, MODEL, runner=lambda argv: engine(argv, played))
    assert result["done"] is True, result
    admitted = admission.admit(played)
    assert admitted["outcome"] == "checked", admitted
    assert admitted["current_audit"]["runs"][REGION]["gate"]["exit"] == 0
    return played, source


def snapshot(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def run_case(tmp_path, baseline, engine=None, chat=None, **kwargs):
    played, source = baseline
    engine = engine or Engine()
    chat = chat or Chat(source)
    original = snapshot(played)
    result = taste_run.run_taste(played, tmp_path / "taste", MODEL, runner=engine, chat=chat, **kwargs)
    assert snapshot(played) == original
    return result, engine, chat


def test_rewrite_is_preserved_recertified_and_admitted_without_touching_baseline(tmp_path, baseline):
    result, engine, chat = run_case(tmp_path, baseline)
    assert result["outcome"] == "improved", result
    assert result["admission"]["outcome"] == "checked"
    assert result["admission"]["current_audit"]["runs"][REGION]["gate"]["exit"] == 0
    selected = Path(result["selected"])
    assert selected != baseline[0] and selected.is_dir()
    assert admission.admit(selected)["outcome"] == "checked"
    assert len(chat.calls) == 1
    assert [argv[0] for argv, _ in engine.calls].count("receipt") == 1
    assert all("--budget" not in argv for argv, _ in engine.calls)
    assert result["regions"][0]["after"]["clean"] == "clean"
    captures = list((tmp_path / "taste").glob("cli_*.json"))
    assert captures
    for path in captures:
        saved = json.loads(path.read_text())
        assert path.with_suffix(".stderr").read_text() == saved["result"]["stderr"]
        assert path.with_suffix(".stdout").read_text() == saved["result"]["stdout"]


@pytest.mark.parametrize("disposition, expected, calls", [("leave", "unchanged", 1), ("proceed", "improved", 2)])
def test_ambiguity_uses_separate_choice_and_current_style_ledger(tmp_path, baseline, disposition, expected, calls):
    engine = Engine(before=row(verdict="AMBIGUOUS", reason="escalated"))
    chat = Chat(baseline[1], disposition=disposition)
    result, engine, chat = run_case(tmp_path, baseline, engine, chat)
    assert result["outcome"] == expected, result
    item = result["regions"][0]
    assert item["independence"] == "independent"
    assert item["writer_identities"] == {"known": [], "unknown": None}
    assert item["choice"]["identity"]["call"].startswith("taste-choice:")
    assert item["choice"]["request"] and item["choice"]["records"]
    assert item["after_choice"]["judgment"] == disposition
    assert len(chat.calls) == calls
    assert sum(argv[0] == "flag" for argv, _ in engine.calls) == 1


@pytest.mark.parametrize("verdict, expected", [
    ("CHANGED", "behavior_changed"), ("UNREVIEWED", "behavior_unreviewed"),
    ("ABSTAIN", "verification_abstained"), ("STALE_RECEIPT", "receipt_stale"),
    ("BASIS_MOVED", "basis_moved"), ("INVALID_RECEIPT", "receipt_invalid"),
])
def test_preservation_endings_keep_certified_delivery(tmp_path, baseline, verdict, expected):
    result, _, _ = run_case(tmp_path, baseline, Engine(verification={"verdict": verdict}))
    assert result["outcome"] == "unchanged"
    assert result["selected"] == str(baseline[0])
    assert result["regions"][0]["outcome"] == expected
    assert "admission" not in result


@pytest.mark.parametrize("payload, expected", [(None, "plan_invalid"), ({}, "plan_invalid"), ([], "plan_invalid"), ({"kind": "plan"}, "plan_rows_missing"), (plan_payload(None), "plan_empty")])
def test_missing_malformed_and_empty_plans_have_distinct_results(tmp_path, baseline, payload, expected):
    engine = Engine()
    engine.plan_override, engine.plan_result = True, payload
    result, engine, chat = run_case(tmp_path, baseline, engine)
    assert result["reason"] == expected
    assert result["outcome"] == ("unchanged" if expected == "plan_empty" else "unavailable")
    assert len(engine.calls) == 1 and not chat.calls


@pytest.mark.parametrize("read", [
    clean_row(), row(status="pinned stale"), row(status="unpinned"),
    row(verdict="AMBIGUOUS", reason="escalated", status="pinned unverified"),
    row(verdict="DESTRUCTIVE", reason="fenced"), row(reason="over_budget"),
    row(reason="no_gate"), row(unmeasured=["purity"]),
])
def test_exclusions_remain_visible_without_model_calls(tmp_path, baseline, read):
    result, engine, chat = run_case(tmp_path, baseline, Engine(before=read))
    assert result["outcome"] == "unchanged"
    assert result["regions"][0]["initial"] == read
    assert not chat.calls
    assert all(argv[0] == "plan" for argv, _ in engine.calls)


@pytest.mark.parametrize("change, expected", [("signature", "contract_change"), ("import", "contract_change"), ("none", "unchanged_reply"), ("malformed", "rewrite:incomplete")])
def test_rewrite_cannot_broaden_contract_or_retry_unchanged_body(tmp_path, baseline, change, expected):
    result, engine, chat = run_case(tmp_path, baseline, chat=Chat(baseline[1], change=change))
    assert result["outcome"] == "unchanged", result
    assert result["regions"][0]["outcome"] == expected, result
    assert len(chat.calls) == 1
    assert not any(argv[0] == "verify-rewrite" for argv, _ in engine.calls)


@pytest.mark.parametrize("disposition, expected", [("refund", "improved"), ("parity", "improved"), ("regression", "budget_regression"), ("unmeasurable", "budget_unmeasurable"), (None, "budget_missing")])
def test_named_template_keeps_its_paired_budget_obligation(tmp_path, baseline, disposition, expected):
    before = row(reason="funded", template="hoist_invariant", gate="receipt + verify-rewrite + paired budget")
    verification = {"verdict": "PRESERVED"}
    if disposition is not None:
        verification["budget"] = {"disposition": disposition}
    result, engine, _ = run_case(tmp_path, baseline, Engine(before=before, verification=verification))
    assert result["regions"][0]["outcome"] == expected
    assert result["outcome"] == ("improved" if expected == "improved" else "unchanged")
    assert any(argv[0] == "verify-rewrite" and "--budget" in argv for argv, _ in engine.calls)


def test_no_after_read_never_becomes_improved(tmp_path, baseline):
    engine = Engine()
    actual = engine.__call__
    def runner(argv, cwd):
        result = actual(argv, cwd)
        return {**result, "payload": plan_payload(None)} if argv[0] == "plan" and cwd.name == "candidate" else result
    result, _, _ = run_case(tmp_path, baseline, runner)
    assert result["regions"][0]["outcome"] == "after_missing"
    assert result["selected"] == str(baseline[0])


@pytest.mark.parametrize("failure, expected", [("fail_certification", "not_certified"), ("admission_missing_label", "admission:label_missing:unit.py::polarity")])
def test_candidate_must_recertify_and_pass_real_admission(tmp_path, baseline, failure, expected):
    engine = Engine()
    setattr(engine, failure, True)
    result, _, _ = run_case(tmp_path, baseline, engine)
    assert result["regions"][0]["outcome"] == expected
    assert result["selected"] == str(baseline[0])


def test_uncertified_attempt_can_still_retain_changed_behavior_evidence(tmp_path, baseline):
    verification = {"verdict": "CHANGED", "differences": [{"input": [0, "none"], "old": "negative", "new": "positive"}]}
    engine = Engine(verification=verification)
    engine.fail_certification = True
    result, _, _ = run_case(tmp_path, baseline, engine)
    item = result["regions"][0]
    assert item["outcome"] == "behavior_changed"
    assert item["play"]["done"] is False
    assert item["verification"] == verification
    assert result["selected"] == str(baseline[0]) and "admission" not in result


def test_new_objection_cannot_admit(tmp_path, baseline):
    engine = Engine(after=row(smells=[{"lens": "purity", "detail": "new objection"}]))
    result, _, _ = run_case(tmp_path, baseline, engine)
    assert result["regions"][0]["outcome"] == "new_objection"
    assert result["selected"] == str(baseline[0])


def test_success_payload_with_failed_command_does_not_admit(tmp_path, baseline):
    engine = Engine()
    def runner(argv, cwd):
        result = engine(argv, cwd)
        return {**result, "exit": 3} if argv[0] == "verify-rewrite" else result
    result, _, _ = run_case(tmp_path, baseline, runner)
    assert result["regions"][0]["outcome"] == "verification_failed"
    assert result["selected"] == str(baseline[0])


def test_optional_tool_exception_keeps_delivery_and_full_error(tmp_path, baseline):
    def broken(argv, cwd):
        raise RuntimeError("tool unavailable")
    result, _, _ = run_case(tmp_path, baseline, broken)
    assert result["outcome"] == "unavailable" and result["reason"] == "plan_invalid"
    captured = json.loads(next((tmp_path / "taste").glob("cli_*.json")).read_text())
    assert captured["result"]["error"] == "RuntimeError"
    assert captured["result"]["stderr"] == "tool unavailable"


def test_writer_identity_cannot_confirm_itself(tmp_path, baseline, monkeypatch):
    identity = {"kind": "model", "model": "scripted", "call": "taste-choice:old-writer"}
    (baseline[0] / "calls.jsonl").write_text(json.dumps({"identity": identity}) + "\n")
    def self_choice(*args, **kwargs):
        return {"outcome": "admitted", "identity": identity, "value": {"disposition": "proceed", "reason": "self assertion"}, "request": {}, "records": {}}
    monkeypatch.setattr(local_calls, "ask", self_choice)
    result, engine, chat = run_case(tmp_path, baseline, Engine(before=row(verdict="AMBIGUOUS", reason="escalated")))
    assert result["regions"][0]["outcome"] == "choice_not_independent"
    assert not chat.calls and all(argv[0] == "plan" for argv, _ in engine.calls)


def test_output_must_be_fresh_and_outside_baseline(tmp_path, baseline):
    for out in (baseline[0] / "taste", baseline[0], tmp_path):
        result = taste_run.run_taste(baseline[0], out, MODEL)
        assert result["reason"] == "output_not_fresh"


def test_fixed_template_reports_contract_limit_without_widening(tmp_path, scripted_admission):
    source = source_contract()
    node = source["body"][0]
    node["ast_template"] = {
        "signature": deepcopy(node["signature"]),
        "code": [{"_type": "Return", "value": {"$slot": "expression"}}],
        "choices": {"expression": {"fixed": deepcopy(node["code"][0]["value"]) }},
    }
    input_path = tmp_path / "fixed.json"
    input_path.write_text(json.dumps(source))
    played = tmp_path / "played"
    engine = Engine()
    completed = contract.play(input_path, played, MODEL, runner=lambda argv: engine(argv, played))
    assert completed["done"] is True, completed
    assert admission.admit(played)["outcome"] == "checked"
    result, engine, chat = run_case(tmp_path, (played, source))
    assert result["regions"][0]["outcome"] == "template_fixed"
    assert result["selected"] == str(played)
    assert not chat.calls and all(argv[0] == "plan" for argv, _ in engine.calls)


@pytest.mark.parametrize("gate_failure", [False, True])
def test_existing_target_runs_its_gate_and_restores_failed_rewrite(tmp_path, baseline, monkeypatch, gate_failure):
    """A real temporary target repository exercises placement, gate, and rollback."""
    if detective.engine()["state"] != "ok":
        pytest.skip("Detective certificate store unavailable in this interpreter")
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    target = tmp_path / "target"
    target.mkdir()

    def git(*args):
        return subprocess.run(["git", "-C", str(target), *args], capture_output=True, text=True, check=True).stdout.strip()

    git("init", "-b", "main")
    git("config", "user.name", "Uroboros test")
    git("config", "user.email", "test@example.invalid")
    (target / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n")
    (target / "pyproject.toml").write_text('[tool.pytest.ini_options]\npythonpath = ["."]\n')
    gate = target / "scripts/ci_local.sh"
    gate.parent.mkdir()
    gate.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} -m pytest -p no:cacheprovider\n")
    git("add", ".")
    git("commit", "-m", "Declare test gate")
    placed = admission.admit(baseline[0], target=target)
    assert placed["outcome"] == "admitted", placed
    if gate_failure:
        gate.write_text("#!/bin/sh\nprintf 'reject the trial\\n'\nexit 17\n")
        git("add", "scripts/ci_local.sh")
        git("commit", "-m", "Exercise gate refusal")
    previous, original = git("rev-parse", "HEAD"), (target / "unit.py").read_bytes()
    result, _, _ = run_case(tmp_path, baseline, target=target)
    assert git("status", "--porcelain") == ""
    if gate_failure:
        assert result["outcome"] == "unchanged", result
        assert result["regions"][0]["outcome"] == "admission:gate:17"
        assert git("rev-parse", "HEAD") == previous
        assert (target / "unit.py").read_bytes() == original
    else:
        assert result["outcome"] == "improved", result
        assert result["admission"]["outcome"] == "admitted"
        assert git("rev-parse", "HEAD") != previous
        assert (target / "unit.py").read_bytes() != original
        selected = Path(result["selected"])
        candidate = json.loads((selected / "contract.json").read_text())
        assert candidate["revises"] == contract.contract_digest(baseline[1])
        assert "2 passed" in (selected / "admission_gate.log").read_text()


def _append(path):
    with path.open("a") as handle:
        handle.write("\n# drift\n")


def _crlf(path):
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))


def _sibling(path):
    (path / "tests" / "test_unit_extra.py").write_text("def test_extra():\n    pass\n")


@pytest.mark.parametrize("tampered, step, folder, change", [
    ("tool-edits-module", "verify-rewrite", "preservation", _append),
    ("candidate-drift", "plan", "candidate", _append),
    ("crlf-only", "plan", "candidate", _crlf),
    ("sibling-test-file", "plan", "candidate", _sibling),
])
def test_verdict_cannot_cross_trees(tmp_path, baseline, tampered, step, folder, change):
    """Preservation, the after-read and admission must all concern one module, its tests and its sibling inventory."""
    engine = Engine()

    def runner(argv, cwd):
        result = engine(argv, cwd)
        if (argv[0], cwd.name) == (step, folder):
            change(cwd / "unit.py" if change is not _sibling else cwd)
        return result

    result, _, _ = run_case(tmp_path, baseline, runner)
    item = result["regions"][0]
    assert item["improvement"] == "verified_tree_differs" and item["outcome"] == "verified_tree_differs"
    assert result["outcome"] == "unchanged" and result["selected"] == str(baseline[0])
    trees = item["trees"]
    assert trees["scope"].startswith("module bytes + tests/test_<module>.py bytes")
    assert trees["verified_before"] != trees["candidate"] or trees["verified_before"] != trees["verified_after"]


def test_supported_single_unit_tree_has_no_sibling_python(tmp_path, baseline):
    """The supported path is one module and its intent tests; the sibling inventory is empty and the pass succeeds."""
    result, _, _ = run_case(tmp_path, baseline)
    trees = result["regions"][0]["trees"]
    assert result["outcome"] == "improved"
    assert trees["verified_before"] == trees["verified_after"] == trees["candidate"]
    assert trees["candidate"]["siblings"] == {}

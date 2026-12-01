"""Exercise a checked helper-design revision through the real project command."""

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from tests.test_build import AGREE
from tests.test_module_project import (
    read_report,
    scripted_selection,
    source_choice,
    world,  # noqa: F401 -- shared CLI fixture
)
from tests.test_project_translation import composed_proposal


def test_folio_fee_helper_revision_replans_restores_and_cli_acceptance(
    request, monkeypatch, tmp_path
):
    source, root, responses, requests, invoke = request.getfixturevalue("world")
    source.write_text(
        "Build a Python command folio_fee. Expose fee(text: str) -> int from the importable "
        "module folio_fee. Fee is five times the length of the Python string, including empty "
        "and Unicode strings. Direct call is pure. Use two flat modules. python -m folio_fee "
        "with exactly one argument prints the integer and a newline; wrong arity prints "
        "expected one folio and newline to stderr and exits 2."
    )

    first = composed_proposal()
    first["public"]["name"] = "fee"
    first["public"]["implementation_module"] = "folio_fee"
    first["public"]["behavior"]["steps"][2]["value"] = 5
    first["command"].update(
        module="folio_fee", error_text="expected one folio", error_exit=2
    )
    first["helpers"][0]["implementation_module"] = "width_logic"

    wrong = copy.deepcopy(first)
    wrong["helpers"][0]["implementation_module"] = "folio_width"
    wrong["helpers"][0]["behavior"]["steps"] += [
        {"kind": "integer", "value": 2},
        {"kind": "multiply"},
    ]

    focused = {
        "outcome": "replace",
        "behavior": copy.deepcopy(first["helpers"][0]["behavior"]),
    }
    for choice in (first, wrong):
        responses.extend([choice, AGREE, AGREE, AGREE])
    responses.append(source_choice(source.read_text(),
                                   "Fee is five times the length of the Python string, including empty and Unicode strings."))
    responses.extend([focused, AGREE, AGREE, AGREE])
    assert len(responses) == 13

    line_calls = scripted_selection(
        monkeypatch,
        selected_expression="len(text)",
        measure_expression="width(text) * 5",
        decompose_first=True,
    )

    status, delivered = invoke("--learning-budget", "1", budget=2)
    assert status == 0 and delivered["code"] == "project:checked", delivered

    rejected, tried = read_report(root, 1), read_report(root, 2)
    assert rejected["code"] == "project:design_contradicts_parent"
    receipt = rejected["design_learning"]
    [question] = receipt["questions"]
    observed = receipt["points"][question["point"]]
    assert observed["parent"]["status"] == observed["candidate"]["status"] == "observed"
    assert observed["parent"]["outcome"] != observed["candidate"]["outcome"]
    assert receipt["witness"]["candidate"] == observed["candidate"]["outcome"]
    assert receipt["witness"]["judgment"]["verdict"].startswith("contradicts:")
    semantic = rejected["semantic_epoch"]
    assert semantic["action"] == "retain_incumbent"
    assert semantic["evidence"]["lost"] == [receipt["witness"]["call"]]
    assert semantic["evidence"]["adopted"] == receipt["parent"]

    next_prompt = json.loads(requests[9]["messages"][0]["content"])
    assert next_prompt["target"] == "width"
    assert next_prompt["checked_point"]["input"] == receipt["witness"]["call"]
    assert next_prompt["checked_point"]["retained_rule"] == receipt["retained_rule"]
    assert next_prompt["checked_point"]["semantic_action"] == {
        "action": "retain_incumbent", "basis": semantic["epoch"]["basis"],
    }
    assert next_prompt["checked_point"]["observed"] == {
        "parent": observed["parent"]["outcome"],
        "candidate": observed["candidate"]["outcome"],
    }
    assert "behavior" not in next_prompt["declaration"]["helpers"][0]
    assert next_prompt["declaration"]["public"] == wrong["public"]

    calls = json.loads((root / "design_02" / "calls.json").read_text())
    assert calls[0]["operation"] == "project_checked_design_revision"

    [point] = tried["design_learning"]["points"]
    assert point["origin"] == "retained" and point["status"] == "same_outcome"
    assert tried["integration"]["code"] == "project:integration_checked"
    assert tried["translation"]["layout"]["width"] == "folio_width"

    package = Path(delivered["delivery"])
    stems = {p.stem for p in package.glob("*.py")}
    assert stems == {"folio_fee", "folio_width"}

    def run_cli(*args):
        done = subprocess.run(
            [sys.executable, "-B", "-m", "folio_fee", *args],
            check=False,
            cwd=package,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        return {
            "args": list(args),
            "stdout": done.stdout,
            "stderr": done.stderr,
            "returncode": done.returncode,
        }

    records = []
    for text in ("héllo😀", ""):
        record = run_cli(text)
        assert record["returncode"] == 0, record
        assert record["stdout"] == f"{5 * len(text)}\n" and record["stderr"] == ""
        records.append(record)
    for args in ((), ("a", "b")):
        record = run_cli(*args)
        assert record["returncode"] == 2, record
        assert record["stdout"] == "" and record["stderr"] == "expected one folio\n"
        records.append(record)
    (tmp_path / "acceptance.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2)
    )

    assert len(requests) == 13 and len(line_calls) == 2
    status, restored = invoke("--resume", "--learning-budget", "1", budget=2)
    assert status == 0 and restored == {**delivered, "restored": True}
    assert len(requests) == 13 and len(line_calls) == 2

    report_path = root / "design_01" / "report.json"
    rejected["semantic_epoch"]["action"] = "deliver"
    report_path.write_text(json.dumps(rejected))
    checkpoint_path = root / "project.json"
    checkpoint = json.loads(checkpoint_path.read_text())
    checkpoint["sealed"][1]["files"]["report.json"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    checkpoint_path.write_text(json.dumps(checkpoint))
    status, tampered = invoke("--resume", "--learning-budget", "1", budget=2)
    assert status == 2 and tampered["code"] == "project:semantic_epoch_evidence_changed"
    assert len(requests) == 13 and len(line_calls) == 2

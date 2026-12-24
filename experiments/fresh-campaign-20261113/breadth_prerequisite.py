"""Recognize an actual, independently accepted and restored unary project run.

The native stage-20 campaign receipt is an index. Check its raw records, the
live translation exchange, exact source/runtime basis, sealed controller state,
and both independent acceptance receipts before allowing a breadth launch.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from uroboros.harness import module_project

from breadth_verify import digest, read

ROOT = Path(__file__).resolve().parents[2]


def _require(condition, code):
    if not condition:
        raise ValueError("breadth:prerequisite:" + code)


def _canonical_files(files):
    """Ignore only export-directory spelling for the bundled cassette inventory."""
    result = {}
    for name, content in files.items():
        path = Path(name)
        marker = ("uroboros", "harness", "cassettes")
        for index in range(len(path.parts) - len(marker)):
            if path.parts[index:index + len(marker)] == marker and path.is_absolute():
                name = "bundle:" + Path(*path.parts[index:]).as_posix()
                break
        _require(name not in result, "duplicate_source")
        result[name] = content
    return result


def _basis(root, report, current):
    before = read(root / "basis-before.json")
    _require(report.get("basis_stable") is True and before == read(root / "basis-after.json"), "basis_unstable")
    _require(report["source_sha256"] == before["source"]["sha256"] and
             _canonical_files(before["source"]["files"]) == _canonical_files(current["source"]["files"]),
             "production_identity")
    _require(report["model_digest"] == current["model"]["digest"] and before["model"] == current["model"],
             "model_identity")
    # These paths may refer to different exact exports of the same measured tree.
    for field in ("python", "executable_sha256", "platform", "packages"):
        _require(before["runtime"][field] == current["runtime"][field], "runtime_identity:" + field)
    revision = before.get("revision")
    _require(isinstance(revision, str) and len(revision) in (40, 64) and
             all(character in "0123456789abcdef" for character in revision), "revision_missing")
    command = ["git", "merge-base", "--is-ancestor", revision, current["head"]]
    _require(subprocess.run(command, cwd=ROOT, check=False, capture_output=True, timeout=10).returncode == 0,
             "revision_unrelated")
    executable = Path(report["command"][0]).read_bytes()
    _require(before.get("entrypoint") == digest(executable) and
             digest(executable.partition(b"\n")[2]) == current["entrypoint_body_sha256"], "entrypoint_identity")
    return before


def _controller(root, report):
    first, restored = (report[phase] for phase in ("first", "restored"))
    for phase, expected in (("first", first), ("restored", restored)):
        process = read(root / (phase + ".process.json"))
        raw = json.loads((root / (phase + ".stdout")).read_text().splitlines()[0])
        _require(process["exit"] == 0 and raw == expected, "controller_process:" + phase)
    restored_process = read(root / "restored.process.json")
    argv = restored_process["command"]
    _require(argv[4:6] == ["/usr/bin/sandbox-exec", "-p"] and "(deny network*)" in argv[6]
             and argv[7:] == [*report["command"], "--resume"]
             and read(root / "first.process.json")["command"][4:] == report["command"], "restore_sandbox")
    _require(first.get("restored") is False and first.get("outcome") == "done" and
             first.get("code") == "project:checked" and restored == {**first, "restored": True}, "restored_outcome")
    checkpoint = (root / "first.checkpoint.json").read_bytes()
    restoration = report["restoration"]
    _require(checkpoint == (root / "restored.checkpoint.json").read_bytes() and
             checkpoint == (root / "project/project.json").read_bytes() and
             restoration == {"historical_result": True, "checkpoint_unchanged": True, "network": "denied",
                             "first_sha256": digest(checkpoint), "restored_sha256": digest(checkpoint)}, "checkpoint_identity")
    project = root / "project"
    state, designs = module_project._restore(project, json.loads(checkpoint)["basis"])
    folder = project / state["sealed"][-1]["directory"]
    delivery = folder / designs[-1]["delivery"]
    _require(state["running"] is None and str(delivery) == first["delivery"], "selected_delivery")
    return state, folder, delivery


def _live_translation(root, state, model, temperature):
    measured = []
    for sealed in state["sealed"]:
        folder = root / "project" / sealed["directory"]
        if "calls.json" not in sealed["files"]:
            continue
        for call in read(folder / "calls.json"):
            request = call.get("request") or {}
            payload = request.get("payload") or {}
            if not payload:
                continue
            _require(request.get("api") == model["api"] and request.get("endpoint") == model["endpoint"] and
                     payload["model"] == model["profile"]["name"] and payload["options"]["temperature"] == temperature,
                     "translation_request_basis")
            for response in (call.get("records") or {}).get("records", []):
                counters = response.get("telemetry") or {}
                if (call.get("identity", {}).get("kind") == "model" and
                        isinstance(response.get("content"), str) and response["content"] and
                        all(type(counters.get(key)) is int and counters[key] > 0
                            for key in ("prompt_tokens", "output_tokens")) and
                        counters.get("api") == model["api"]):
                    measured.append({"operation": call["operation"], "identity": call["identity"],
                                     "counters": counters, "calls_sha256": sealed["files"]["calls.json"]})
    _require(any(row["operation"] == "project_translation" for row in measured), "live_translation_missing")
    return measured


def _acceptance(root, report, delivery, basis):
    raw = {}
    for phase in ("first", "restored"):
        path = root / f"{phase}.acceptance.json"
        process = read(root / f"{phase}-acceptance.process.json")
        receipt, summary = read(path), report["acceptance"][phase]
        _require(process["exit"] == summary["exit"] == 0 and receipt["outcome"] == summary["outcome"] == "passed"
                 and summary["receipt_sha256"] == digest(path.read_bytes())
                 and receipt["checks"] and all(row["outcome"] == "passed" for row in receipt["checks"]),
                 "independent_acceptance:" + phase)
        _require(receipt.get("sandbox") == "sandboxed", "acceptance_sandbox:" + phase)
        raw[phase] = receipt
    first, restored = raw["first"], raw["restored"]
    _require(restored == {**first, "resume": "resume:matched",
                          "previous_sha256": digest((root / "first.acceptance.json").read_bytes())}, "acceptance_restore")
    sources = first["sources"]
    app_sources = {p.name: digest(p.read_bytes()) for p in delivery.glob("*.py") if not p.name.startswith("test_")}
    _require(len(sources) in (2, 3) and sources == app_sources, "tested_sources")
    verifier = Path(read(root / "first-acceptance.process.json")["command"][5])
    brief = Path(report["command"][5])
    workload = first["workload"]
    _require(workload.get("instrument_sha256", workload.get("instrument")) ==
             basis["experiment"][verifier.name] == digest(verifier.read_bytes())
             and workload.get("brief_sha256", workload.get("brief")) ==
             basis["experiment"][brief.name] == digest(brief.read_bytes()), "acceptance_instrument")
    return {"sources": sources, "first_sha256": report["acceptance"]["first"]["receipt_sha256"],
            "restored_sha256": report["acceptance"]["restored"]["receipt_sha256"]}


def verify(root, current, temperature):
    root = root.resolve()
    report = read(root / "campaign.json")
    _require(report.get("format") == "uroboros.stage20-campaign/1" and
             report.get("outcome") == "delivered_and_restored", "campaign_outcome")
    basis = _basis(root, report, current)
    state, folder, delivery = _controller(root, report)
    calls = _live_translation(root, state, current["model"], temperature)
    acceptance = _acceptance(root, report, delivery, basis)
    return {"directory": str(root), "report_sha256": digest((root / "campaign.json").read_bytes()),
            "checkpoint_sha256": report["restoration"]["first_sha256"], "revision": basis["revision"],
            "design": folder.name, "delivery": str(delivery), "translation_evidence": calls, "acceptance": acceptance}

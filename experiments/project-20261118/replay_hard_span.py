"""Check a manually chosen hard-13 design through assembly and independent acceptance.

Run with --out NEW_DIRECTORY. Translation and confirmation replies are scripted.
The helper's result expression comes from the compiled definition. This instrument
does not run the mutation/admission line or select any proposal through inference.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import runpy
import tarfile
from collections import Counter
from pathlib import Path

import accept_span
import run_project as campaign

from uroboros.harness import (
    contract,
    inquiry,
    inquiry_slots,
    local_calls,
    module_layout,
    premises,
    project_integration,
    project_partition,
    project_translation,
)

ARCHIVE = campaign.HERE / "results/local4b-hard-13"
SEALED = "bca0f718598b5ad1440bf23a5fd69017b57a159a788e447ce0274182dc5584d1"
GUARD = campaign.ROOT / "tests/test_project_hard_expressivity.py"


def _design():
    manifest = json.loads((ARCHIVE / "manifest.json").read_bytes())
    archive = ARCHIVE / "evidence.tar.gz"
    if campaign.digest(archive) != SEALED or manifest["evidence_sha256"] != SEALED:
        raise ValueError("span_replay:archive_changed")
    members = {}
    with tarfile.open(archive) as stream:
        def member(path):
            item = stream.extractfile("campaign/" + path)
            if item is None:
                raise ValueError("span_replay:missing_member:" + path)
            data = item.read()
            members[path] = hashlib.sha256(data).hexdigest()
            if members[path] != manifest["files"][path]:
                raise ValueError("span_replay:changed_member:" + path)
            return data

        brief = member("project/brief.txt")
        original = json.loads(member("project/design_00/report.json"))["translation"]["proposal"]
        moved = json.loads(member("project/design_01/report.json"))["translation"]
        redraw = json.loads(member("project/design_02/calls.json"))[1]
    if brief != (campaign.HERE / "brief.txt").read_bytes() or redraw["operation"] != "project_translation":
        raise ValueError("span_replay:wrong_source")
    original_helper = next(row for row in original["helpers"] if row["name"] == "parse_span")
    guard = runpy.run_path(str(GUARD))["_guarded_span"]()
    helper = {**original_helper, "implementation_module": moved["layout"]["parse_span"], "behavior": guard}
    public = {**original["public"], "behavior": {"kind": "delegate", "helper": "parse_span", "parameter": "text", "exception": "ValueError"}}
    choice = {"outcome": "composed", "public": public, "command": original["command"], "helpers": [helper]}
    relative = {**choice, "separate_first_helper": True}
    if (not local_calls.matches(relative, redraw["request"]["payload"]["format"]["properties"]["answer"])
            or project_partition.resolve(relative) != choice):
        raise ValueError("span_replay:outside_recorded_form")
    return brief.decode(), choice, {"archive_sha256": SEALED, "members": members, "guard_fixture_sha256": campaign.digest(GUARD)}


def _translation(brief, choice, out):
    confirm = {"decision": "confirm", "reason": "Scripted feasibility fixture for the declared span behavior."}
    replies = iter([choice, confirm, confirm, confirm])

    def scripted(_endpoint, payload, _timeout, _api):
        value = {"answer": next(replies)}
        if not local_calls.matches(value, payload["format"]):
            raise ValueError("span_replay:scripted_reply_outside_form")
        return json.dumps(value), {"scripted": True}

    design = project_translation.translate(brief, out, "qwen3.5-4b", [], scripted)
    campaign.save(out / "translation.json", design)
    if design["code"] != "project:ready" or next(replies, None) is not None:
        raise ValueError("span_replay:translation:" + design["code"])
    return design


def _fill(unit, out):
    name = "measure.parse_span"
    compiled = premises.compile_premises(unit, name)
    if isinstance(compiled, str):
        raise ValueError("span_replay:premises:" + compiled)  # noqa: TRY004 -- the string is the compiler's refusal code
    [expression] = [r["defines"] for r in compiled["relations"] if r["defines"] is not None]
    observer = inquiry_slots.render(unit, name, {"result": expression})
    representation = observer.get("representation") or {}
    observed_source = representation.get("rendered_source")
    diagnostic = {"status": observer["status"], "code": observer.get("code"), "source": observer["source"],
                  "rendered_source": observed_source,
                  "diagnostics": inquiry.execution_diagnostics(observed_source) if observed_source is not None else None}
    campaign.save(out / "observer.json", diagnostic)
    status, tree = contract.json_from_ast(ast.parse(expression, mode="eval").body)
    if status != "ok":
        raise ValueError("span_replay:ast:" + status)
    reply = {"holes": {"result": tree}}
    campaign.save(out / "writer-reply.json", reply)
    campaign.save(out / "writer-form.json", contract.call_schema(unit, name))
    status, filled = contract.fill(unit, name, reply)
    if status != "filled":
        raise ValueError("span_replay:fill:" + status)
    return filled, expression, diagnostic["code"]


def replay(out):
    out.mkdir(parents=True)
    brief, choice, basis = _design()
    design = _translation(brief, choice, out)
    unit, expression, observer = _fill(json.loads((out / "contract.json").read_bytes()), out)
    status, source = contract.render_module(unit)
    if status != "ok":
        raise ValueError("span_replay:render:" + status)
    delivery = out / "delivery"
    assembled = module_layout.materialize(unit, source, design["layout"], design["cli"], delivery)
    if assembled["outcome"] != "written":
        raise ValueError(assembled["code"])
    integration = project_integration.check(unit, design["layout"], design["cli"], delivery)
    campaign.save(out / "integration.json", integration)
    if integration["outcome"] != "checked":
        raise ValueError(integration["code"])
    acceptance = accept_span.check(delivery)
    campaign.save(out / "acceptance.json", acceptance)
    counts = Counter(row["interface"] for row in acceptance["checks"])
    passed = (assembled["files"] == acceptance["sources"] and counts == {"api": 40, "cli": 43}
              and acceptance["outcome"] == "passed")
    report = {"format": "uroboros.hard-span-feasibility/1", "basis": basis, "model_calls": 0,
              "selection": "hand_chosen", "confirmations": "scripted", "expression_source": "compiled_definition",
              "mutation_admission": "unmeasured", "checkpoint_restore": "unmeasured",
              "translation": design["code"], "expression": expression, "inquiry_slots": observer,
              "assembly": assembled, "integration": integration["code"], "acceptance": acceptance["outcome"],
              "public_checks": dict(counts), "workload": acceptance["workload"], "outcome": "observed" if passed else "failed"}
    campaign.save(out / "replay.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Fresh evidence directory")
    report = replay(parser.parse_args().out)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(report["outcome"] != "observed"))

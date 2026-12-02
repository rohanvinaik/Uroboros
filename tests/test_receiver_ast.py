"""Production CLI and pure AST controls; no historical wire adapter or live backend."""

import ast
import hashlib
import json
import os
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from tests.test_harness import _holds
from uroboros.harness import (
    build,
    contract,
    detective,
    model,
    receiver_ast,
    receiver_communication,
    receiver_reasoning,
)


def _return(value):
    return {"line": f"return {value!r}"}


def _body(method, *nodes):
    return {"bodies": {method: list(nodes)}}


def _read(path):
    return json.loads(path.read_text())


def _cli(root, monkeypatch, source, prose, replies, attempts, *, wire_version=receiver_ast.COMPACT_VERSION):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires stock candidate sandbox")
    root.mkdir()
    interface, brief = root / "meter.py", root / "brief.txt"
    interface.write_text(source)
    brief.write_text(prose)
    run = root / "run"
    native = build.build
    wires = []

    def chat(_endpoint, payload, _timeout, _api):
        assert "format" in payload, "no raw-source fallback"
        wires.append(payload)
        data, telemetry = next(replies)
        if not isinstance(data, str):
            data = json.dumps(data)
        return data, telemetry

    def inject(*args, **kwargs):
        return native(*args, **kwargs, chat=chat)

    if wire_version is not None:
        from uroboros.harness import interface_build

        def archived(*args):
            return interface_build.run_archived_ast(*args, wire_version=wire_version, current_policy=True)

        monkeypatch.setattr(interface_build, "run", archived)
    monkeypatch.setattr(build, "build", inject)
    monkeypatch.setattr(model, "chat", lambda *a, **k: pytest.fail("live inference"))
    contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(interface),
                   "--path", "meter.py", "--out", str(run), "--interface-attempts", str(attempts)])
    return run, _read(run / "build.json"), wires


SOURCE = "class Meter:\n    def read(self) -> str: return 'old'\n    def fixed(self): return 8\n"
PROSE = "read() returns 'new'\nfixed() returns 8"


def test_refusal_changes_next_typed_wire_and_survives_incomplete_stream(tmp_path, monkeypatch):
    sibling = {"def": "fixed(self)", "body": [_return(8)]}
    bad = _body("read", {"if": "True", "body": [sibling]})
    repeated = deepcopy(bad)
    repeated_json = json.dumps(repeated, indent=2, sort_keys=True)
    run, result, wires = _cli(tmp_path / "raw", monkeypatch, SOURCE, PROSE, iter([
        (bad, {}), ("{", {"done_reason": "length"}), (repeated_json, {}), (_body("read", _return("new")), {}),
    ]), 4)
    first, interrupted, repeated, last = result["attempts"]
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert first["wire_construction"]["headers"]["read"] == "def read(self) -> str:"
    assert first["construction_refusal"]["site"]["path"] == "$.bodies.read[0].body[0]"
    assert first["code"] == "construction:declaration"
    assert interrupted["code"] == "interface:reply_incomplete" and interrupted["behavioral_observation"] is None
    assert interrupted["checked_refusals"] == [first["construction_refusal"]]
    assert repeated["checked_refusals"] == [first["construction_refusal"]]
    assert repeated["construction_refusal"]["prior_attempt"] == 1
    assert not any((run / f"attempt_{n:02d}" / "candidate").exists() for n in (1, 2, 3))
    assert last["wire_construction"]["scope"] == ["read"] and last["selected"] and not last["lost"]
    assert [set(w["format"]["properties"]["bodies"]["properties"]) for w in wires] == [
        {"read", "fixed", "__init__"}, {"read", "fixed", "__init__"}, {"read", "fixed", "__init__"}, {"read"},
    ]
    budget = _read(run / "attempt_01" / "budget.json")["write_budget"]
    assert budget["schema"] == wires[0]["format"] and budget["schema_bytes"] > 0
    assert budget["standing"] == "uncalibrated_ast_profile" and budget["same_form_successes"] == 0
    assert _holds(_body("read", _return("new")), wires[-1]["format"]) == ""
    assert ast.dump(ast.parse(SOURCE).body[0].body[1]) == ast.dump(ast.parse(Path(result["selected"]).read_text()).body[0].body[1])

    _projection_control(tmp_path, run.parent, "refusal")


def _length_prefixes():
    opening = '{"bodies": {"__init__": [{"line":"pass"}], "read": ['
    statements = [json.dumps({"line": str(n)}) + "," for n in range(300)]
    return [opening + "".join(statements[:n]) for n in (100, 200)]


def test_length_prefix_reproduction_changes_actual_typed_wire(tmp_path, monkeypatch):
    first, second = _length_prefixes()
    run, result, wires = _cli(tmp_path / "raw", monkeypatch, SOURCE, PROSE, iter([
        (first, {"done_reason": "length", "output_tokens": 16384}),
        (second, {"done_reason": "length", "output_tokens": 32768}),
        (_body("read", _return("new")), {"done_reason": "stop"}),
    ]), 12)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert [wire["options"]["num_predict"] for wire in wires] == [16384, 32768, 16384]
    assert wires[0]["messages"] == wires[1]["messages"]
    assert wires[0]["format"] == wires[1]["format"] != wires[2]["format"]
    initial, stopped, selected = result["attempts"]
    assert stopped["next_action"] == "reissue_narrower_after_length"
    refusal = stopped["construction_refusal"]
    bound = refusal["evidence"]
    assert bound["wire_sha256"] == bound["prior"]["wire_sha256"]
    assert bound["input_sha256"] == bound["prior"]["input_sha256"]
    assert bound["decision"] == "relaxation_spent" and bound["maximum"] == 32768
    assert bound["prefix"]["body_progress"] == {
        "closed_bodies": ["__init__"], "open_body": "read", "disposition": "same_open_body",
    }
    assert bound["prefix"]["relationship"] == "proper_prefix"
    assert "repetition" not in bound
    for attempt in (initial, stopped):
        assert attempt["behavioral_observation"] is None and "candidate" not in attempt
        assert not (run / f"attempt_{attempt['number']:02d}" / "candidate").exists()
    assert selected["wire_construction"]["scope"] == ["read"]
    first_budget = _read(run / "attempt_01" / "budget.json")
    narrow_budget = _read(run / "attempt_03" / "budget.json")
    assert narrow_budget["sigma"]["scope_method"] == "read"
    assert narrow_budget["write_budget"]["basis_sha256"] != first_budget["write_budget"]["basis_sha256"]


def test_narrow_length_stop_does_not_return_to_spent_broad_wire(tmp_path, monkeypatch):
    first, second = _length_prefixes()
    narrow_first = first.replace('"__init__": ["pass"], ', '')
    narrow_second = second.replace('"__init__": ["pass"], ', '')
    _, result, wires = _cli(tmp_path / "raw", monkeypatch, SOURCE, PROSE, iter([
        (first, {"done_reason": "length"}), (second, {"done_reason": "length"}),
        (narrow_first, {"done_reason": "length"}), (narrow_second, {"done_reason": "length"}),
    ]), 12)
    assert len(wires) == 4
    assert [wire["options"]["num_predict"] for wire in wires] == [16384, 32768, 16384, 32768]
    assert result["residuals"][0]["code"] == "interface:reply_incomplete_exhausted"
    assert result["residuals"][0]["detail"]["retry_cause"] == "backend_length_stop"
    assert result["residuals"][0]["detail"]["blocker"] == "no_distinct_admissible_wire"
    assert result["attempts"][3]["construction_recovery"]["standing"] == "construction_only"
    assert all(attempt["behavioral_observation"] is None for attempt in result["attempts"])


def _projection_control(tmp_path, raw, label):
    """Repack mutations; an artifact of a recorded attempt is not a causal link by itself."""
    case = tmp_path / f"{label}.json"
    case.write_text(json.dumps({"run_id": f"typed:{label}", "project_id": "Uroboros", "family_id": "typed",
                                "split": "development", "mode": "replay", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": ["meter.py", "brief.txt"],
                                "provenance": "run/brief.json"}))

    def pack(root, suffix):
        bundle = tmp_path / f"{label}-{suffix}"
        record = record_run.pack(root, case, bundle)
        assert record_run.verify(bundle) == record
        before = session_arc.question(bundle, record, "run:receiver_attempt:2")
        after = session_arc.outcome(bundle, record, "run:receiver_attempt:1")["answers"]
        return before, after

    before, after = pack(raw, "valid")
    assert after["next_request"][0]["value"] == before["requests"][0]
    assert "wire_construction" in before
    assert ("construction_warrant" in before) == (label == "trial")
    if label == "trial":
        assert after["prerequisite_trial"][0]["value"]["standing"] == "checked_trial_only"
    else:
        assert after["refusal"][0]["value"]["standing"] == "checked_construction_only"
        assert before["checked_refusals"] == [after["refusal"][0]["value"]]
        assert "candidate_observation" not in after
    for change in ("wire", "wire_order", "basis"):
        mutated = tmp_path / f"{label}-raw-{change}"
        shutil.copytree(raw, mutated)
        second = mutated / "run" / "attempt_02"
        file = second / ("request.json" if change.startswith("wire") else "decision.json")
        data = _read(file)
        if change == "wire":
            data["format"]["additionalProperties"] = True
        elif change == "wire_order":
            schema = data["format"]
            data["format"] = dict(reversed(schema.items()))
            assert data["format"] == schema
        else:
            data["wire_construction"]["behavior_basis"] = "stale"
            # For a retry, the basis also has to match the predecessor, not just its own receipt.
        file.write_text(json.dumps(data))
        before, after = pack(mutated, change)
        assert "next_request" not in after and "construction_warrant" not in before and "checked_refusals" not in before


TRIAL = "class Meter:\n    def double(self, quantity): return rest + rest\n    def fixed(self): return 8\n"


@pytest.mark.parametrize("introduced_lookup", [False, True])
def test_binding_trial_uses_only_a_fresh_disjoint_checked_load(tmp_path, monkeypatch, introduced_lookup):
    if not any(shutil.which(tool) for tool in ("ruff", "ty")):
        pytest.skip("requires binding corroboration")
    prose = "double(2) returns 4\nfixed() returns 8"
    # The adversarial edit throws at a new Name *inside* the old slot.
    edit = "other + 0" if introduced_lookup else "quantity"
    fallback = _body("double", _return(4))

    def replies():
        yield {"replacement": edit}, {}
        if introduced_lookup:
            yield fallback, {}
        else:
            yield {"replacement": "quantity"}, {}

    run, result, wires = _cli(tmp_path / "raw", monkeypatch, TRIAL, prose, replies(), 2)
    first, second = result["attempts"]
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert first["selected"] is False and first["gained"] == first["lost"] == []
    assert first["construction"]["warrant"]["protected"] == ["history:0:1"]
    assert set(wires[0]["format"]["properties"]) == {"replacement"}
    assert first["binding_followup"]["after"] == {"raises": "NameError"}
    if introduced_lookup:
        assert "prerequisite_trial" not in first
        assert second["baseline"] == first["baseline"]
        assert "replacement" not in wires[1]["format"]["properties"]
    else:
        assert second["baseline"] == first["candidate"]
        assert first["semantic_request"]["action"] == second["semantic_request"]["action"] == "repair"
        assert "semantic_decision" not in first  # The lexical trial did not promote a behavioral epoch.
        assert second["behavioral_incumbent"] == first["baseline"]
        assert set(wires[1]["format"]["properties"]) == {"replacement"}
        a, b = [entry["wire_construction"]["site"]["path"] for entry in (first, second)]
        assert a == [0, "value", "left"] and b == [0, "value", "right"]
        assert second["selected"] and second["gained"] == ["history:0:0"] and not second["lost"]
        assert "quantity + quantity" in Path(result["selected"]).read_text()
        expected = _read(run / "attempt_02" / "candidate" / "observations.json")["rows"]
        assert [r["status"] for r in expected] == ["passed", "passed"]
        _projection_control(tmp_path, run.parent, "trial")


@pytest.mark.parametrize("checked_successor", [True, False])
def test_binding_trial_can_continue_in_a_distinct_public_method(tmp_path, monkeypatch, checked_successor):
    if not any(shutil.which(tool) for tool in ("ruff", "ty")):
        pytest.skip("requires binding corroboration")
    part = "return absent + 0" if checked_successor else "raise ValueError()"
    source = ("class Meter:\n    def double(self, quantity): return rest + self.part(quantity)\n"
              f"    def part(self, value): {part}\n    def fixed(self): return 8\n")
    reply = {"replacement": "value"} if checked_successor else _body("double", _return(4))
    run, result, wires = _cli(tmp_path / "raw", monkeypatch, source, "double(2) returns 4\nfixed() returns 8",
                              iter([({"replacement": "quantity"}, {}), (reply, {})]), 2)
    first, second = result["attempts"]
    old = first["construction"]["warrant"]
    assert old["method"] == "double" and old["protected"] == ["history:0:1"]
    assert not first["selected"] and first["lost"] == []
    assert result["outcome"] == "checked_histories", result["residuals"]
    if not checked_successor:
        assert first["binding_followup"]["execution"] == "different_exception"
        assert first["binding_followup"]["after"] == {"raises": "ValueError"}
        assert "prerequisite_trial" not in first and second["baseline"] == first["baseline"]
        assert "replacement" not in wires[1]["format"]["properties"]
        return
    new = second["construction"]["warrant"]
    assert old["slot"]["path"] == new["slot"]["path"] == [0, "value", "left"]
    assert new["site"]["qualname"] == "Meter.part" and new["method"] == "part"
    assert new["corroboration"] and new["source_sha256"] == second["baseline"] == first["candidate"]
    for key in ("row", "construct", "prefix", "behavior_basis", "observer_sha256", "protected"):
        assert old[key] == new[key]
    assert first["prerequisite_trial"]["standing"] == "checked_trial_only"
    assert second["behavioral_incumbent"] == first["baseline"]
    assert set(wires[1]["format"]["properties"]) == {"replacement"}
    assert second["selected"] and second["gained"] == ["history:0:0"] and not second["lost"]
    _projection_control(tmp_path, run.parent, "trial")


def test_binding_refusal_survives_exact_stream_repetition(tmp_path, monkeypatch):
    if not any(shutil.which(tool) for tool in ("ruff", "ty")):
        pytest.skip("requires binding corroboration")
    source = TRIAL.replace("rest + rest", "rest * 2")
    prose = "double(2) returns 4\nfixed() returns 8"
    repetition = {"receiver_output": {"code": "receiver:exact_output_repetition", "channel": "content"}}
    _, result, wires = _cli(tmp_path / "raw", monkeypatch, source, prose, iter([
        ({"replacement": "rest"}, {}), ("{", repetition), ({"replacement": "quantity"}, {}),
    ]), 3)
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, interrupted, last = result["attempts"]
    assert first["code"] == "construction:no_op" and "candidate" not in first
    assert interrupted["code"] == "interface:reply_repetition" and interrupted["behavioral_observation"] is None
    assert first["wire_construction"] == interrupted["wire_construction"] == last["wire_construction"]
    assert interrupted["checked_refusals"] == last["checked_refusals"] == [first["construction_refusal"]]
    assert all(set(wire["format"]["properties"]) == {"replacement"} for wire in wires)
    assert last["selected"] and not last["lost"]


def test_no_op_missing_raw_and_scope_are_distinct():
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    digest = hashlib.sha256(SOURCE.encode()).hexdigest()
    route = {"source_sha256": digest, "behavior_basis": "basis", "scope": ["read"]}
    plan = receiver_ast.plan(frame, SOURCE, route, "basis")
    for data, code in [({}, "missing_body"), ({"bodies": {"read": []}}, "missing_body"),
                       ("    def read(self):\n  pass", "payload"), ({"bodies": {"read": "return 'new'"}}, "payload"),
                       (_body("read", _return("old")), "no_op"), (_body("fixed", _return(0)), "scope"),
                       (_body("read", {"_type": "Impossible"}), "payload")]:
        raw = data if isinstance(data, str) else json.dumps(data)
        assert receiver_ast.decode(frame, SOURCE, raw, plan, basis="basis")["code"] == "construction:" + code
    with pytest.raises(receiver_ast._Refused, match="different source or observation basis"):
        receiver_ast.plan(frame, SOURCE, route, "fresh")
    with pytest.raises(receiver_ast._Refused, match="different source or observation basis"):
        receiver_ast.plan(frame, SOURCE + "\n", route, "basis")


def test_schema_import_and_constant_agreement_and_independent_compile():
    source = "from math import floor\nclass C:\n    def value(self): pass\n"
    frame = {"source": source, "starter": source, "module": None}
    plan = receiver_ast.plan(frame, source, None, "basis")
    for name in ("floor", "ceil"):
        data = {**_body("value", {"line": "return ..."}), "imports": [f"from math import {name}"]}
        assert _holds(data, plan["schema"]) == ""
        patch = receiver_ast.decode(frame, source, json.dumps(data), plan, basis="basis")
        assert patch["outcome"] == "written", patch
        tree = ast.parse(patch["source"])
        assert len([n for n in tree.body if isinstance(n, ast.ImportFrom)]) == (1 if name == "floor" else 2)
        assert tree.body[-1].body[0].body[0].value.value is Ellipsis
    wrong = [_body("value", {"line": "return 1; return 2"}),
             {**_body("value", _return(0)), "imports": ["pass"]},
             {**_body("value", _return(0)), "imports": ["from pathlib import Path"]}]
    for data in wrong:
        assert _holds(data, plan["schema"]) == ""
        assert receiver_ast.decode(frame, source, json.dumps(data), plan, basis="basis")["outcome"] != "written"
    data = _body("value", {"line": "break"})
    assert _holds(data, plan["schema"]) == ""
    refused = receiver_ast.decode(frame, source, json.dumps(data), plan, basis="basis")
    assert refused["code"] == "interface:syntax" and refused["site"]["path"] == "$.bodies.value[0]"


def test_helper_only_and_lexical_helpers():
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis")
    local = {"def": "fixed()", "body": [_return("lexical")]}
    helper = {"def": "compute(self)", "body": [_return(3)]}
    data = {"bodies": {}, "helpers": [helper]}
    assert _holds(data, plan["schema"]) == ""
    patch = receiver_ast.decode(frame, SOURCE, json.dumps(data), plan, basis="basis")
    assert patch["outcome"] == "written" and patch["methods"] == ["compute"]
    for invalid in ({"bodies": {}}, {"helpers": [helper]}):
        assert receiver_ast.decode(frame, SOURCE, json.dumps(invalid), plan, basis="basis")["code"] == "construction:missing_body"
    scoped = receiver_ast.plan(frame, SOURCE, {"source_sha256": plan["source_sha256"], "scope": ["read"],
                                               "behavior_basis": "basis"}, "basis")
    data = _body("read", local, {"line": "return fixed()"})
    assert _holds(data, scoped["schema"]) == ""
    assert receiver_ast.decode(frame, SOURCE, json.dumps(data), scoped, basis="basis")["outcome"] == "written"


def test_helper_only_reply_through_cli(tmp_path, monkeypatch):
    source = "class Meter:\n    def read(self): return self.compute()\n    def fixed(self): return 8\n"
    helper = {"def": "compute(self)", "body": [_return("new")]}
    data = {"bodies": {}, "helpers": [helper]}
    _, result, wires = _cli(tmp_path / "raw", monkeypatch, source, PROSE, iter([(data, {})]), 1)
    assert _holds(data, wires[0]["format"]) == ""
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert result["attempts"][0]["methods"] == ["compute"]


def test_native_converter_enforces_receiver_envelope_and_method_order():
    probe = os.environ.get("UROBOROS_NATIVE_GRAMMAR_PROBE")
    if not probe:
        pytest.skip("Set UROBOROS_NATIVE_GRAMMAR_PROBE to the native character-grammar probe")
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis")
    schema = plan["schema"]
    helper = {"def": "compute(self)", "body": [_return(3)]}
    read, fixed = _body("read", _return("new"))["bodies"], _body("fixed", _return(8))["bodies"]
    samples = {
        "declaration": json.dumps({"_type": "FunctionDef", "name": "read", "args": {}, "body": [_return(2)]}),
        "duplicate_key": '{"bodies": {}, "bodies": {}}',
        "python_body": json.dumps({"bodies": {"read": "return 2"}}),
        "typed_body": json.dumps({"bodies": read}),
        "raw_statement": json.dumps(_body("read", "return 2")),
        "raw_header": json.dumps(_body("read", "if True: return 2")),
        "raw_suite": json.dumps(_body("read", "if True:\n    return 2")),
        "compound": json.dumps(_body("read", {"if": "True", "body": [_return(2)], "else": [_return(1)]})),
        "try_finally": json.dumps(_body("read", {"try": [_return(2)], "finally": [{"line": "pass"}]})),
        "duplicate_selector": '{"bodies":{"read":[{"if":"True","if":"False","body":["return 2"]}]}}',
        "multiple_selectors": json.dumps(_body("read", {"if": "True", "while": "True", "body": [_return(2)]})),
        "extra_statement_key": json.dumps(_body("read", {"if": "True", "body": [_return(2)], "extra": 1})),
        "extra_method": json.dumps(_body("foreign", _return(2))),
        "helper_only": json.dumps({"bodies": {}, "helpers": [helper]}),
        "declared_order": json.dumps({"bodies": {**read, **fixed}}),
        "reversed_order": json.dumps({"bodies": {**fixed, **read}}),
    }
    reversed_schema = deepcopy(schema)
    bodies = reversed_schema["properties"]["bodies"]["properties"]
    reversed_schema["properties"]["bodies"]["properties"] = dict(reversed(bodies.items()))
    assert reversed_schema == schema
    assert receiver_ast.schema_sha256(reversed_schema) != receiver_ast.schema_sha256(schema)
    assert receiver_ast.archived_v1_schema_sha256(reversed_schema) == receiver_ast.archived_v1_schema_sha256(schema)
    for form, accepted in ((schema, {"declared_order"}), (reversed_schema, {"reversed_order"})):
        request = {"schema": form, "samples": [{"id": key, "json": sample} for key, sample in samples.items()]}
        done = subprocess.run([probe], input=json.dumps(request), capture_output=True, text=True, timeout=30, check=True)
        measured = {row["id"] for row in json.loads(done.stdout)["samples"] if row["accepted"]}
        assert measured == accepted | {"typed_body", "helper_only", "compound", "try_finally"}, done.stderr


def test_compiler_order_and_stale_slot():
    frame = {"source": SOURCE, "starter": "from base import Meter\nclass Impl(Meter): pass\n", "module": "base"}
    plan = receiver_ast.plan(frame, frame["starter"], None, "basis")
    first, second = _body("read", _return("new"))["bodies"], _body("fixed", _return(8))["bodies"]
    patches = [receiver_ast.decode(frame, frame["starter"], json.dumps({"bodies": cells}), plan, basis="basis")
               for cells in ({**first, **second}, {**second, **first})]
    assert patches[0] == patches[1] and patches[0]["outcome"] == "written"

    frame = {"source": TRIAL, "starter": TRIAL, "module": None}
    expr = ast.parse(TRIAL).body[0].body[0].body[0].value.left
    site = {"name": "rest", "line": expr.lineno, "column": expr.col_offset,
            "end_line": expr.end_lineno, "end_column": expr.end_col_offset}
    digest = hashlib.sha256(TRIAL.encode()).hexdigest()
    warrant = {"type": "checked_binding_prerequisite", "site": site,
               "slot": {"path": [0, "value", "left"], "incumbent": {"_type": "Name", "id": "rest", "ctx": "Load"}},
               "source_sha256": digest, "behavior_basis": "basis", "method": "double",
               "observation_sha256": "row", "observer_sha256": {"observer": "digest"}}
    plan = receiver_ast.plan(frame, TRIAL, {"scope": ["double"], "source_sha256": digest,
                                          "behavior_basis": "basis", "warrant": warrant}, "basis")
    raw = json.dumps({"replacement": "quantity"})
    assert receiver_ast.decode(frame, TRIAL, raw, plan, basis="different")["code"] == "construction:basis"
    bad = deepcopy(plan)
    bad["site"]["path"][-1] = "right"
    bad["warrant"]["slot"] = bad["site"]
    assert receiver_ast.decode(frame, TRIAL, raw, bad, basis="basis")["code"] == "construction:site"


def test_repeated_form_failure_spends_distinct_wire_then_names_exact_blocker(tmp_path, monkeypatch):
    prohibited = {"def": "fixed(self)", "body": [_return(8)]}
    bad = _body("read", prohibited)
    run, result, wires = _cli(
        tmp_path / "raw", monkeypatch, SOURCE, PROSE, iter([(bad, {})] * 4), 5,
    )
    one, two, three, four = result["attempts"]
    assert result["residuals"][0]["code"] == "interface:construction_refusal_exhausted"
    assert one["baseline"] == two["baseline"] == three["baseline"] == four["baseline"]
    moved = two["construction_recovery"]
    exhausted = four["construction_recovery"]
    assert moved["action"] == "construct" and moved["issued_wire"] != moved["current_wire"]
    assert exhausted["basis"] == moved["basis"]
    assert exhausted["spent_wires"] == sorted([moved["current_wire"], moved["issued_wire"]])
    assert exhausted["blocker"] == "no_distinct_admissible_wire"
    assert all(entry["behavioral_observation"] is None for entry in result["attempts"])
    assert not any((run / f"attempt_{index:02d}" / "candidate").exists() for index in range(1, 5))
    assert wires[0]["format"] == wires[1]["format"] and wires[2]["format"] == wires[3]["format"]
    assert wires[0]["format"] != wires[2]["format"]


def test_checked_module_imports_compose_before_the_next_receiver_candidate(tmp_path, monkeypatch):
    run, result, wires = _cli(tmp_path / "raw", monkeypatch, SOURCE, "read() returns 8\nfixed() returns 8", iter([
        (_body("read", {"line": "import math as rounded"}, {"line": "return rounded.floor(8.9)"}), {}),
        (_body("read", {"line": "from itertools import chain as joined"}, {"line": "return rounded.floor(6.9)"}), {}),
        (_body("read", {"line": "return rounded.floor(6.9) + len(list(joined([1], [2])))"}), {}),
    ]), 3)
    first, second, last = result["attempts"]
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert first["next_action"] == second["next_action"] == "construct_module_binding"
    assert first["behavioral_observation"] is second["behavioral_observation"] is None
    assert "candidate" not in first and "candidate" not in second
    assert "imports" in wires[0]["format"]["properties"]
    assert all("imports" not in wire["format"]["properties"] for wire in wires[1:])
    assert first["construction_move"]["binding"]["statement"] == "import math as rounded"
    assert second["construction_move"]["prior_form"] == first["construction_move"]
    assert last["wire_construction"]["fixed_module_import"]["statement"] == (
        "import math as rounded\nfrom itertools import chain as joined"
    )
    assert last["selected"] and not last["lost"]
    assert ast.unparse(ast.parse(Path(result["selected"]).read_text()).body[1]) == "from itertools import chain as joined"
    assert all(not (run / f"attempt_{i:02d}" / "candidate").exists() for i in (1, 2))


@pytest.mark.parametrize("edit, before, expected, checked", [
    ({"local": "7"}, "return missing + 1", 8, "missing = 7"),
    ({"import": "from math import floor as missing"}, "return missing(7.5)", 7, "from math import floor as missing"),
])
def test_checked_binding_alternatives_reach_the_normal_cli_observer(tmp_path, monkeypatch, edit, before, expected, checked):
    if not any(shutil.which(tool) for tool in ("ruff", "ty")):
        pytest.skip("requires binding corroboration")
    source = f"class Meter:\n    def read(self): {before}\n    def fixed(self): return 8\n"
    reply = {"replacement": edit}
    _, result, wires = _cli(tmp_path / "raw", monkeypatch, source, f"read() returns {expected}\nfixed() returns 8",
                             iter([(reply, {})]), 1)
    assert _holds(reply, wires[0]["format"]) == ""
    assert result["outcome"] == "checked_histories", result["residuals"]
    [entry] = result["attempts"]
    assert entry["binding_followup"]["execution"] == "returned"
    assert entry["selected"] and not entry["lost"]
    selected = Path(result["selected"]).read_text()
    assert checked in selected and before in selected


@pytest.mark.parametrize("reply, code", [
    ('{"replacement":{"local":"4"}}', "binding_edit"),
    ('{"replacement":{"import":"from math import floor as other"}}', "binding_edit"),
    ('{"replacement":{"import":"import subprocess as rest"}}', "imports"),
    ('{"replacement":{"import":"from math import floor as rest, ceil"}}', "binding_edit"),
    ('{"replacement":{"local":"1","import":"import math as rest"}}', "payload"),
    ('{"replacement":"(other := 1)"}', "declaration"),
    ('{"replacement":"quantity; pass"}', "payload"),
    ('{"replacement":"for item in items:"}', "statement_role"),
])
def test_checked_site_refuses_ambiguous_or_unadmitted_fills(reply, code):
    frame = {"source": TRIAL, "starter": TRIAL, "module": None}
    expr = ast.parse(TRIAL).body[0].body[0].body[0].value.left
    site = {"name": "rest", "line": expr.lineno, "column": expr.col_offset,
            "end_line": expr.end_lineno, "end_column": expr.end_col_offset}
    digest = hashlib.sha256(TRIAL.encode()).hexdigest()
    warrant = {"type": "checked_binding_prerequisite", "method": "double", "site": site,
               "slot": {"path": [0, "value", "left"], "incumbent": {"_type": "Name", "id": "rest", "ctx": "Load"}},
               "source_sha256": digest, "behavior_basis": "basis", "observation_sha256": "row", "observer_sha256": "observer"}
    plan = receiver_ast.plan(frame, TRIAL, {"scope": ["double"], "source_sha256": digest,
                                          "behavior_basis": "basis", "warrant": warrant}, "basis")
    result = receiver_ast.decode(frame, TRIAL, reply, plan, basis="basis")
    assert result["code"] == "construction:" + code and "source" not in result
    if code == "statement_role":
        assert result["site"]["remedy"] == {
            "for": "for item in items:", "body": [{"line": "action(item)"}],
        }


@pytest.mark.parametrize("form", ["expression", "body"])
def test_exact_expression_and_body_share_the_whole_assembled_exclusion(form):
    frame = {"source": TRIAL, "starter": TRIAL, "module": None}
    expr = ast.parse(TRIAL).body[0].body[0].body[0].value.left
    site = {"name": "rest", "line": expr.lineno, "column": expr.col_offset,
            "end_line": expr.end_lineno, "end_column": expr.end_col_offset}
    digest = hashlib.sha256(TRIAL.encode()).hexdigest()
    warrant = {"type": "checked_binding_prerequisite", "method": "double", "site": site,
               "slot": {"path": [0, "value", "left"], "incumbent": {"_type": "Name", "id": "rest", "ctx": "Load"}},
               "source_sha256": digest, "behavior_basis": "basis", "observation_sha256": "row",
               "observer_sha256": "observer"}
    if form == "expression":
        generate, alternative = ("quantity", "(quantity)"), "quantity + 1"
        heading = "Editable expression: double."
    else:
        warrant = {"type": "semantic_epoch", "behavior_basis": "basis", "source_sha256": digest}
        generate = ('{"body":"return quantity + rest"}', '{"body":"return (quantity) + rest"}')
        alternative = '{"body":"return quantity + 1"}'
        heading = "Editable method scope: double."
    route = {"scope": ["double"], "source_sha256": digest, "behavior_basis": "basis", "warrant": warrant}
    plan = receiver_ast.plan(frame, TRIAL, route, "basis", version=receiver_ast.CURRENT_VERSION)
    candidate = receiver_ast.decode(frame, TRIAL, generate[0], plan, basis="basis")["source"]
    item = {
        "ast_sha256": receiver_ast.source_ast_sha256(candidate), "source_sha256": digest,
        "rejected_source_sha256": hashlib.sha256(candidate.encode()).hexdigest(),
        "context": {"behavior_basis": "basis"}, "baseline_observation": "row", "candidate_observation": "trial",
        "checked_realization": {
            "python_diff": receiver_ast.realization_diff(TRIAL, candidate),
            "transition": "interface:probe_no_change", "changed_checks": [],
        },
    }
    plan = receiver_ast.plan(frame, TRIAL, route, "basis", version=receiver_ast.CURRENT_VERSION,
                             exclusions=[{"id": receiver_reasoning._identity(item), **item}])
    request = receiver_communication.exclusion_instruction(plan)
    assert heading in request
    assert "+        return quantity + rest" in request
    for spelling in generate:
        refused = receiver_ast.decode(frame, TRIAL, spelling, plan, basis="basis")
        assert refused["code"] == "construction:checked_rejected_ast"
        assert refused["proposal_sha256"] == item["ast_sha256"]
    admitted = receiver_ast.decode(frame, TRIAL, alternative, plan, basis="basis")
    assert admitted["outcome"] == "written"


def test_compact_cell_roles_preserve_python_contexts():
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis")
    data = _body("read", {"line": "total: int = 0"}, {"line": "items = [n for n in range(6) if 1 <= n < 4]"}, {
        "for": "for position, value in enumerate(items):", "body": [
            {"line": "total += position * value"},
            {"if": "(active := True):", "body": [{"line": "self.items[position] = value"}]},
        ],
    }, {"line": "del self.items[0]"}, {"line": "return total"})
    patch = receiver_ast.decode(frame, SOURCE, json.dumps(data), plan, basis="basis")
    assert patch["outcome"] == "written", patch
    method = ast.parse(patch["source"]).body[0].body[0]
    annotation, comprehension, loop, deletion, _ = method.body
    assert isinstance(annotation.target.ctx, ast.Store)
    assert isinstance(comprehension.value.generators[0].target.ctx, ast.Store)
    comparison = comprehension.value.generators[0].ifs[0]
    assert [type(op) for op in comparison.ops] == [ast.LtE, ast.Lt]
    assert isinstance(comparison.comparators[0].ctx, ast.Load)
    assert isinstance(loop.target.ctx, ast.Store) and all(isinstance(n.ctx, ast.Store) for n in loop.target.elts)
    assert isinstance(loop.body[1].test, ast.NamedExpr) and loop.body[1].test.value.value is True
    assert isinstance(loop.body[1].body[0].targets[0].ctx, ast.Store)
    assert isinstance(deletion.targets[0].ctx, ast.Del) and isinstance(deletion.targets[0].value.ctx, ast.Load)


@pytest.mark.parametrize("statement", [
    "if True: return 2",
    {"line": "x = 1\nreturn x"},
    {"line": "import math"},
    {"line": "return 1; return 2"},
    {"line": "def illegal(): return 1"},
    {"def": "illegal(): pass", "body": [_return(1)]},
    {"if": "if True: return 2", "body": [_return(1)]},
    {"if": "while True:", "body": [_return(1)]},
    {"if": "if if True:", "body": [_return(1)]},
    {"if": "True", "while": "True", "body": [_return(1)]},
    {"for": "target in ()", "in": "items", "body": [_return(1)]},
    {"for": "f() in items", "body": [_return(1)]},
    {"match": "match +1:", "cases": [{"case": "_", "body": [_return(1)]}]},
    {"_type": "Return", "value": {"_type": "Constant", "value": 8}},
])
def test_compact_cells_do_not_give_a_role_a_hidden_suite(statement):
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis")
    result = receiver_ast.decode(frame, SOURCE, json.dumps(_body("read", statement)), plan, basis="basis")
    assert result["outcome"] == "refused"
    assert result["site"]["path"].startswith("$.bodies.read[0]")


def test_whole_headers_agree_with_unprefixed_clauses():
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis")
    replies = [_body("read", {"if": clause, "body": [{"line": "return str(item)"}]}, _return("old"))
               for clause in ("if item := 2:", "item := 2:", "item := 2")]
    patches = [receiver_ast.decode(frame, SOURCE, json.dumps(reply), plan, basis="basis") for reply in replies]
    assert all(patch == patches[0] for patch in patches)
    assert patches[0]["outcome"] == "written"
    tree = ast.parse(patches[0]["source"])
    assert isinstance(tree.body[0].body[0].body[0].test, ast.NamedExpr)


def test_v5_misplaced_loop_redirects_the_actual_next_writer_request(tmp_path, monkeypatch):
    wrong = _body("read", {"line": "for item in range(1):"})
    correct = _body("read", {
        "for": "for item in range(1):",
        "body": [{"line": "match = 'a:b'"}, _return("new")],
    }, _return("old"))
    run, result, wires = _cli(tmp_path / "raw", monkeypatch, SOURCE, PROSE,
                             iter([(wrong, {}), (correct, {})]), 2)
    first, second = result["attempts"]
    assert result["outcome"] == "checked_histories"
    assert first["code"] == "construction:statement_role" and first["behavioral_observation"] is None
    assert not (run / "attempt_01" / "candidate").exists()
    [refusal] = second["checked_refusals"]
    assert refusal["site"]["path"] == "$.bodies.read[0].line"
    remedy = refusal["site"]["remedy"]
    assert remedy == {"for": "for item in items:", "body": [{"line": "action(item)"}]}
    assert _holds(_body("read", remedy), wires[1]["format"]) == ""
    assert json.dumps(remedy) in wires[1]["messages"][-1]["content"]


@pytest.mark.parametrize(("text", "selector"), [
    ("if True: return 'a:b;#'", "if"),
    ("while True: return 'a:b;#'", "while"),
    ("for item in ('a:b;#',): return item", "for"),
    ("with acquire() as handle: return handle", "with"),
])
def test_equivalent_inline_statement_reuses_the_exact_structural_gate(text, selector):
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis")
    raw = json.dumps(_body("read", {"line": text}))
    original = receiver_ast.decode(frame, SOURCE, raw, plan, basis="basis")
    assert original["code"] == "construction:statement_role"
    patch, normalized, receipt = receiver_ast.recover_inline(frame, SOURCE, raw, plan, basis="basis")
    assert patch == receiver_ast.decode(frame, SOURCE, normalized, plan, basis="basis")
    assert patch["outcome"] == "written"
    [form] = json.loads(normalized)["bodies"]["read"]
    assert selector in form and set(form) == {selector, "body"}
    method = ast.parse(patch["source"]).body[0].body[0]
    assert ast.dump(method.body[0]) == ast.dump(ast.parse(text).body[0])
    assert receipt["original_refusal"] == original
    assert receiver_ast.recover_inline(frame, SOURCE, raw, plan, basis="stale") is None


@pytest.mark.parametrize("statement", [
    {"line": "if True: return 1; return 2"},
    {"line": "if True: return 1 # comment"},
    {"line": "if True:\n    return 1"},
    {"line": "if True: import math"},
    {"line": "def wrong(): return 1"},
    {"if": "if True: return 'new'", "body": [_return("wrong")]},
    "if True: return 'new'",
])
def test_inline_recovery_does_not_steal_other_grammar_roles(statement):
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis")
    raw = json.dumps(_body("read", statement))
    assert receiver_ast.recover_inline(frame, SOURCE, raw, plan, basis="basis") is None


def test_current_v5_recovers_multiple_inline_cells_and_verifies_both_replies(tmp_path, monkeypatch):
    raw = _body("read", {"line": "if False: return 'bad'"}, {"if": "True", "body": [
        {"line": "for token in ('new',): return token"},
    ]})
    wire_reply = json.dumps(raw, indent=2).replace("\n", "\r\n")
    capture = tmp_path / "raw"
    run, result, wires = _cli(capture, monkeypatch, SOURCE, PROSE, iter([(wire_reply, {})]), 1)
    assert result["outcome"] == "checked_histories" and len(wires) == 1, result["residuals"]
    [attempt] = result["attempts"]
    assert attempt["selected"]
    normalization = attempt["inline_normalization"]
    assert [row["path"] for row in normalization["changes"]] == ["$.bodies.read[0].line", "$.bodies.read[1].body[0].line"]
    attempt_dir = run / "attempt_01"
    assert _read(attempt_dir / "reply.txt") == raw
    assert (attempt_dir / "reply.txt").read_bytes() == wire_reply.encode()
    assert _holds(_read(attempt_dir / "normalized_reply.json"), wires[0]["format"]) == ""

    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "run_id": "inline-recovery", "project_id": "Uroboros", "family_id": "receiver",
        "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
        "inputs": ["brief.txt", "meter.py"], "provenance": "run/brief.json",
    }))
    bundle = tmp_path / "bundle"
    record = record_run.pack(capture, case, bundle)
    assert record_run.verify(bundle) == record
    event = "run:receiver_attempt:1"
    before = session_arc.question(bundle, record, event)
    after = session_arc.outcome(bundle, record, event)["answers"]
    assert "inline_normalization" not in before
    assert after["inline_normalization"][0]["value"] == normalization
    assert after["normalized_reply"][0]["value"] == _read(attempt_dir / "normalized_reply.json")
    (attempt_dir / "normalized_reply.json").write_text(json.dumps(_body("read", _return("forged"))))
    with pytest.raises(ValueError, match="Unbound inline normalization"):
        record_run.pack(capture, case, tmp_path / "tampered")


def test_inline_form_cannot_clear_an_ast_no_op_or_open_an_archived_version():
    source = SOURCE.replace("def read(self) -> str: return 'old'", "def read(self) -> str:\n        if True: return 'old'")
    frame = {"source": source, "starter": source, "module": None}
    raw = json.dumps(_body("read", {"line": "if True: return 'old'"}))
    current = receiver_ast.plan(frame, source, None, "basis")
    patch, _, _ = receiver_ast.recover_inline(frame, source, raw, current, basis="basis")
    assert patch["code"] == "construction:no_op"
    for version in (*receiver_ast.ARCHIVED_VERSIONS[:-1], receiver_ast.PYTHON_VERSION):
        archived = receiver_ast.plan(frame, source, None, "basis", version=version)
        assert receiver_ast.recover_inline(frame, source, raw, archived, basis="basis") is None


def test_archived_ast_constructor_stays_on_its_versioned_wire():
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    old = receiver_ast.plan(frame, SOURCE, None, "basis", version=receiver_ast.ARCHIVED_VERSION)
    current = receiver_ast.plan(frame, SOURCE, None, "basis")
    raw = json.dumps(_body("read", {"_type": "Return", "value": {"_type": "Constant", "value": "new"}}))
    assert receiver_ast.decode(frame, SOURCE, raw, old, basis="basis")["outcome"] == "written"
    assert receiver_ast.decode(frame, SOURCE, raw, current, basis="basis")["code"] == "construction:payload"
    assert old["schema"] != current["schema"]


@pytest.mark.parametrize("wrong", [
    "if ready:\n    return value",
    {"expr": "if ready: return value"},
    {"if": "if ready:", "body": [{"return": "value"}]},
])
def test_misplaced_block_has_a_located_opcode_remedy_in_next_request(tmp_path, monkeypatch, wrong):
    run, result, wires = _cli(tmp_path / "raw", monkeypatch, SOURCE, PROSE, iter([
        (_body("read", wrong), {}),
        (_body("read", {"if": "True", "body": [{"return": "'new'"}]}, {"return": "'old'"}), {}),
    ]), 2, wire_version=receiver_ast.OPCODE_VERSION)
    first, second = result["attempts"]
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert first["code"] == "construction:statement_role" and first["behavioral_observation"] is None
    assert not (run / "attempt_01" / "candidate").exists()
    [refusal] = second["checked_refusals"]
    site = refusal["site"]
    assert site["selector"] == "if" and site["path"].startswith("$.bodies.read[0]")
    assert site["remedy"] == {"if": "condition", "body": [{"expr": "action()"}]}
    message = wires[1]["messages"][-1]["content"]
    assert "Cell " + site["path"] in message
    assert json.dumps(site["remedy"]) in message
    assert "expected an indented block" not in message


@pytest.mark.parametrize("statement, fill, kind", [
    ("return first_missing + second_missing", {"local": "2"}, "local"),
    ("return first_missing(2.5) + second_missing", {"import": "from math import floor as first_missing"}, "import"),
])
def test_binding_insertions_continue_only_as_a_disjoint_trial(tmp_path, monkeypatch, statement, fill, kind):
    if not any(shutil.which(tool) for tool in ("ruff", "ty")):
        pytest.skip("requires binding corroboration")
    source = f"class Meter:\n    def read(self): {statement}\n    def fixed(self): return 8\n"
    run, result, wires = _cli(tmp_path / "raw", monkeypatch, source, "read() returns 4\nfixed() returns 8",
                             iter([({"replacement": fill}, {}), ({"replacement": "2"}, {})]), 2)
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, second = result["attempts"]
    trial = first["prerequisite_trial"]
    assert trial["binding_edit"]["kind"] == kind
    assert trial["old_slot"]["path"] != trial["next_slot"]["path"]
    assert first["next_action"] == "continue_binding_trial"
    assert not first["selected"] and first["gained"] == first["lost"] == []
    assert second["baseline"] == first["candidate"] and second["behavioral_incumbent"] == first["baseline"]
    assert second["construction"]["warrant"]["trial"] == trial
    assert set(wires[1]["format"]["properties"]) == {"replacement"}
    _projection_control(tmp_path, run.parent, "trial")


def test_lookup_introduced_inside_a_local_assignment_does_not_advance_trial(tmp_path, monkeypatch):
    if not any(shutil.which(tool) for tool in ("ruff", "ty")):
        pytest.skip("requires binding corroboration")
    source = "class Meter:\n    def read(self): return missing + 1\n    def fixed(self): return 8\n"
    _, result, wires = _cli(tmp_path / "raw", monkeypatch, source, "read() returns 4\nfixed() returns 8", iter([
        ({"replacement": {"local": "new_missing"}}, {}),
        (_body("read", _return(4)), {}),
    ]), 2)
    first, second = result["attempts"]
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert first["binding_followup"]["execution"] == "different_lookup_failure"
    assert "prerequisite_trial" not in first
    assert first["baseline"] == second["baseline"]
    assert "bodies" in wires[1]["format"]["properties"]


@pytest.mark.parametrize("codec", ["opcodes", "constituents"])
def test_wire_roundtrip_handles_binding_and_control_roles(codec):
    from uroboros.harness import receiver_cells, receiver_constituents

    compiler = receiver_cells if codec == "opcodes" else receiver_constituents

    program = """\
def f(x, items):
    type Pair[T] = tuple[T, T]
    a = b = a1, b1 = (1, 2)  # type: tuple[int, int]
    (a): int = 0
    x += 1
    with resource() as (left, right):  # type: tuple[int, int]
        x = left
    for t, u in items:  # type: tuple[int, int]
        del t, u
    def g(arg):
        # type: (int) -> int
        nonlocal x
        assert x > 0, 'positive'
        return arg
    try:
        match x:
            case {'name': val} if val:
                return val
    except ValueError as error:
        raise TypeError() from error
    finally:
        cleanup()
    return
"""
    body = ast.parse(program, type_comments=True).body[0].body
    cells = list(map(compiler.encode_statement, body))
    lowered = compiler.suite(cells, "$.body")
    assert [ast.dump(node) for node in lowered] == [ast.dump(node) for node in body]


def test_archived_leaf_wire_keeps_original_schema_and_decoder():
    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    v3 = receiver_ast.plan(frame, SOURCE, None, "basis", version=receiver_ast.LEAF_VERSION)
    v4 = receiver_ast.plan(frame, SOURCE, None, "basis", version=receiver_ast.OPCODE_VERSION)
    raw = json.dumps(_body("read", "return 'new'"))
    assert "'simple statement per string'" not in v4["instruction"]
    assert "simple statement per string" in v3["instruction"]
    assert _holds(json.loads(raw), v3["schema"]) == ""
    assert _holds(json.loads(raw), v4["schema"]) != ""
    assert receiver_ast.decode(frame, SOURCE, raw, v3, basis="basis")["outcome"] == "written"
    assert receiver_ast.decode(frame, SOURCE, raw, v4, basis="basis")["outcome"] == "refused"

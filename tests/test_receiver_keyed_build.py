"""The installed build entrance carries changed keyed law, prediction and repair together."""

import ast
import json
import textwrap
from copy import deepcopy
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import (
    build,
    contract,
    detective,
    model,
    receiver_constituents,
    receiver_keyed,
)

SOURCE = """\
class Supply:
    def __init__(this): ...
    def book(this, amount: int, label: str) -> None: raise NotImplementedError
    def amount_for(this, label: str) -> int: raise NotImplementedError
    def different_labels(this) -> int: raise NotImplementedError
"""
BRIEF = """\
Requirements:
- __init__():
  Start with an empty registry.
- book(amount: int, label: str) -> None:
  Store label with value amount in the registry and return None.
  {policy}
- amount_for(label: str) -> int:
  Return the stored value for label from the registry.
  Raise KeyError if label is absent.
- different_labels() -> int:
  Return the size of the registry.
"""
POLICIES = {
    "replace": "Replace the existing value if label is already in the registry.",
    "refuse": "Raise ValueError if label is already in the registry, without changing the registry.",
}
COMMON = {
    "__init__": "this.stock = {}",
    "book": "this.stock[label] = amount",
    "amount_for": "return this.stock[label]",
    "different_labels": "return len(this.stock)",
}


def _v5_reply(bodies):
    return json.dumps({"bodies": {
        name: [receiver_constituents.encode_statement(s) for s in ast.parse(body).body]
        for name, body in bodies.items()
    }}), {"done_reason": "stop"}


def _reply(bodies):
    cls, = ast.parse(SOURCE).body
    definitions = [f"def {node.name}({ast.unparse(node.args)}):\n" + textwrap.indent(bodies[node.name], "    ")
                   for node in cls.body if node.name in bodies]
    return "\n\n".join(definitions), {"done_reason": "stop"}


def _case_for(tmp_path):
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "run_id": "keyed-opening", "project_id": "Uroboros", "family_id": "receiver",
        "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["out"],
        "inputs": ["brief.txt", "supply.py"], "provenance": "out/brief.json",
    }))
    return case


@pytest.mark.parametrize("inline", [True, False], ids=["inline", "historical-projection"])
def test_rejected_trial_uses_entering_exclusions(tmp_path, monkeypatch, inline, archived_v5_receiver_wire):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the normal candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, out = (raw / name for name in ("supply.py", "brief.txt", "out"))
    source.write_text(f"""\
class Supply:
    def __init__(this): {COMMON["__init__"]}
    def book(this, amount: int, label: str) -> None: {COMMON["book"]}
    def amount_for(this, label: str) -> int: {COMMON["amount_for"]}
    def different_labels(this) -> int: {COMMON["different_labels"]}
""")
    brief.write_text(BRIEF.format(policy=POLICIES["refuse"]))
    replies = iter([
        [{"line": "if True: this.stock[label] = amount"}],
        [{"line": "if label in this.stock: raise ValueError"}, {"line": COMMON["book"]}],
    ])

    def write(_endpoint, _payload, _timeout, _api):
        nodes = next(replies)
        if not inline:
            body = "\n".join(node["line"].replace(": ", ":\n    ", 1) for node in nodes)
            return _v5_reply({"book": body})
        return json.dumps({"bodies": {"book": nodes}}), {"done_reason": "stop"}

    monkeypatch.setattr(model, "chat", write)
    original = build.build
    monkeypatch.setattr(build, "build", lambda *args, **kwargs: original(*args, **kwargs, chat=write))
    status = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                            "--path", source.name, "--out", str(out), "--interface-attempts", "2"])
    result = json.loads((out / "build.json").read_text())
    assert status == 0, result["residuals"]
    first, second = result["attempts"]
    assert ("inline_normalization" in first) is inline
    assert ("inline_normalization" in second) is inline
    assert not first["selected"] and first["receiver_progress"]["preserved"]
    assert not first["receiver_progress"]["progress"]
    assert second["selected"] and second["receiver_progress"]["completed_prefix_gains"]
    [exclusion] = second["wire_construction"]["exclusions"]
    assert exclusion["rejected_source_sha256"] == first["candidate"]
    case = _case_for(tmp_path)
    bundle = tmp_path / "bundle"
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    cut = session_arc.question(bundle, record, "out:receiver_attempt:2")
    assert cut["wire_construction"]["exclusions"] == [exclusion]
    assert "inline_normalization" not in cut
    assert record["semantic"]["receiver_projection"] == record_run.RECEIVER_PROJECTION

    if not inline:
        historical = record_run._record(raw, json.loads(case.read_text()), receiver_projection=None)
        historical_cut = session_arc.question(bundle, historical, "out:receiver_attempt:2")
        assert "wire_construction" not in historical_cut
        (bundle / "record.json").write_text(json.dumps(historical))
        assert record_run.verify(bundle) == historical
        return

    del record["semantic"]["receiver_projection"]
    (bundle / "record.json").write_text(json.dumps(record))
    with pytest.raises(ValueError, match="Unbound inline normalization"):
        record_run.verify(bundle)

    decision = out / "attempt_01/decision.json"
    original = json.loads(decision.read_text())
    for when, edit in (("altered", {"progress": True}), ("missing", None)):
        native = deepcopy(original)
        summary = deepcopy(result)
        for attempt in (native, summary["attempts"][0]):
            if edit is None:
                del attempt["receiver_progress"]
            else:
                attempt["receiver_progress"].update(edit)
        decision.write_text(json.dumps(native))
        (out / "build.json").write_text(json.dumps(summary))
        with pytest.raises(ValueError, match="receiver progress differs from the checked observations"):
            record_run.pack(raw, case, tmp_path / when)
        replay = bundle / "raw" / out.name
        (replay / "attempt_01/decision.json").write_text(json.dumps(native))
        (replay / "build.json").write_text(json.dumps(summary))
        with pytest.raises(ValueError, match="receiver progress differs from the checked observations"):
            record_run.verify(bundle)


@pytest.mark.parametrize("policy", ["replace", "refuse"])
def test_ordinary_build_checks_the_changed_transition_and_issues_scoped_repair(tmp_path, monkeypatch, policy):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the normal candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, out = (raw / name for name in ("supply.py", "brief.txt", "out"))
    source.write_text(SOURCE)
    brief.write_text(BRIEF.format(policy=POLICIES[policy]))
    requests = []

    def write(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        if len(requests) == 1:
            return _reply(COMMON)
        assert policy == "refuse" and len(requests) == 2
        return _reply({"book": "if label in this.stock:\n    raise ValueError\nthis.stock[label] = amount"})

    monkeypatch.setattr(model, "chat", write)
    exit_code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                               "--path", source.name, "--out", str(out), "--interface-attempts", "2"])
    result = json.loads((out / "build.json").read_text())
    assert exit_code == 0, result["residuals"]
    plan = json.loads((out / "receiver_keyed.json").read_text())
    assert plan["relation"]["duplicate"] == policy
    trace = plan["traces"]["same_key:value"]["steps"]
    assert trace[-1]["expect"] == {"return": 7 if policy == "replace" else 3}
    assert trace[1]["expect"] == ({"return": None} if policy == "replace" else {"raises": "ValueError"})
    assert plan["basis"] in requests[0]["messages"][-1]["content"]
    assert "Define only these methods:" not in requests[0]["messages"][0]["content"]
    assert result["attempts"][0]["opening_authority"] == plan["basis"]
    checked = json.loads((out / "receiver_opening_checked.json").read_text())
    assert checked["source_sha256"] == result["selected_sha256"]
    if policy == "refuse":
        assert len(requests) == 2
        assert "format" not in requests[1]
        assert "Define only these methods: book." in requests[1]["messages"][0]["content"]
        attempt = result["attempts"][1]
        warrant = attempt["construction"]["warrant"]
        assert warrant["standing"] == "contradiction" and warrant["link"]["law"] == "refuse"
        assert warrant["source_sha256"] == attempt["baseline"]
        assert warrant["protected"] and warrant["row"] in requests[1]["messages"][-1]["content"]
    else:
        assert len(requests) == 1
    bundle = tmp_path / "bundle"
    record = record_run.pack(raw, _case_for(tmp_path), bundle)
    assert record_run.verify(bundle) == record
    event = "out:semantic_question:1"
    before = session_arc.question(bundle, record, event)
    after = session_arc.outcome(bundle, record, event)["answers"]
    assert before["plan"] == plan and "observation" not in before
    assert after["checked_action"][0]["value"] == checked

    if policy == "refuse":
        successor = "out:receiver_attempt:2"
        verified = session_arc.question(bundle, record, successor)
        assert verified["construction_warrant"] == warrant
        decision = out / "attempt_02" / "decision.json"
        wrong = json.loads(decision.read_text())
        wrong["construction"]["warrant"]["row"] = "history:127:127"
        decision.write_text(json.dumps(wrong))
        with pytest.raises(ValueError, match="unbound checked receiver opening successor"):
            record_run.pack(raw, _case_for(tmp_path), tmp_path / "tampered-successor-copy")

        request = out / "attempt_02" / "request.json"
        payload = json.loads(request.read_text())
        message = payload["messages"][-1]
        message["content"] = message["content"].replace(json.dumps(warrant, ensure_ascii=False),
                                                        json.dumps(wrong["construction"]["warrant"], ensure_ascii=False))
        from uroboros.harness import interface_calls

        wrong["wire_construction"]["rendering"]["request_sha256"] = interface_calls.request_sha256(payload)
        result["attempts"][1] = wrong
        decision.write_text(json.dumps(wrong))
        (out / "build.json").write_text(json.dumps(result))
        request.write_text(json.dumps(payload))
        with pytest.raises(ValueError, match="checked receiver opening successor differs from its observation"):
            record_run.pack(raw, _case_for(tmp_path), tmp_path / "tampered-successor")
    else:
        native = out / "build.json"
        native_anchor = "/var/folders/derived/archive/out"
        selected_path = Path(result["selected"]).relative_to(out.resolve()).as_posix()
        result["artifacts"]["build"] = f"{native_anchor}/build.json"
        result["selected"] = f"/private{native_anchor}/{selected_path}"
        coverage = out / "receiver_coverage_checked.json"
        result["receiver_coverage_status"]["checked_scope"]["path"] = result["selected"]
        coverage.write_text(json.dumps(result["receiver_coverage_status"]))
        native.write_text(json.dumps(result))
        aliased = tmp_path / "native-alias"
        alias_record = record_run.pack(raw, _case_for(tmp_path), aliased)
        assert record_run.verify(aliased) == alias_record
        result["selected"] = f"/private{native_anchor}/unrelated/{selected_path}"
        native.write_text(json.dumps(result))
        with pytest.raises(ValueError, match="invalid receiver relation delivery path"):
            record_run.pack(raw, _case_for(tmp_path), tmp_path / "foreign-path")


def test_v3_recomputes_the_entering_opening_receipt_before_a_refused_writer(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the normal candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, out = (raw / name for name in ("supply.py", "brief.txt", "out"))
    source.write_text(SOURCE)
    brief.write_text(BRIEF.format(policy=POLICIES["replace"]))

    def withheld(*_args):
        raise model.TransportError("withheld")

    monkeypatch.setattr(model, "chat", withheld)
    assert contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                          "--path", source.name, "--out", str(out), "--interface-attempts", "1"]) == 1
    result = json.loads((out / "build.json").read_text())
    assert result["residuals"][0]["code"] == "interface:transport_unavailable"
    case = _case_for(tmp_path)
    valid = tmp_path / "valid-refusal"
    refusal_record = record_run.pack(raw, case, valid)
    assert record_run.verify(valid) == refusal_record
    entered = out / "receiver_opening_request.json"
    genuine = json.loads(entered.read_text())
    for key in ("authority", "source_sha256", "behavior_basis"):
        entered.write_text(json.dumps({**genuine, key: "0" * 64}))
        with pytest.raises(ValueError, match="unbound pre-runtime receiver opening request"):
            record_run.pack(raw, case, tmp_path / f"tampered-{key}")


def test_ordinary_keyed_opening_can_scope_a_concrete_starter_immediately(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the normal candidate sandbox")
    source, starter, brief, out = (tmp_path / name for name in ("supply.py", "starter.py", "brief.txt", "out"))
    source.write_text(SOURCE)
    concrete = ast.parse(SOURCE)
    for method in concrete.body[0].body:
        method.body = ast.parse(COMMON[method.name]).body
    starter.write_text(ast.unparse(concrete) + "\n")
    brief.write_text(BRIEF.format(policy=POLICIES["refuse"]))
    requests = []

    def write(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        return _reply({"book": "if label in this.stock:\n    raise ValueError\nthis.stock[label] = amount"})

    monkeypatch.setattr(model, "chat", write)
    assert contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                          "--starter", str(starter), "--path", source.name, "--out", str(out),
                          "--interface-attempts", "1"]) == 0
    [request] = requests
    assert "Define only these methods: book." in request["messages"][0]["content"]
    [attempt] = json.loads((out / "build.json").read_text())["attempts"]
    warrant = attempt["construction"]["warrant"]
    assert warrant["standing"] == "contradiction" and warrant["link"]["law"] == "refuse"
    assert warrant["observation"]["observed"] == {"return": None}
    assert warrant["protected"]


def test_extra_claim_and_unwarranted_preservation_stay_open():
    signatures = {
        "__init__": "def __init__(this):",
        "book": "def book(this, amount: int, label: str) -> None:",
        "amount_for": "def amount_for(this, label: str) -> int:",
        "different_labels": "def different_labels(this) -> int:",
    }
    prose = BRIEF.format(policy=POLICIES["refuse"])
    for changed in (
        prose + "A duplicate must replace the existing value.\n",
        prose.replace(", without changing the registry", ""),
    ):
        plan = receiver_keyed.prepare(changed, signatures)
        assert plan["code"] == "receiver_keyed:open" and "traces" not in plan


@pytest.mark.parametrize(("boundary", "minimum"), [("positive", 1), ("nonnegative", 0)])
def test_typed_guard_changes_zero_and_checks_boolean_and_preservation(boundary, minimum):
    signatures = {
        "__init__": "def __init__(this):",
        "book": "def book(this, amount: int, label: str) -> None:",
        "amount_for": "def amount_for(this, label: str) -> int:",
        "different_labels": "def different_labels(this) -> int:",
    }
    clause = f"Raise ValueError if amount is not an exact {boundary} integer, without changing the registry."
    prose = BRIEF.format(policy=POLICIES["replace"] + "\n  " + clause)
    plan = receiver_keyed.prepare(prose, signatures)
    assert plan["code"] == "receiver_keyed:ready" and plan["relation"]["integer_guard"]["minimum"] == minimum
    traces = plan["traces"]
    zero = traces["guard:at_zero:value"]["steps"]
    assert zero[1]["args"] == [0, "b"]
    assert zero[1]["expect"] == ({"raises": "ValueError"} if minimum else {"return": None})
    assert zero[-1]["expect"] == ({"raises": "KeyError"} if minimum else {"return": 0})
    boolean = traces["existing_key_after_guard:boolean:value"]["steps"]
    assert boolean[1]["args"][0] is True and boolean[1]["expect"] == {"raises": "ValueError"}
    assert boolean[-1]["args"] == ["a"] and boolean[-1]["expect"] == {"return": 3}

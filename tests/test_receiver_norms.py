"""Ordinary receiver builds distinguish normative references from examples."""

import ast
import json

import pytest

from scripts import record_run
from uroboros.harness import (
    contract,
    detective,
    model,
    receiver_constituents,
    receiver_norms,
    state_contract,
)

SIGNATURES = {
    "__init__": "def __init__(self):",
    "adjust": "def adjust(self, count: int) -> int:",
    "current": "def current(self) -> int:",
}


def test_catalogue_leaves_worked_literal_errors_with_literal_parser():
    prose = ("Requirements:\n"
             "`sample.adjust(count=count)` returns the updated count.\n"
             "current() returns current_count.\n"
             "Worked example:\n"
             "| Call | Expected |\n"
             "| --- | --- |\n"
             "| `current()` | returns `broken literal` |\n")
    norms = receiver_norms.catalog(prose, SIGNATURES)
    assert norms["excluded"] == [2, 3]
    assert [r["formals"] for r in norms["clauses"]] == [["count"], []]
    result = state_contract.derive(prose, SIGNATURES, norm_lines=norms["excluded"])
    assert result["code"] == "state_contract:syntax" and result["source"]["line"] == 7
    bad_formal = prose.replace("count=count", "missing=count")
    norms = receiver_norms.catalog(bad_formal, SIGNATURES)
    assert norms["excluded"] == [3]
    assert state_contract.derive(bad_formal, SIGNATURES, norm_lines=norms["excluded"])["source"]["line"] == 2


def test_new_requirements_section_does_not_inherit_prior_method():
    prose = ("- adjust(count: int) -> int:\n"
             "Examples:\n"
             "adjust(3) returns 3\n"
             "Requirements:\n"
             "  Validate count is a positive integer; else raise ValueError.\n")
    assert receiver_norms.catalog(prose, SIGNATURES) is None


def test_headed_numeric_refusal_enters_the_catalogue():
    prose = ("- adjust(count: int) -> int:\n"
             "  Raise ValueError if count is not a positive integer.\n"
             "Examples:\n"
             "adjust(3) returns 3\n")
    plan = receiver_norms.catalog(prose, SIGNATURES)
    assert plan["excluded"] == [] and plan["clauses"][0]["required"]
    assert plan["clauses"][0]["method"] == "adjust"


@pytest.mark.parametrize("condition,role", [
    ("quota is not a positive integer", "quota"),
    ("the meter is frozen", None),
])
def test_scoped_refusal_preserves_unknown_condition(condition, role):
    prose = ("- adjust(count: int) -> int:\n"
             f"  Raise ValueError if {condition}.\n"
             "Worked example:\n"
             "adjust(3) returns 3\n")
    row, = receiver_norms.catalog(prose, SIGNATURES)["clauses"]
    assert row["required"] and row.get("unbound_argument") == role


def _launch(tmp_path, monkeypatch, source, prose, answers):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the normal receiver observer")
    module, brief, out = (tmp_path / name for name in ("supply.py", "brief.txt", "result"))
    module.write_text(source)
    brief.write_text(prose)
    sent = []
    remaining = iter(answers)

    def transport(_endpoint, payload, _timeout, _api):
        sent.append(payload)
        reply = next(remaining)
        if isinstance(reply, Exception):
            raise reply
        return json.dumps(reply), {"done_reason": "stop"}

    monkeypatch.setattr(model, "chat", transport)
    code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(module),
                          "--path", module.name, "--out", str(out), "--interface-attempts", "2"])
    return code, out, sent


def _answer(bindings, *, decision="confirm", open_=()):
    return [
        {"answer": {"decision": "propose", "bindings": bindings, "non_normative": [], "open": list(open_)}},
        {"answer": {"decision": decision, "reason": "Source-to-role review for the fixture."}},
    ]


def _reply(name, body):
    return {"bodies": {name: [
        receiver_constituents.encode_statement(stmt) for stmt in ast.parse(body).body
    ]}}


def test_ordinary_natural_prose_grounding_drives_scoped_repair(tmp_path, monkeypatch):
    source = """\
class Shelf:
    def __init__(self): self.stock = {}
    def reserve(self, tag: str, amount: int) -> None: self.stock[tag] = amount
    def amount_for(self, tag: str) -> int: return self.stock[tag]
    def number(self) -> int: return len(self.stock)
"""
    prose = """\
Requirements:
Initially the shelf has no reservations.
`reserve(tag, amount)` records the quantity against that label and returns None.
Keep the earlier quantity when a reservation for the same label arrives again.
`amount_for(tag)` gives the recorded quantity and raises KeyError if the label is missing.
`number()` returns the count of distinct reservation labels.
Worked example:
reserve("known", 6) returns None
number() returns 1
"""
    bindings = [
        {"effect": "empty", "method": "__init__", "lines": [2]},
        {"effect": "write", "method": "reserve", "key": "tag", "value": "amount", "lines": [3]},
        {"effect": "preserve", "method": "reserve", "key": "tag", "lines": [4]},
        {"effect": "value", "method": "amount_for", "key": "tag", "lines": [5]},
        {"effect": "absent", "method": "amount_for", "key": "tag", "exception": "KeyError", "lines": [5]},
        {"effect": "count", "method": "number", "lines": [6]},
    ]
    code, out, sent = _launch(tmp_path, monkeypatch, source, prose, [
        {"answer": {"answers": {"P1": {"return": 6}, "P2": {"return": 1}}}},
        {"answer": {"decision": "confirm", "reason": "The known reservation has value 6 and contributes one label."}},
        {"answer": {"decision": "bind", "operations": ["reserve"]}},
        {"answer": {"decision": "outside", "reason": "The recorded quantity is 6."}},
        *_answer(bindings), _reply("reserve", "self.stock.setdefault(tag, amount)"),
    ])
    assert code == 0
    authority = json.loads((out / "receiver_roles.json").read_text())["authority"]
    assert authority["independence"] == "known" and authority["author"] != authority["confirmer"]
    plan = json.loads((out / "receiver_keyed.json").read_text())
    assert plan["relation"]["duplicate"] == "preserve"
    assert plan["traces"]["same_key:value"]["steps"][-1]["expect"] == {"return": 3}
    assert plan["basis"] in sent[-1]["messages"][-1]["content"]
    assert json.loads((out / "build.json").read_text())["observations_passed"] > 2
    argv = ["uroboros", "build", "brief.txt", "--interface", "supply.py"]
    (tmp_path / "provenance.json").write_text(json.dumps({"argv": argv}))
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "project_id": "receiver", "family_id": "normative", "run_id": "reviewed",
        "split": "development", "mode": "scripted", "entrypoint": "build",
        "inputs": ["brief.txt", "supply.py"], "execution_roots": [out.name], "provenance": "provenance.json",
    }))
    raw = tmp_path / "raw"
    raw.mkdir()
    for name in ("brief.txt", "supply.py", "provenance.json", out.name):
        (tmp_path / name).rename(raw / name)
    bundle = tmp_path / "bundle"
    packed = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == packed
    receipt_path = raw / out.name / "receiver_roles.json"
    receipt = json.loads(receipt_path.read_text())
    receipt["calls"][1]["value"]["decision"] = "dissent"
    receipt_path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="keyed grounding"):
        record_run.pack(raw, case, tmp_path / "forged")


@pytest.mark.parametrize("decision", ["confirm", "dissent"])
def test_guard_uses_exact_example_prefix_and_independent_authority(tmp_path, monkeypatch, decision):
    source = """\
class Meter:
    def __init__(self): self.count = 0
    def start(self) -> None: self.count = 0
    def adjust(self, count: int) -> int: return count
"""
    prose = """\
Requirements:
`adjust(count)` raises ValueError when the count is not a positive exact integer.
Worked example:
start() returns None
adjust(4) returns 4
"""
    bindings = [{"effect": "integer_guard", "method": "adjust", "lines": [2],
                 "key": "count", "exception": "ValueError", "boundary": "positive",
                 "exact": True, "preserves": False}]
    code, out, sent = _launch(tmp_path, monkeypatch, source, prose, [
        *_answer(bindings, decision=decision), model.TransportError("intentional writer cutoff"),
    ])
    assert code == 1
    result = json.loads((out / "build.json").read_text())
    if decision == "dissent":
        assert len(sent) == 2 and not (out / "receiver_keyed.json").exists()
        observations = json.loads((out / "baseline" / "observations.json").read_text())
        assert [row["status"] for row in observations["rows"]] == ["passed", "passed"]
        assert [row["step"]["method"] for row in observations["rows"]] == ["start", "adjust"]
        assert result["residuals"][0]["code"] == "receiver_roles:review_open"
        return
    assert len(sent) == 3
    plan = json.loads((out / "receiver_keyed.json").read_text())
    assert plan["relation"]["valid_result"] == "unstated_by_guard"
    histories = plan["traces"]
    assert [row["method"] for row in histories["zero"]["steps"]] == ["start", "adjust"]
    assert histories["zero"]["steps"][0]["source"]["line"] == 4
    assert histories["zero"]["steps"][-1]["expect"] == {"raises": "ValueError"}
    assert histories["boolean"]["steps"][-1]["args"] == [True]
    assert list(sent[2]["format"]["properties"]["bodies"]["properties"]) == ["adjust"]
    assert result["residuals"][0]["code"] == "interface:transport_unavailable"

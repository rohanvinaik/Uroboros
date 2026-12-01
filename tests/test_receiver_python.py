"""Exercise the stock Python proposal wire and its construction-only retry."""

import ast
import json
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import build, contract, detective, model, receiver_ast

SOURCE = """class Meter:
    def read(self) -> str: return 'old'
    def fixed(self) -> int: return 8
"""
FRAME = {"source": SOURCE, "starter": SOURCE, "module": None}


def _plan(frame=FRAME, route=None, *, basis="history"):
    return receiver_ast.plan(frame, frame["starter"], route, basis, version=receiver_ast.PYTHON_VERSION)


def _decode(raw, plan=None, *, frame=FRAME):
    return receiver_ast.decode(frame, frame["starter"], raw, plan or _plan(frame), basis="history")


def test_python_suites_lower_to_the_archived_compiler_ast():
    source = "from meter_base import Meter\nclass Implemented(Meter): pass\n"
    frame = {**FRAME, "starter": source, "module": "meter_base"}
    raw = """```python
from meter_base import Meter
def read(self):
    if self.fixed() != 8:
        return "old"
    return "new" if self._ok() else "old"
def _ok(self): return True
```"""
    patch = _decode(raw, frame=frame)
    assert patch["outcome"] == "written", patch
    assert patch["methods"] == ["read", "_ok"]
    assert patch["source"].count("from meter_base import Meter") == 1
    typed = receiver_ast.plan(frame, source, None, "history", version=receiver_ast.COMPACT_VERSION)
    equivalent = {"bodies": {"read": [
        {"if": "if self.fixed() != 8:", "body": [{"line": 'return "old"'}]},
        {"line": 'return "new" if self._ok() else "old"'},
    ]}, "helpers": [{"def": "def _ok(self):", "body": [{"line": "return True"}]}]}
    compiled = _decode(json.dumps(equivalent), typed, frame=frame)
    assert compiled["outcome"] == "written", compiled
    assert ast.dump(ast.parse(patch["source"])) == ast.dump(ast.parse(compiled["source"]))


@pytest.mark.parametrize(("proposal", "code"), [
    ("def read(self, extra): return extra", "interface:signature_change"),
    ("@property\ndef read(self): return 'new'", "interface:descriptor"),
    ("def read(self): return 'new'\ndef read(self): return 'other'", "construction:duplicate_method"),
    ("class Meter:\n    counter = 1\n    def read(self): return 'new'", "interface:patch_member"),
    ("def read(self):\n    import math\n    return 'new'", "construction:declaration"),
    ("import os\ndef read(self): return 'new'", "interface:import"),
    ("read = lambda self: 'new'", "construction:scope"),
])
def test_offered_authority_is_checked_before_any_source_is_written(proposal, code):
    patch = _decode(proposal)
    assert patch["outcome"] == "refused" and patch["code"] == code, patch
    assert "source" not in patch


def test_python_repair_keeps_only_independently_checked_siblings():
    plan = _plan()
    raw = "def read(self)\n    return 'new'\n\ndef fixed(self): return 9\n"
    refusal = _decode(raw, plan)
    repair = receiver_ast.python_repair(FRAME, SOURCE, raw, plan, refusal, 1)
    assert repair["unresolved"] == ["read"]
    assert set(repair["retained"]) == {"fixed"}
    assert repair["standing"] == "checked_construction_only"
    narrowed = receiver_ast.continue_python(plan, repair)
    assert narrowed["schema"]["methods"] == ["read"]
    assert _decode("def read(self): return 'new'\ndef fixed(self): return 10", narrowed)["code"] == "construction:scope"
    result = _decode("def read(self): return 'new'", narrowed)
    assert result["outcome"] == "written", result
    assert result["methods"] == ["read", "fixed"]
    assert "return 9" in result["source"]


def test_scoped_python_echoes_leave_incumbent_ast_fixed():
    opening = _plan()
    scope = {"scope": ["read"], "source_sha256": opening["source_sha256"], "behavior_basis": "history"}
    plan = _plan(route=scope)
    reply = "def read(self) -> str: return 'old'\ndef fixed(self) -> int: return 8"
    noop = _decode(reply, plan)
    assert noop["code"] == "construction:no_op"
    assert noop["proposal_sha256"] == _decode("def read(self): return 'old'", plan)["proposal_sha256"]
    changed = _decode(reply.replace("'old'", "'new'"), plan)
    assert changed["outcome"] == "written" and changed["methods"] == ["read"]
    assert _decode(reply.replace("return 8", "return 9"), plan)["code"] == "construction:scope"
    assert _decode(reply.replace("-> int", "-> str"), plan)["code"] == "construction:scope"


def test_installed_build_replays_exact_sibling_and_refusal(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, output = raw / "meter.py", raw / "brief.txt", raw / "run"
    source.write_text(SOURCE)
    brief.write_text("read() returns 'new'\nfixed() returns 9\n")
    first = "def read(self)\n    return 'new'\n\ndef fixed(self): return 9\n"
    replies = iter([first, "```python\ndef read(self):\n    return 'new'\n```"])
    calls, original = [], build.build

    def chat(_endpoint, payload, _timeout, _api):
        calls.append(payload)
        assert "format" not in payload
        return next(replies), {}

    monkeypatch.setattr(build, "build", lambda *args, **kwargs: original(*args, **kwargs, chat=chat))
    monkeypatch.setattr(model, "chat", lambda *args, **kwargs: pytest.fail("unexpected live transport"))
    contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                   "--path", "meter.py", "--out", str(output), "--interface-attempts", "2"])
    result = json.loads((output / "build.json").read_text())
    assert result["outcome"] == "checked_histories", result.get("residuals")
    a, b = result["attempts"]
    assert a["next_action"] == "revise_unresolved_python_methods"
    assert a["behavioral_observation"] is None
    assert not (output / "attempt_01" / "candidate").exists()
    assert a["python_repair"] == b["wire_construction"]["python_repair"]
    assert a["wire_construction"]["schema_sha256"] != b["wire_construction"]["schema_sha256"]
    assert "def fixed(self): return 9" in calls[1]["messages"][0]["content"]
    assert "return 9" in Path(result["selected"]).read_text()
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "python:retained", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "replay", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": ["meter.py", "brief.txt"],
                                "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    question = session_arc.question(bundle, record, "run:receiver_attempt:2")
    answer = session_arc.outcome(bundle, record, "run:receiver_attempt:1")["answers"]
    assert answer["next_request"][0]["value"] == question["requests"][0]
    assert "candidate_observation" not in answer
    request = output / "attempt_02" / "request.json"
    modified = json.loads(request.read_text())
    modified["messages"][0]["content"] = modified["messages"][0]["content"].replace("return 9", "return 10")
    request.write_text(json.dumps(modified))
    with pytest.raises(ValueError, match="Unbound retained receiver proposal"):
        record_run.pack(raw, case, tmp_path / "tampered")


def test_live_wrapper_strings_match_original_python_patch_and_refuse_effects():
    from uroboros.harness import interface_shape

    frame = {"source": SOURCE, "starter": SOURCE, "module": None}
    plan = receiver_ast.plan(frame, SOURCE, None, "basis", version=receiver_ast.CURRENT_VERSION)
    strict = receiver_ast.plan(frame, SOURCE, None, "basis", version=receiver_ast.CURRENT_VERSION,
                               public_layout=False)
    wrapped = '"""Module text."""\nclass Meter:\n    """Class text."""\n    def read(self): return "new"'
    old = interface_shape.apply_patch(SOURCE, SOURCE, None, wrapped)
    decoded = receiver_ast.decode(frame, SOURCE, wrapped, plan, basis="basis")
    assert old["outcome"] == decoded["outcome"] == "written"
    assert old["source"] == decoded["source"]
    assert "Module text" not in decoded["source"] and "Class text" not in decoded["source"]
    assert receiver_ast.decode(frame, SOURCE, wrapped, strict, basis="basis")["outcome"] == "refused"

    for effectful in (
        wrapped.replace('"""Module text."""', 'print("outside")'),
        wrapped.replace('"""Class text."""', 'print("inside")'),
        wrapped.replace('"""Class text."""', 'f"{print(17)}"'),
    ):
        assert interface_shape.apply_patch(SOURCE, SOURCE, None, effectful)["outcome"] == "refused"
        assert receiver_ast.decode(frame, SOURCE, effectful, plan, basis="basis")["outcome"] == "refused"


def test_broad_python_preserves_lexical_definitions_and_rejects_dispatch_writes():
    from uroboros.harness import interface_shape

    source = "class Meter:\n    def score(self, items, /, *, offset=0): return -1\n"
    frame = {"source": source, "starter": source, "module": None}
    plan = receiver_ast.plan(frame, source, None, "basis", version=receiver_ast.CURRENT_VERSION)
    reply = """\
def score(self, items, /, *, offset=0):
    class Unit:
        weight = 2

    def score(self, numbers):
        return sum(numbers)

    return score(self, items) * Unit.weight + offset
"""
    old = interface_shape.apply_patch(source, source, None, reply)
    assert old["outcome"] == "written"
    assert receiver_ast.decode(frame, source, reply, plan, basis="basis")["source"] == old["source"]
    for statement in ("self.score = sum", "import math", "global score"):
        outside = reply.replace("    class Unit:", f"    {statement}\n    class Unit:")
        assert receiver_ast.decode(frame, source, outside, plan, basis="basis")["outcome"] == "refused"


def test_broad_python_preserves_definition_order_in_observed_source(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    base = "class Api:\n    def transform(self, x: float) -> int: raise NotImplementedError\n"
    starter = """\
from fixture_base import Api
from math import floor as transform

class Impl(Api):
    def __init__(self): pass
"""
    reply = """\
class Impl(Api):
    def _default(self, callback=transform):
        return callback(3.1)

    def transform(self, x):
        return self._default()
"""

    def writer(_endpoint, payload, _timeout, _api):
        assert "format" not in payload
        return reply, {}

    result = build.build({"path": "fixture_impl.py", "prose": "transform(5.0) returns 3\ntransform(1.0) returns 3",
                          "interface": {"source": base, "starter": starter, "module": "fixture_base"}},
                         tmp_path / "run", "qwen3.5-4b", chat=writer, interface_attempts=1)
    assert result["outcome"] == "checked_histories", result["residuals"]
    selected = Path(result["selected"]).read_text()
    assert selected.index("def _default") < selected.index("def transform")
    assert result["observations_passed"] == 2

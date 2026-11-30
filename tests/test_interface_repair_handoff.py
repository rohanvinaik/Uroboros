"""Verify the evidence, budget and construction the stock build actually sends."""

import json

import pytest

from uroboros.harness import build, detective

STARTER = """class DispatchBoard:
    def __init__(self):
        self.outbox = []
        self.display = ""
    def post(self, label: str) -> int:
        return len(label)
    def refresh(self):
        self.display = self.outbox[-1] if self.outbox else ""
    def read(self) -> str:
        return self.display
"""


def run_spec(tmp_path, chat, *, starter=STARTER, prose=None, attempts=3):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    spec = {
        "path": "board.py",
        "prose": prose
        or (
            'read() returns ""\n\npost("lime") returns 4\nrefresh() returns None\nread() returns "lime"'
        ),
        "interface": {"source": STARTER, "starter": starter, "module": None},
    }
    return build.build(
        spec, tmp_path, "qwen3.5-4b", chat=chat, interface_attempts=attempts
    )


@pytest.mark.usefixtures("archived_receiver_wire")
def test_repeat_can_reopen_a_single_construction_with_its_own_budget(tmp_path):
    payloads = []

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        if "format" in payload:
            return json.dumps(
                {"body": "self.outbox.append(label)\nreturn len(label)"}
            ), {}
        return "def post(self, label: str) -> int:\n    return len(label)", {}

    dest = tmp_path / "run"
    result = run_spec(dest, writer)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert "format" not in payloads[0] and "format" in payloads[-1]
    assert "DispatchBoard.post" in payloads[-1]["messages"][0]["content"]
    assert "outbox" in payloads[-1]["messages"][-1]["content"]
    for row, payload in zip(result["attempts"], payloads, strict=True):
        saved = json.loads(
            (dest / f"attempt_{row['number']:02}" / "budget.json").read_text()
        )
        assert saved["write_budget"]["num_predict"] == payload["options"]["num_predict"]
        assert saved["sigma"]["sigma"] is not None


@pytest.mark.usefixtures("archived_receiver_wire")
def test_rejected_source_repeat_scopes_repair_to_the_retained_measurement(tmp_path):
    payloads = []
    starter = STARTER.replace("return len(label)", "self.outbox.append(label)\n        return len(label)")
    starter = starter.replace("return self.display", 'return ""')

    def writer(_endpoint, payload, _timeout, _api):
        payloads.append(payload)
        if "format" in payload:
            return json.dumps({"body": "return self.display"}), {}
        return 'def read(self): return "lime"', {}

    result = run_spec(tmp_path / "run", writer, starter=starter, attempts=3)
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, repeated, resolved = result["attempts"]
    assert first["selected"] is repeated["selected"] is False
    assert first["candidate"] == repeated["candidate"] != repeated["baseline"]
    assert "format" not in payloads[1]
    assert repeated["next_action"] == "construct_scoped_repair"
    move = repeated["repair_move"]
    assert move["source_sha256"] == repeated["baseline"] == resolved["baseline"]
    assert move["repeated_rejection"] == {"prior_attempt": 1, "candidate_sha256": first["candidate"]}
    assert "history:1:2" in payloads[2]["messages"][-1]["content"]
    assert resolved["construction"]["scope"] == ["read"]
    assert resolved["selected"] and not resolved["lost"]


SHELF = """class LoanShelf:
    def __init__(self):
        self.kits = {'camera'}
    def check_out(self, kit):
        if kit not in self.kits:
            return False
        self.kits.remove(kit)
        return True
    def put_back(self, kit):
        if kit in self.kits:
            return False
        return False
    def is_available(self, kit):
        return kit in self.kits
"""
SHELF_PROSE = """is_available("camera") returns True
check_out("camera") returns True
is_available("camera") returns False
put_back("camera") returns True
is_available("camera") returns True

put_back("alien") returns False
put_back("camera") returns False"""
ONE_SIDED_RETURN = (
    "def put_back(self, kit):\n"
    "    if kit in self.kits:\n"
    "        return False\n"
    "    self.kits.add(kit)\n"
    "    return True"
)


@pytest.mark.parametrize("linked_initializer", [True, False], ids=["linked", "unrelated"])
def test_repeated_mixed_return_opens_only_a_linked_initializer(tmp_path, linked_initializer, typed_receiver_reply):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    shelf = SHELF
    one_sided = ONE_SIDED_RETURN
    scope = ["put_back", "check_out", "is_available"]
    if linked_initializer:
        scope.append("__init__")
    else:
        # Same checkout-to-return provenance, but checkout initializes the field.
        seed = "if not hasattr(self, 'kits'):\n            self.kits = {'camera'}\n        "
        shelf = (shelf.replace("self.kits = {'camera'}", "self.audit = []")
                 .replace("if kit not in self.kits:", seed + "if kit not in self.kits:")
                 .replace("if kit in self.kits:", "if hasattr(self, 'kits') and kit in self.kits:")
                 .replace("return kit in self.kits", "return kit in self.kits if hasattr(self, 'kits') else kit == 'camera'"))
        one_sided = one_sided.replace(
            "    if kit in self.kits:",
            "    if not hasattr(self, 'kits'):\n        self.kits = {'camera'}\n    if kit in self.kits:",
        )
    spec = {
        "path": "shelf.py",
        "prose": SHELF_PROSE,
        "interface": {"source": shelf, "starter": shelf, "module": None},
    }
    payloads = []

    def writer(_endpoint, payload, _timeout, _api):
        payloads.append(payload)
        if len(payloads) <= 2:
            assert "helpers" in payload["format"]["properties"]
            return typed_receiver_reply(one_sided)
        assert len(payloads) == 3
        schema = payload["format"]
        slots = schema["properties"]["bodies"]
        assert set(slots["properties"]) == set(scope)
        assert all(cell == {"$ref": "#/$defs/suite"} for cell in slots["properties"].values())
        assert schema["$defs"]["suite"]["type"] == "array"
        prompt = payload["messages"][-1]["content"]
        assert shelf in prompt  # The editable module is not the rolled-back draft.
        assert "Retained source gave {'return': False}. Rejected edit gave {'return': True}." in prompt
        assert "put_back('camera') requires {'return': True}" in prompt
        assert "put_back('alien') requires {'return': False}" in prompt
        assert "Rolled back. Observations below concern this attempted edit" not in prompt
        if not linked_initializer:
            return typed_receiver_reply(
                "def put_back(self, kit):\n"
                "    if kit != 'camera' or not hasattr(self, 'kits') or kit in self.kits:\n"
                "        return False\n"
                "    self.kits.add(kit)\n"
                "    return True"
            )
        return typed_receiver_reply(
            "def __init__(self):\n    self.kits = {'camera'}\n    self.catalog = frozenset(self.kits)\n"
            "def put_back(self, kit):\n    if kit not in self.catalog or kit in self.kits:\n"
            "        return False\n    self.kits.add(kit)\n    return True"
        )

    dest = tmp_path / "shelf_run"
    result = build.build(spec, dest, "qwen3.5-4b", chat=writer, interface_attempts=3)
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, repeat, resolved = result["attempts"]
    assert first["selected"] is False
    assert first["candidate"] != first["baseline"]
    assert first["baseline"] == repeat["baseline"] == resolved["baseline"]
    assert first["transition"]["code"] == "interface:probe_mixed"
    assert first["experiment"]["code"] == "interface:probe_unsupported_scope"
    assert first["gained"] == ["history:0:3", "history:0:4"]
    assert first["lost"] == ["history:1:0"]
    assert repeat["code"] == "construction:checked_rejected_ast" and repeat["behavioral_observation"] is None
    assert not {"candidate", "transition", "experiment"} & repeat.keys()
    assert not (dest / "attempt_02/candidate").exists()
    assert "repair_move" not in first
    move = repeat["repair_move"]
    assert move["scope"] == resolved["construction"]["scope"] == scope
    assert move["source_sha256"] == resolved["baseline"]
    assert move["repeated_rejection"] == {"prior_attempt": 1, "candidate_sha256": first["candidate"]}
    warrant = move["warrant"]
    contrast = warrant["state_contrast"]
    assert warrant["standing"] == "advisory"
    assert "Closing one side does not discharge the other" in contrast["uncertainty"]
    transition = first["transition"]
    assert contrast["behavior_basis"] == move["basis"] == transition["basis"] == transition["candidate_basis"]
    assert contrast["incumbent"] == {
        "source_sha256": first["baseline"], "observation_sha256": transition["baseline_observation"],
    }
    assert contrast["candidate"] == {
        "source_sha256": first["candidate"], "observation_sha256": transition["candidate_observation"],
    }
    assert contrast["opposed"] == [{"method": "put_back", "gained": ["history:0:3"], "lost": ["history:1:0"]}]
    known, unknown = contrast["histories"]
    assert known["history"] == 0 and unknown["history"] == 1
    assert known["steps"][1]["method"] == "check_out"
    assert known["steps"][3]["args"] == ["camera"] and known["steps"][3]["expect"] == {"return": True}
    assert unknown["steps"][0]["args"] == ["alien"] and unknown["steps"][0]["expect"] == {"return": False}
    assert contrast["gained"] == [
        {"id": f"history:0:{step}", "history": 0, "step": step, "method": method,
         "before": {"status": "contradicted", "observed": {"return": False}},
         "after": {"status": "passed", "observed": {"return": True}}}
        for step, method in [(3, "put_back"), (4, "is_available")]
    ]
    assert contrast["lost"] == [
        {"id": "history:1:0", "history": 1, "step": 0, "method": "put_back",
         "before": {"status": "passed", "observed": {"return": False}},
         "after": {"status": "contradicted", "observed": {"return": True}}},
    ]
    link, = [w for w in warrant["witnesses"] if w["observer"] == "history:0:3"]
    assert (link["id"], link["decisive"]) == ("history:0:1", ["kits"])
    if linked_initializer:
        assert contrast["initializer"] == {"method": "__init__", "links": [link]}
        assert set(resolved["methods"]) == {"__init__", "put_back"}
    else:
        assert "initializer" not in contrast
        assert resolved["methods"] == ["put_back"]
    assert resolved["selected"] and resolved["lost"] == []
    final = json.loads((dest / "attempt_03" / "candidate" / "observations.json").read_text())
    assert {row["id"]: row["status"] for row in final["rows"]} == {
        f"history:{h}:{s}": "passed" for h, count in enumerate((5, 2)) for s in range(count)
    }


@pytest.mark.usefixtures("archived_receiver_wire")
def test_mixed_repeat_without_same_method_conflict_keeps_original_scope(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    shelf = SHELF + "    def contains(self, kit):\n        return kit in self.kits\n"
    spec = {
        "path": "shelf.py",
        "prose": SHELF_PROSE.replace('put_back("alien") returns False',
                                    'put_back("alien") returns False\ncontains("alien") returns False'),
        "interface": {"source": shelf, "starter": shelf, "module": None},
    }
    prompts = []

    def writer(_endpoint, payload, _timeout, _api):
        prompts.append(payload)
        if len(prompts) < 3:
            return ONE_SIDED_RETURN.replace("return True", 'return kit == "camera"'), {}
        assert list(payload["format"]["properties"]) == ["put_back", "check_out", "is_available"]
        return json.dumps({"put_back": ONE_SIDED_RETURN.split("\n", 1)[1].replace(
            "if kit in self.kits:", 'if kit != "camera" or kit in self.kits:',
        )}), {}

    result = build.build(spec, tmp_path / "no_contrast", "qwen3.5-4b", chat=writer, interface_attempts=3)
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, repeat, resolved = result["attempts"]
    assert first["candidate"] == repeat["candidate"] and not first["selected"] and not repeat["selected"]
    assert repeat["transition"]["code"] == "interface:probe_mixed"
    assert repeat["transition"]["lost"] == ["history:1:1"]  # contains, not put_back
    assert "state_contrast" not in repeat["repair_move"]["warrant"]
    assert resolved["selected"] and not resolved["lost"]


@pytest.mark.usefixtures("archived_receiver_wire")
def test_source_findings_reach_subsequent_writer_and_never_replace_behavior(tmp_path):
    prompts = []

    def writer(endpoint, payload, timeout, api):
        prompts.append(payload["messages"][-1]["content"])
        if "format" in payload:
            return json.dumps({"bodies": {"read": "return self.display"}}), {}
        return "def read(self): return self.display", {}

    dest = tmp_path / "findings"
    result = run_spec(
        dest,
        writer,
        starter=STARTER.replace("return self.display", "return missing_value"),
        prose='read() returns ""\nread() returns ""',
        attempts=1,
    )
    assert result["outcome"] == "checked_histories", result["residuals"]
    record = json.loads((dest / "baseline" / "repair_guidance.json").read_text())
    lint = record["static"]["tools"]["ruff"]
    if lint["standing"] == "findings":
        assert "F821" in prompts[0] and "missing_value" in prompts[0]
    else:
        assert lint["standing"] in {"unavailable", "incomplete"}


@pytest.mark.parametrize(
    ("statement", "correction"),
    [
        ("import pathlib", "Remove the new import of pathlib."),
        ("import re as len", "Keep the existing binding of len."),
    ],
)
@pytest.mark.usefixtures("archived_receiver_wire")
def test_import_refusal_gives_the_next_writer_the_applicable_correction(tmp_path, statement, correction):
    payloads = []

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        edit = "def post(self, label):\n    self.outbox.append(label)\n    return len(label)"
        return (statement + "\n" + edit if len(payloads) == 1 else edit), {}

    result = run_spec(tmp_path / "run", writer, attempts=2)
    assert result["outcome"] == "checked_histories", result
    assert result["attempts"][0]["code"] == "interface:import"
    assert correction in payloads[1]["messages"][-1]["content"]


@pytest.mark.parametrize("module", ["itertools", "pathlib"])
@pytest.mark.usefixtures("archived_receiver_wire")
def test_repeated_body_import_uses_only_a_policy_admitted_module_form(tmp_path, module):
    calls = []
    member = "product" if module == "itertools" else "Path"
    refused = f"def post(self, label):\n    from {module} import {member}\n    return len(label)"

    def writer(_endpoint, payload, _timeout, _api):
        calls.append(payload)
        if len(calls) <= 2:
            assert "format" not in payload
            return refused, {}
        assert module == "itertools" and len(calls) == 3
        assert list(payload["format"]["properties"]) == ["body"]
        assert "The editor supplies this binding at module scope: from itertools import product." in payload["messages"][0]["content"]
        return json.dumps({"body": "self.outbox.extend(item[0] for item in product([label]))\nreturn len(label)"}), {}

    dest = tmp_path / "run"
    result = run_spec(dest, writer, attempts=3)
    first, second = result["attempts"][:2]
    assert first["next_action"] == "correct_statement_placement"
    refused_site = second["construction_refusal"]["site"]
    assert refused_site["method"] == "post" and refused_site["category"] == "ImportFrom"
    assert refused_site["statement"] == 0 and refused_site["path"] == "$[0]"
    assert second["construction_refusal"]["prior_attempt"] == 1
    for row in (first, second):
        assert row["behavioral_observation"] is None and "candidate" not in row
    if module == "pathlib":
        assert len(calls) == 2 and result["residuals"][-1]["code"] == "interface:construction_refusal_exhausted"
        assert second["next_action"] == "stop_for_construction_refusal"
    else:
        assert second["next_action"] == "construct_module_binding"
        assert result["outcome"] == "checked_histories", result["residuals"]
        assert result["attempts"][2]["lost"] == []
        assert (dest / "attempt_03" / "candidate" / "board.py").read_text().startswith("from itertools import product\n")

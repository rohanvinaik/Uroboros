import hashlib
from copy import deepcopy

import pytest

from uroboros.harness import interface_observer, state_contract, state_repair_guidance

SOURCE = """class DispatchBoard:
    def __init__(self):
        self.outbox = []
        self.display = ""

    def post(self, label):
        return len(label)

    def refresh(self):
        self.display = self.outbox[-1] if self.outbox else ""

    def read(self):
        return self.display
"""
BRIEF = """post("lime") returns 4
refresh() returns None
read() returns "lime"
"""
METHODS = {"post": "(self, label)", "refresh": "(self)", "read": "(self)"}


def campaign(source=SOURCE, brief=BRIEF):
    namespace = {}
    exec(source, namespace)  # noqa: S102 - The fixture class and variants are defined in this test.
    histories = state_contract.derive(brief, METHODS)["histories"]
    rows = [
        row
        for i, history in enumerate(histories)
        for row in interface_observer._history(namespace["DispatchBoard"], i, history)
    ]
    return {
        "source": source,
        "class_name": "DispatchBoard",
        "observations": {"code": "interface:observed", "rows": rows},
        "histories": histories,
        "measured_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "editable_methods": tuple(METHODS),
    }


def test_intervening_reader_links_source_and_calls_without_deciding_the_fix():
    data = campaign()
    guidance = state_repair_guidance.diagnose(**data)
    assert guidance["standing"] == "advisory"
    assert guidance["source_sha256"] == data["measured_sha256"]
    assert guidance["attribute"] == "outbox"
    assert guidance["earlier_call"]["id"] == "history:0:0"
    assert guidance["earlier_call"]["observed"] == {"return": 4}
    assert guidance["constructor_literal"] == {"line": 3, "literal": "[]"}
    assert guidance["later_access"]["id"] == "history:0:1"
    assert guidance["later_access"]["lines"] == [10]
    assert guidance["contradiction"]["id"] == "history:0:2"
    assert guidance["contradiction"]["source"] == {
        "line": 3,
        "text": 'read() returns "lime"',
    }
    assert guidance["contradiction"]["observed"] == {"return": ""}
    assert guidance["editable_methods"] == ["post", "refresh", "read"]
    assert "together" in guidance["writer_hint"]


def test_python_equal_values_cannot_replace_a_checked_return():
    data = campaign(
        brief=BRIEF.replace('"lime"', '"x"', 1).replace("returns 4", "returns 1")
    )
    rows = data["observations"]["rows"]
    rows[0] = deepcopy(rows[0])
    rows[0]["observed"] = {"return": True}
    assert state_repair_guidance.diagnose(**data)["standing"] == "abstained"


def test_a_later_contradiction_in_the_same_method_is_a_valid_distinct_call():
    source = """class DispatchBoard:
    def __init__(self):
        self.values = []

    def read(self):
        return len(self.values)
"""
    data = campaign(source, "read() returns 0\nread() returns 1")
    result = state_repair_guidance.diagnose(**data)
    assert result["editable_methods"] == ["read"]
    assert result["earlier_call"]["id"] == "history:0:0"
    assert (
        result["later_access"]["id"] == result["contradiction"]["id"] == "history:0:1"
    )


@pytest.mark.parametrize(
    "fault",
    [
        "source",
        "row",
        "duplicate",
        "constructor_scope",
        "missing",
        "unobserved",
        "passed",
    ],
)
def test_unmatched_or_missing_prefix_cannot_supply_evidence(fault):
    data = campaign()
    rows = data["observations"]["rows"]
    if fault == "source":
        data["source"] += "# material source change"
    elif fault == "row":
        rows[0] = deepcopy(rows[0])
        rows[0]["step"]["args"] = ["a different label"]
    elif fault == "duplicate":
        rows.append(rows[1])
    elif fault == "constructor_scope":
        # These calls belong to distinct fresh receivers.
        data["histories"] = [
            {"steps": h}
            for h in [
                data["histories"][0]["steps"][:1],
                data["histories"][0]["steps"][1:],
            ]
        ]
        rows[1]["id"], rows[2]["id"] = "history:1:0", "history:1:1"
        rows[1]["prefix_length"], rows[2]["prefix_length"] = 1, 2
        rows[1]["receiver_change"]["equal"] = []
    elif fault == "missing":
        del rows[1]
    elif fault == "unobserved":
        data["observations"]["code"] = "interface:observer_unavailable"
    else:
        rows[-1]["status"] = "passed"
    assert state_repair_guidance.diagnose(**data)["standing"] == "abstained"


def test_scoped_advice_leaves_alias_writes_and_editable_scope_open():
    source = SOURCE.replace(
        "return len(label)",
        "temp = self.outbox\n        temp.extend([])\n        return len(label)",
    )
    data = campaign(source)
    data["editable_methods"] = ["post"]
    guidance = state_repair_guidance.diagnose(**data)
    assert guidance["standing"] == "advisory"
    assert guidance["editable_methods"] == ["post"]
    assert guidance["attribute"] == "outbox"
    assert "alias" in guidance["scope"]


def test_runtime_changed_attribute_does_not_supply_an_equal_projection():
    data = campaign()
    for row in data["observations"]["rows"]:
        comparison = row["receiver_change"]
        comparison["changed"], comparison["equal"] = comparison["equal"], []
    assert state_repair_guidance.diagnose(**data)["standing"] == "abstained"


def test_read_only_call_cannot_relabel_a_collection_that_a_prior_call_changed():
    source = """class DispatchBoard:
    def __init__(self):
        self.outbox = []

    def post(self, label):
        self.outbox.append(label)
        return len(label)

    def read(self):
        return self.outbox[0]
"""
    data = campaign(
        source,
        'post("lime") returns 4\npost("blue") returns 4\nread() returns "lime"\nread() returns "blue"',
    )
    rows = data["observations"]["rows"]
    assert rows[1]["receiver_change"]["changed"] == ["outbox"]
    assert rows[2]["receiver_change"]["equal"] == ["outbox"]
    assert rows[3]["status"] == "contradicted"
    assert state_repair_guidance.diagnose(**data)["standing"] == "abstained"

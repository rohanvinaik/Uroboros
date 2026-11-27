"""The repair hint draws only on complete controls and an observed prefix."""

from copy import deepcopy

import pytest
from repair_focus import project

from uroboros.harness import interface_observer, state_contract


class Counter:
    def __init__(self):
        self.total = 0

    def increase(self):
        self.total += 1

    def read(self):
        return self.total

    def reset(self):
        pass

    def annotate(self):
        pass


BRIEF = """increase() returns None
read() returns 1

increase() returns None
annotate() returns None
reset() returns None
read() returns 0
read() returns 0"""


def evidence():
    contract = state_contract.derive(
        BRIEF, {name: "(self)" for name in ("increase", "read", "reset", "annotate")}
    )
    histories = contract["histories"]
    rows = [
        row
        for i, history in enumerate(histories)
        for row in interface_observer._history(Counter, i, history)
    ]
    return {"code": "interface:observed", "rows": rows}, histories


def test_first_observed_disagreement_and_all_passing_controls():
    receipt, histories = evidence()
    # Another complete control covers annotate, leaving reset as the distinct call.
    histories.append({"steps": [histories[1]["steps"][1]]})
    receipt["rows"].extend(interface_observer._history(Counter, 2, histories[2]))
    result = project(receipt, histories)
    assert result["standing"] == "advisory"
    assert result["control_histories"] == ["history:0", "history:2"]
    assert result["distinguishing_methods"] == ["reset"]
    assert result["failing_call"] == {
        "id": "history:1:3",
        "step": histories[1]["steps"][3],
        "observed": {"return": 1},
    }
    assert result["failing_call"]["step"]["source"] == {
        "line": 7,
        "text": "read() returns 0",
    }
    assert "coupled methods" in result["writer_hint"]
    assert len(result["writer_hint"]) < 400


@pytest.mark.parametrize(
    "fault",
    ["missing", "unobserved", "interrupted", "unsupported", "duplicate", "unjudged"],
)
def test_incomplete_and_unjudged_histories_supply_no_control(fault):
    receipt, histories = evidence()
    row = receipt["rows"][0]
    if fault == "missing":
        del receipt["rows"][0]
    elif fault == "unsupported":
        row["observed"] = {"unsupported_type": "thing"}
    elif fault == "duplicate":
        receipt["rows"].append(row)
    elif fault == "unjudged":
        for step, observed in zip(histories[0]["steps"], receipt["rows"], strict=False):
            del step["expect"]
            observed["status"] = "unjudged"
    else:
        row["status"] = fault
    assert project(receipt, histories) == {
        "standing": "abstained",
        "code": "focus:no_passing_history",
    }


def test_partial_evidence_cannot_fill_a_failing_prefix_or_change_its_arguments():
    receipt, histories = evidence()
    missing = deepcopy(receipt)
    del missing["rows"][3]
    assert project(missing, histories)["code"] == "focus:no_checked_contradiction"
    altered = deepcopy(receipt)
    altered["rows"][3]["step"]["args"] = [True]
    histories[1]["steps"][1]["args"] = [1]
    assert project(altered, histories)["code"] == "focus:no_checked_contradiction"
    assert (
        project({"code": "interface:test_load", "rows": receipt["rows"]}, histories)[
            "code"
        ]
        == "focus:unobserved"
    )


def test_first_failing_call_may_itself_distinguish_and_later_methods_do_not():
    receipt, histories = evidence()
    histories[1]["steps"][1]["expect"] = {"return": 3}
    receipt["rows"][3]["status"] = "contradicted"
    assert project(receipt, histories)["distinguishing_methods"] == ["annotate"]


def test_matching_method_sets_do_not_imply_a_repair():
    receipt, histories = evidence()
    histories[0]["steps"].extend(histories[1]["steps"][1:3])
    receipt["rows"] = [
        row
        for i, history in enumerate(histories)
        for row in interface_observer._history(Counter, i, history)
    ]
    assert project(receipt, histories)["code"] == "focus:no_distinguishing_method"

"""Tests for uroboros/bank_budget.py: the budget bank and the authored bound (L6, unit 3). Each case runs Detective's real
instrument in a child process, on small sources whose growth classes are known: a linear sum, the same sum with an inner
loop (quadratic, the same behaviour), and a sum that returns a different value (a behaviour delta)."""

import pytest

from uroboros import bank_budget, bank_paradigm, codes
from uroboros.bank_budget import AuthoredBound
from uroboros.detective_banks import regions

MODULE = "totals"
PATH = (MODULE, "total")
LINEAR = "def total(xs: list[int]) -> int:\n    s = 0\n    for x in xs:\n        s += x\n    return s\n"
QUADRATIC = (
    "def total(xs: list[int]) -> int:\n"
    "    s = 0\n"
    "    for x in xs:\n"
    "        for y in xs:\n"
    "            pass\n"
    "        s += x\n"
    "    return s\n"
)
PARADIGM_QUADRATIC = (
    "def total(xs: list[int]) -> int:\n"
    "    s = 0\n"
    "    for i in range(len(xs)):\n"
    "        for j in range(len(xs)):\n"
    "            pass\n"
    "        s += xs[i]\n"
    "    return s\n"
)
DIFFERENT = "def total(xs: list[int]) -> int:\n    s = 0\n    for x in xs:\n        s += x\n    return s + 1\n"
UNANNOTATED = "def total(xs):\n    s = 0\n    for x in xs:\n        s += x\n    return s\n"


def _votes(incumbent, candidate, behaviour_preserved=True, timeout=60.0):
    return bank_budget.votes(
        incumbent,
        candidate,
        MODULE,
        regions(candidate, MODULE),
        behaviour_preserved=behaviour_preserved,
        timeout=timeout,
    )


def test_behaviour_not_shown_preserved_is_unmeasured_and_no_child_runs(monkeypatch):
    def no_child(*_args, **_kwargs):
        raise AssertionError("a child must not run when behaviour is not shown preserved")

    monkeypatch.setattr(bank_budget, "_child", no_child)
    (vote,) = _votes(LINEAR, QUADRATIC, behaviour_preserved=False)
    assert vote.code == "unmeasured"
    assert vote.family is None
    assert vote.detail == "behaviour not shown preserved"


def test_behaviour_preserved_has_no_default_and_must_be_supplied():
    with pytest.raises(TypeError):
        # deliberate: the call omits the required behaviour_preserved argument, to check that it is refused
        bank_budget.votes(LINEAR, QUADRATIC, MODULE, regions(QUADRATIC, MODULE))  # pyright: ignore[reportCallIssue]


def test_the_gate_argument_reaches_detective_as_the_supplied_value(monkeypatch):
    seen = {}
    real_run = bank_budget._run

    def record(directory, payload, timeout):
        seen["gate_preserved"] = payload["gate_preserved"]
        return real_run(directory, payload, timeout)

    monkeypatch.setattr(bank_budget, "_run", record)
    _votes(LINEAR, QUADRATIC, behaviour_preserved=True)
    assert seen["gate_preserved"] is True


def test_no_incumbent_is_unmeasured_because_a_budget_claim_is_paired():
    (vote,) = _votes(None, LINEAR)
    assert vote.code == "unmeasured"
    assert vote.family is None
    assert "paired" in vote.detail


def test_an_unannotated_parameter_is_unmeasured_with_no_ladder():
    (vote,) = _votes(UNANNOTATED, UNANNOTATED)
    assert vote.code == "unmeasured"
    assert "no size ladder" in vote.detail


def test_a_regression_at_behaviour_delta_zero_votes_minus_one():
    (vote,) = _votes(LINEAR, QUADRATIC)
    assert vote.region == PATH
    assert vote.code == "-1"
    assert vote.family is None
    assert "regression" in vote.detail


def test_a_regression_names_the_paradigm_move_matched_on_the_same_region():
    (vote,) = _votes(LINEAR, PARADIGM_QUADRATIC)
    assert vote.code == "-1"
    assert vote.family == "direct_iteration"


def test_a_refund_votes_plus_one():
    (vote,) = _votes(QUADRATIC, LINEAR)
    assert vote.code == "+1"
    assert vote.family is None
    assert "refund" in vote.detail


def test_a_behaviour_difference_is_unmeasured_never_a_budget_verdict():
    (vote,) = _votes(LINEAR, DIFFERENT)
    assert vote.code == "unmeasured"
    assert "inadmissible" in vote.detail


def test_a_candidate_with_no_incumbent_region_at_its_path_is_unmeasured():
    other = "def other(xs: list[int]) -> int:\n    return 0\n"
    (vote,) = _votes(other, LINEAR)
    assert vote.code == "unmeasured"
    assert vote.detail == "no incumbent region at this path"


def test_measure_within_bound_when_the_growth_class_is_at_or_below_the_bound():
    code, detail = bank_budget.measure(AuthoredBound(PATH, "linear"), LINEAR, MODULE)
    assert code == "within_bound"
    assert "growth linear" in detail
    assert codes.is_code("budget_measurement", code)


def test_measure_exceeds_bound_when_the_growth_class_is_above_the_bound():
    code, detail = bank_budget.measure(AuthoredBound(PATH, "linear"), QUADRATIC, MODULE)
    assert code == "exceeds_bound"
    assert "bound linear" in detail


def test_measure_unmeasured_without_an_annotated_ladder():
    code, detail = bank_budget.measure(AuthoredBound(PATH, "linear"), UNANNOTATED, MODULE)
    assert code == "unmeasured"
    assert "no size ladder" in detail


def test_measure_unknown_growth_class_is_an_authoring_error():
    with pytest.raises(ValueError, match="unknown growth class"):
        bank_budget.measure(AuthoredBound(PATH, "fast"), LINEAR, MODULE)


def test_a_region_whose_counted_run_raises_is_unmeasured_never_a_growth_class():
    raising = "def total(xs: list[int]) -> int:\n    return 1 / 0\n"
    code, detail = bank_budget.measure(AuthoredBound(PATH, "linear"), raising, MODULE)
    assert code == "unmeasured"
    assert detail.startswith("growth unmeasurable")


def test_a_raising_recognizer_on_a_regression_gives_minus_one_with_no_family_and_the_reason(monkeypatch):
    def broken(_node):
        raise RuntimeError("recognizer broke")

    monkeypatch.setattr(bank_paradigm, "family", broken)
    (vote,) = _votes(LINEAR, QUADRATIC)
    assert vote.code == "-1"
    assert vote.family is None
    assert "recognizer raised RuntimeError: recognizer broke" in vote.detail

"""Source-to-fill obligations with actual compiler and bounded runtime observations.

The model is never called. Most reports retain real inquiry._execute results;
explicit adversarial codec-valid observations below are hostile input fixtures,
not claims that the corresponding source actually executed.
"""

import ast
import copy

import pytest

from uroboros.harness import contract, inquiry, repair


@pytest.fixture
def bridge():
    from uroboros.harness import inquiry_candidate
    return inquiry_candidate


def _encoded(node):
    code, encoded = contract.json_from_ast(node)
    assert code == "ok"
    return encoded


def _unit(declaration="def f(items: list) -> list:\n    pass"):
    definition = ast.parse(declaration).body[0]
    assert isinstance(definition, ast.FunctionDef)
    signature = {"args": _encoded(definition.args), "returns": _encoded(definition.returns), "decorator_list": []}
    form = {
        "format": contract.FORMAT, "path": "items.py", "doc": "Copies.", "imports": [], "objects": [],
        "test_imports": ["from items import f"],
        "body": [{"function": "f", "doc": {"prose": "Return a list.", "operations": [{"category": "VALUE", "what": "a list"}]},
                  "intent_test": {"source": "def test_list():\n    assert f([]) == []\n", "covers": [{"category": "VALUE"}],
                                  "never": [{"category": "OUTPUT", "operator": "none"}]},
                  "objects": [], "combines": [], "signature": None, "code": None,
                  "ast_template": {"signature": signature, "code": {"$slot": "body"}, "choices": {}, "holes": {"body": "body"}}}],
    }
    code, unit = contract.seat_contract(form)
    assert code == "ok" and contract.contract_verdict(unit) == "ok"
    return unit


@pytest.fixture
def unit():
    return _unit()


def _report(unit, sources, tmp_path, *, observations=None, operation="execute", qualname="f"):
    report = inquiry.investigate(unit, qualname, {}, tmp_path / "inquiry", contract.DEFAULT_MODEL, budget=0)
    assert report["status"] == "budget_exhausted"
    for index, source in enumerate(sources):
        observe = inquiry._compile if operation == "compile" else inquiry._execute
        observation = observe(source) if observations is None else observations[index]
        assert inquiry._observed(observation, operation), observation
        report["knowledge"]["facts"].append({
            "standing": "observed", "basis": report["basis"], "scope": report["scope"], "runtime": report["runtime"],
            "experiment": inquiry._experiment_key(report["scope"], operation, source),
            "operation": operation, "source": source, "observation": observation,
            "provenance": {"kind": ("actual-compiler-test" if operation == "compile" else "actual-runtime-test")
                           if observations is None else "adversarial-test-fixture", "index": index},
            "assumption_refs": [],
        })
    return report


COPY = "def f(items):\n    output = []\n    mirror = output\n    for value in items:\n        mirror.append(value)\n    return output\nassert f([2]) == [2]\nresult = f([3, 3])"
EMPTY = "def f(items):\n    return []\nresult = f([1])"
ONE = "def f(items):\n    return [1]\nresult = f([])"
RETURNED = {"status": "returned", "value": {"type": "list", "items": []}}


def _codes(result):
    return [item["code"] for item in result["residuals"]]


def test_actual_experiment_becomes_exact_proposal_with_aliases_and_original_signature(bridge, unit, tmp_path, monkeypatch):
    report = _report(unit, [COPY], tmp_path)
    before = copy.deepcopy(unit)
    with monkeypatch.context() as pure:
        pure.setattr(inquiry, "_execute", lambda *args: pytest.fail("select must never execute source"))
        result = bridge.select(unit, "f", report)
    assert result["status"] == "proposed", result
    assert unit == before
    assert result["provenance"]["standing"] == "proposed"
    assert result["provenance"]["operation"] == "execute"
    assert result["provenance"]["observation_status"] == "returned"
    assert result["provenance"]["source"] == COPY
    assert result["provenance"]["origin"] == {"kind": "actual-runtime-test", "index": 0}
    assert result["contract"]["body"][0]["signature"] == unit["body"][0]["ast_template"]["signature"]
    assert result["contract"]["body"][0]["intent_test"] == unit["body"][0]["intent_test"]
    scope = contract._hole_scopes(unit, "f")["body"]
    mapping = result["provenance"]["local_names"]
    assert mapping and len(set(mapping.values())) == len(mapping)
    assert set(mapping.values()) <= set(scope["write"])
    assert "items" not in mapping
    code, rendered = contract.render_module(result["contract"])
    assert code == "ok"
    observed = inquiry._execute(rendered + "\nresult = f([1, 3, 3])\n")
    assert observed == inquiry._execute(COPY.replace("result = f([3, 3])", "result = f([1, 3, 3])"))
    encoded = result["reply"]["holes"]["body"]
    assert all(statement["_type"] != "Assert" for statement in encoded)


@pytest.mark.parametrize("operation", ["execute", "compile"])
def test_newest_suitable_candidate_wins_and_exact_rejection_reaches_older_fact(bridge, unit, tmp_path, operation):
    report = _report(unit, [EMPTY, ONE], tmp_path, operation=operation)
    newest = bridge.select(unit, "f", report)
    assert newest["status"] == "proposed"
    assert newest["provenance"]["source"] == ONE
    older = bridge.select(unit, "f", report, rejected=[newest["reply"]])
    assert older["status"] == "proposed"
    assert older["provenance"]["source"] == EMPTY
    assert "inquiry_candidate:rejected" in _codes(older)
    exhausted = bridge.select(unit, "f", report, rejected=[newest["reply"], older["reply"]])
    assert exhausted["status"] == "unavailable"
    assert exhausted["reply"] is exhausted["contract"] is None


def test_bool_and_integer_replies_have_distinct_rejected_identity(bridge, unit, tmp_path):
    source = "def f(items):\n    return [True]\nresult = f([])"
    report = _report(unit, [source], tmp_path)
    proposed = bridge.select(unit, "f", report)
    assert proposed["status"] == "proposed"
    integer = copy.deepcopy(proposed["reply"])
    integer["holes"]["body"][0]["value"]["elts"][0]["value"] = 1
    assert repair.candidate_key(integer) != repair.candidate_key(proposed["reply"])
    assert bridge.select(unit, "f", report, rejected=[integer])["status"] == "proposed"


@pytest.mark.parametrize("value", [None, [], {}, 1, {"runtime": None}])
def test_malformed_report_is_named_unavailable(bridge, unit, value):
    result = bridge.select(unit, "f", value)
    assert result["status"] == "unavailable"
    assert result["contract"] is None
    assert _codes(result)


@pytest.mark.parametrize("kind", ["basis", "scope", "fact_scope", "experiment", "knowledge"])
@pytest.mark.parametrize("operation", ["execute", "compile"])
def test_stale_or_corrupt_report_never_proposes(bridge, unit, tmp_path, kind, operation):
    report = _report(unit, [EMPTY], tmp_path, operation=operation)
    if kind in ("basis", "scope"):
        report[kind] = "changed"
    elif kind == "fact_scope":
        report["knowledge"]["facts"][0]["scope"] = "changed"
    elif kind == "experiment":
        report["knowledge"]["facts"][0]["experiment"] = "changed"
    else:
        report["knowledge"]["checks"] = None
    assert bridge.select(unit, "f", report)["status"] == "unavailable"


@pytest.mark.parametrize("operation", ["execute", "compile"])
def test_fact_from_other_contract_basis_is_not_a_current_candidate(bridge, unit, tmp_path, operation):
    report = _report(unit, [EMPTY], tmp_path, operation=operation)
    report["knowledge"]["facts"][0]["basis"] = "another-contract"
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:fact_basis_changed" in _codes(result)


def test_runtime_exception_is_not_a_successful_candidate(bridge, unit, tmp_path):
    source = "def f(items):\n    return [1 / 0]\nresult = f([])"
    report = _report(unit, [source], tmp_path)
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:not_returned_execute" in _codes(result)


def test_compile_only_body_is_an_unexecuted_proposal_without_behavioral_learning(bridge, unit, tmp_path, monkeypatch):
    from uroboros.harness import learning, learning_inquiry

    source = "def f(items):\n    return [1 / 0]"
    monkeypatch.setattr(inquiry, "_execute", lambda *args: pytest.fail("compilation must not execute source"))
    report = _report(unit, [source], tmp_path, operation="compile")
    before = copy.deepcopy(report)
    result = bridge.select(unit, "f", report)
    assert result["status"] == "proposed", result
    assert result["provenance"]["standing"] == "proposed"
    assert result["provenance"]["operation"] == "compile"
    assert result["provenance"]["observation_status"] == "compiled"
    assert result["provenance"]["source"] == source
    assert report == before
    assert report["knowledge"]["facts"][0]["observation"] == {"status": "compiled", "executed": False}
    harvested = learning_inquiry.harvest(learning.empty(), unit, "f", report)
    assert harvested["memory"] == learning.empty()
    assert harvested["events"][0]["code"] == "learning:inquiry_not_target_call"


def test_compiler_error_cannot_supply_a_body(bridge, unit, tmp_path):
    report = _report(unit, ["def f(items):\n    return ("], tmp_path, operation="compile")
    assert report["knowledge"]["facts"][0]["observation"]["status"] == "compile_error"
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:not_compiled" in _codes(result)


@pytest.mark.parametrize("observation", [
    {"status": "compiled"}, {"status": "compiled", "executed": True},
    {"status": "compiled", "executed": 0}, RETURNED,
    {"status": "refused", "code": "inquiry:source_limit"},
])
def test_incompatible_compile_observation_is_invalid_memory(bridge, unit, tmp_path, observation):
    report = _report(unit, [EMPTY], tmp_path, operation="compile")
    report["knowledge"]["facts"][0]["observation"] = observation
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry:memory_invalid" in _codes(result)


def test_recorded_rle_compile_source_reaches_ordinary_fill_without_execution(bridge, tmp_path, monkeypatch):
    # Exact 408-character source from transfer donor attempt_00/inquiry_01, episode 0.
    source = "def run_length_encode(values: list) -> list:\n    if not values:\n        return []\n    \n    result = []\n    current = values[0]\n    count = 1\n    \n    for i in range(1, len(values)):\n        if values[i] == current:\n            count += 1\n        else:\n            result.append((current, count))\n            current = values[i]\n            count = 1\n    \n    result.append((current, count))\n    return result"
    unit = _unit("def f(values: list) -> list:\n    pass")
    unit["body"][0]["function"] = "run_length_encode"
    unit["test_imports"] = ["from items import run_length_encode"]
    unit["body"][0]["intent_test"]["source"] = "def test_list():\n    assert run_length_encode([]) == []\n"
    assert contract.contract_verdict(unit) == "ok"
    monkeypatch.setattr(inquiry, "_execute", lambda *args: pytest.fail("compile bridge must not execute source"))
    report = _report(unit, [source], tmp_path, operation="compile", qualname="run_length_encode")
    result = bridge.select(unit, "run_length_encode", report)
    assert result["status"] == "proposed", result
    assert result["provenance"]["source"] == source
    assert result["provenance"]["operation"] == "compile"
    assert result["provenance"]["local_names"]
    assert contract.fill(unit, "run_length_encode", result["reply"]) == ("filled", result["contract"])


def test_recorded_compile_proposal_keeps_its_basis_after_no_import_reissue(bridge, tmp_path, monkeypatch):
    # Exact source from comparison04 covered_length/sham attempt_00/inquiry_01, episode 1.
    source = "def covered_length(intervals: list) -> int:\n    # Filter out zero-width intervals and ensure valid inputs\n    valid_intervals = []\n    for lo, hi in intervals:\n        if 0 <= lo < hi <= 12:\n            valid_intervals.append((lo, hi))\n    \n    # Use a list to track covered points in the universe [0, 12)\n    covered_points = []\n    \n    for lo, hi in valid_intervals:\n        # Add all points from lo (inclusive) to hi (exclusive) to the list\n        for i in range(lo, hi):\n            covered_points.append(i)\n    \n    return len(covered_points)"
    unit = _unit("def f(intervals: list) -> int:\n    pass")
    unit["body"][0]["function"] = "covered_length"
    unit["body"][0]["doc"]["prose"] = "Return the length of the covered union."
    unit["body"][0]["intent_test"]["source"] = "def test_length():\n    assert covered_length([]) == 0\n"
    unit["test_imports"] = ["from items import covered_length"]
    assert contract.contract_verdict(unit) == "ok"
    monkeypatch.setattr(inquiry, "_execute", lambda *args: pytest.fail("compile replay must not execute source"))
    report = _report(unit, [source], tmp_path, operation="compile", qualname="covered_length")
    before = copy.deepcopy(report)
    first = bridge.select(unit, "covered_length", report)
    assert first["status"] == "proposed", first
    status, reopened, _ = contract.reissue(first["contract"], "covered_length")
    assert status == "reissued"
    assert reopened == unit
    second = bridge.select(reopened, "covered_length", report)
    assert second["status"] == "proposed", second
    assert second["reply"] == first["reply"]
    assert second["provenance"] == first["provenance"]
    assert second["provenance"]["standing"] == "proposed"
    assert report == before


def test_source_limit_is_checked_before_parsing_a_forged_oversized_fact(bridge, unit, tmp_path):
    source = EMPTY + "\n#" + "x" * inquiry.MAX_SOURCE
    report = _report(unit, [source], tmp_path, observations=[RETURNED])
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:source_limit" in _codes(result)


@pytest.mark.parametrize("source,code", [
    ("def other(items):\n    return []\nresult = other([])", "target_mismatch"),
    ("def f(other):\n    return []\nresult = f([])", "signature_mismatch"),
    ("def f(items=[]):\n    return []\nresult = f()", "signature_mismatch"),
    ("def f(items):\n    def helper():\n        return []\n    return helper()\nresult = f([])", "binding_scope"),
    ("def f(items):\n    return []\ndef helper():\n    return []\nresult = f([])", "definition_shape"),
])
@pytest.mark.parametrize("operation", ["execute", "compile"])
def test_observed_source_must_match_the_target_and_single_binding_scope(bridge, unit, tmp_path, source, code, operation):
    report = _report(unit, [source], tmp_path, operation=operation)
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:" + code in _codes(result)


@pytest.mark.parametrize("source", [
    "import os\ndef f(items):\n    return []\nresult = f([])",
    "def f(items):\n    global output\n    return []\nresult = f([])",
    "def f(items):\n    return (lambda: [])()\nresult = f([])",
    "@decorate\ndef f(items):\n    return []\nresult = f([])",
])
@pytest.mark.parametrize("operation", ["execute", "compile"])
def test_observed_record_does_not_bypass_binding_restrictions(bridge, unit, tmp_path, source, operation):
    report = _report(unit, [source], tmp_path, operation=operation,
                     observations=[RETURNED] if operation == "execute" else None)
    assert bridge.select(unit, "f", report)["status"] == "unavailable"


@pytest.mark.parametrize("source", [
    "def f(items):\n    return items.real",
    "def f(items):\n    _private = []\n    return _private",
    "def f(items):\n    return [item for item in items]",
])
def test_compiled_body_still_meets_closed_execution_policy(bridge, unit, tmp_path, source):
    report = _report(unit, [source], tmp_path, operation="compile")
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert any(code.startswith("inquiry_candidate:execution_policy:") for code in _codes(result))


@pytest.mark.parametrize("change", ["expr", "wrapped", "two_holes", "choices", "filled"])
def test_only_one_open_whole_body_hole_is_supported(bridge, unit, tmp_path, change):
    report = _report(unit, [EMPTY], tmp_path)
    node = unit["body"][0]
    template = node["ast_template"]
    if change == "expr":
        template["holes"] = {"body": "expr"}
        template["code"] = [{"_type": "Return", "value": {"$slot": "body"}}]
    elif change == "wrapped":
        template["code"] = [{"_type": "If", "test": {"_type": "Constant", "value": True}, "body": {"$slot": "body"}, "orelse": []}]
    elif change == "two_holes":
        template["holes"]["second"] = "body"
    elif change == "choices":
        template["choices"] = {"choice": {"a": 1, "b": 2}}
    else:
        code, unit = contract.fill(unit, "f", {"holes": {"body": [{"_type": "Return", "value": {"_type": "List", "elts": [], "ctx": "Load"}}]}})
        assert code == "filled"
    assert bridge.select(unit, "f", report)["status"] == "unavailable"


def test_free_global_is_never_invented_or_renamed_into_a_local(bridge, unit, tmp_path):
    source = "outside = [3]\ndef f(items):\n    return outside\nresult = f([])"
    report = _report(unit, [source], tmp_path)
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert any(code.startswith("inquiry_candidate:fill:") for code in _codes(result))


def test_rich_parameter_kinds_defaults_and_original_annotations_are_preserved(bridge, tmp_path):
    unit = _unit("def f(items: list, /, limit: int = 1, *, strict: bool = True) -> list:\n    pass")
    source = "def f(items, /, limit=1, *, strict=True):\n    return items[:limit]\nresult = f([1, 2])"
    report = _report(unit, [source], tmp_path)
    result = bridge.select(unit, "f", report)
    assert result["status"] == "proposed", result
    assert result["contract"]["body"][0]["signature"] == unit["body"][0]["ast_template"]["signature"]


def test_local_capacity_and_fill_refusal_are_explicit(bridge, unit, tmp_path, monkeypatch):
    report = _report(unit, [COPY], tmp_path)
    scopes = contract._hole_scopes(unit, "f")
    narrowed = copy.deepcopy(scopes)
    narrowed["body"]["write"] = frozenset({"items"})
    with monkeypatch.context() as patch:
        patch.setattr(contract, "_hole_scopes", lambda *args: narrowed)
        result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:local_capacity" in _codes(result)
    monkeypatch.setattr(contract, "fill", lambda *args: ("bad_reply:scope:missing", unit))
    result = bridge.select(unit, "f", report)
    assert "inquiry_candidate:fill:bad_reply:scope:missing" in _codes(result)

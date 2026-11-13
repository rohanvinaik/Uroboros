"""Source-to-fill obligations with actual bounded runtime observations.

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


def _report(unit, sources, tmp_path, *, observations=None):
    report = inquiry.investigate(unit, "f", {}, tmp_path / "inquiry", contract.DEFAULT_MODEL, budget=0)
    assert report["status"] == "budget_exhausted"
    for index, source in enumerate(sources):
        observation = inquiry._execute(source) if observations is None else observations[index]
        assert inquiry._observed(observation, "execute"), observation
        report["knowledge"]["facts"].append({
            "standing": "observed", "basis": report["basis"], "scope": report["scope"], "runtime": report["runtime"],
            "experiment": inquiry._experiment_key(report["scope"], "execute", source),
            "operation": "execute", "source": source, "observation": observation,
            "provenance": {"kind": "actual-runtime-test" if observations is None else "adversarial-test-fixture", "index": index},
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


def test_newest_suitable_candidate_wins_and_exact_rejection_reaches_older_fact(bridge, unit, tmp_path):
    report = _report(unit, [EMPTY, ONE], tmp_path)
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
def test_stale_or_corrupt_report_never_proposes(bridge, unit, tmp_path, kind):
    report = _report(unit, [EMPTY], tmp_path)
    if kind in ("basis", "scope"):
        report[kind] = "changed"
    elif kind == "fact_scope":
        report["knowledge"]["facts"][0]["scope"] = "changed"
    elif kind == "experiment":
        report["knowledge"]["facts"][0]["experiment"] = "changed"
    else:
        report["knowledge"]["checks"] = None
    assert bridge.select(unit, "f", report)["status"] == "unavailable"


def test_returned_fact_from_other_contract_basis_is_not_a_current_candidate(bridge, unit, tmp_path):
    report = _report(unit, [EMPTY], tmp_path)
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


def test_compilation_is_not_a_returned_execute_fact(bridge, unit, tmp_path):
    report = _report(unit, [EMPTY], tmp_path)
    fact = report["knowledge"]["facts"][0]
    fact["operation"] = "compile"
    fact["observation"] = inquiry._compile(EMPTY)
    fact["experiment"] = inquiry._experiment_key(report["scope"], "compile", EMPTY)
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:not_returned_execute" in _codes(result)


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
def test_observed_source_must_match_the_target_and_single_binding_scope(bridge, unit, tmp_path, source, code):
    report = _report(unit, [source], tmp_path)
    result = bridge.select(unit, "f", report)
    assert result["status"] == "unavailable"
    assert "inquiry_candidate:" + code in _codes(result)


@pytest.mark.parametrize("source", [
    "import os\ndef f(items):\n    return []\nresult = f([])",
    "def f(items):\n    global output\n    return []\nresult = f([])",
    "def f(items):\n    return (lambda: [])()\nresult = f([])",
    "@decorate\ndef f(items):\n    return []\nresult = f([])",
])
def test_forged_return_record_does_not_bypass_binding_restrictions(bridge, unit, tmp_path, source):
    report = _report(unit, [source], tmp_path, observations=[RETURNED])
    assert bridge.select(unit, "f", report)["status"] == "unavailable"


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

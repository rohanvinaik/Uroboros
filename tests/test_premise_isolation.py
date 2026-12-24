"""A premise may mutate its own snapshot, never another premise's before-state."""

import ast
import copy

import pytest

from uroboros.harness import contract, premises, teaching

AUTHOR = {"kind": "person", "model": None, "call": "isolation-spec"}
TEACHER = {"kind": "person", "model": None, "call": "isolation-review"}


def _relation(name, holds):
    return {"id": name, "when": [], "holds": holds, "clause": name}


def _function(name, inputs, relations, combines=(), tests=None):
    test = f"test_{name}_intent"
    return {
        "function": name,
        "doc": {"prose": "The stated relations specify the observable result.", "operations": [{"category": "VALUE", "what": "Read the declared input."}]},
        "intent_test": {
            "source": tests or f"def {test}():\n    assert {name}([]) == 0\n",
            "covers": [{"category": "VALUE", "subject": "declared relation", "range": test}],
            "never": [{"category": "OUTPUT", "subject": "a different outcome", "operator": "const", "range": test}],
        },
        "signature": {"args": {"args": [{"arg": param} for param in inputs]}},
        "code": None, "objects": [], "combines": list(combines),
        "premises": {"status": "proposed", "authored": AUTHOR, "inputs": inputs, "relations": relations},
    }


def _contract(*functions):
    status, built = contract.seat_contract({
        "format": contract.FORMAT, "path": "isolated.py", "doc": "Independent premise evaluations.",
        "imports": [], "objects": [], "body": list(functions),
        "test_imports": ["from isolated import " + ", ".join(f["function"] for f in functions)],
    })
    assert status == "ok"
    assert contract.contract_verdict(built) == "ok"
    for name in contract.call_order(built):
        status, built = premises.confirm(built, name, "independent intent review", TEACHER)
        assert status == "confirmed", status
    return built


def _record(call, returned=None, raises=None):
    return {"id": "r0", "call": call, "observed": {"raises": raises} if raises else {"returns": repr(returned)}}


@pytest.mark.parametrize("mutating,defining,call,result", [
    ("items.clear() is None", "result == len(items)", "measure([1, 2])", 2),
    ("items[0].append(9) is None", "result == len(items[0])", "measure([[1], [2]])", 1),
    ("result.clear() is None", "len(result) == len(items)", "measure([1, 2])", [1, 2]),
])
def test_public_decisions_are_independent_of_relation_order(mutating, defining, call, result):
    relations = [_relation("mutating", mutating), _relation("reading", defining)]
    records = [_record(call, result)]
    before = copy.deepcopy(records)
    for ordered in [relations, list(reversed(relations))]:
        built = _contract(_function("measure", {"items": "list"}, ordered))
        status, judged = premises.decide_records(built, "measure", records)
        assert status == "checked"
        assert judged["r0"]["verdict"] == "entailed", judged
        assert set(judged["r0"]["by"]) == {"mutating", "reading"}
    assert records == before


def _refusing():
    return _contract(_function("measure", {"items": "list"}, [
        _relation("local_mutation", "(raised == 'ValueError') == (items.clear() is not None)"),
        _relation("empty", "(raised == 'TypeError') == (len(items) == 0)"),
        _relation("length", "result == len(items)"),
        _relation("elements", "all(isinstance(item, int) for item in items)"),
    ], tests="def test_measure_intent():\n    assert measure([3, 7]) == 2\n"))


def test_refusal_conditions_and_reference_definitions_restart_from_before_state():
    built = _refusing()
    records = [_record("measure([3, 7])", 2), {**_record("measure([])", raises="TypeError"), "id": "r1"}]
    status, judged = premises.decide_records(built, "measure", records)
    assert status == "checked"
    assert all(value["verdict"] == "entailed" for value in judged.values()), judged
    reference = premises.reference(built, "measure")
    assert reference([3, 7]) == 2
    with pytest.raises(TypeError):
        reference([])
    assert premises.authoring_gate(built) == []


def _nested():
    consume = _function("consume", {"left": "list", "right": "list"}, [
        _relation("aliased", "result == (left.append(9) or len(right))"),
    ], tests="def test_consume_intent():\n    shared = [1, 2]\n    assert consume(shared, shared) == 3\n    assert shared == [1, 2]\n")
    measure = _function("measure", {"items": "list"}, [
        _relation("caller", "result == consume(items, items) + len(items)"),
    ], combines=["consume"], tests="def test_measure_intent():\n    items = [1, 2]\n    assert measure(items) == 5\n    assert items == [1, 2]\n")
    return _contract(consume, measure)


def test_nested_reference_preserves_its_shared_alias_without_mutating_the_caller():
    built = _nested()
    status, judged = premises.decide_records(built, "measure", [_record("measure([1, 2])", 5)])
    assert status == "checked" and judged["r0"]["verdict"] == "entailed", judged
    assert premises.reference(built, "measure")([1, 2]) == 5
    assert premises.authoring_gate(built) == []


def test_refuses_dependency_cannot_mutate_its_caller_relation():
    refusal = _function("refusal", {"items": "list"}, [
        _relation("no_refusal", "(raised == 'ValueError') == (items.clear() is not None)"),
        _relation("value", "result == 0"),
    ])
    measure = _function("measure", {"items": "list"}, [
        _relation("caller", "result == (0 if refuses(refusal, items) else len(items))"),
    ], combines=["refusal"])
    built = _contract(refusal, measure)
    status, judged = premises.decide_records(built, "measure", [_record("measure([1, 2])", 2)])
    assert status == "checked" and judged["r0"]["verdict"] == "entailed", judged
    assert premises.reference(built, "measure")([1, 2]) == 2


def test_generated_reference_source_isolates_relations_and_preserves_aliases():
    for built, expected in [(_refusing(), 2), (_nested(), 5)]:
        status, source = premises.reference_source(built, "measure")
        assert status == "ok", source
        namespace = {}
        exec(compile(source, "<reference>", "exec"), namespace)  # noqa: S102 — execute compiler output from fixed fixtures
        items = [3, 7]
        assert namespace["measure"](items) == expected
        assert items == [3, 7]
        if "consume" in namespace:
            assert namespace["consume"](items, items) == 3
            assert items == [3, 7]


def test_generated_reference_frame_names_do_not_shadow_declared_parameters():
    built = _contract(_function("measure", {"_premise_snapshot": "list", "_premise_before": "list"}, [
        _relation("value", "result == len(_premise_snapshot) + len(_premise_before)"),
    ]))
    status, source = premises.reference_source(built, "measure")
    assert status == "ok"
    namespace = {}
    exec(compile(source, "<reference>", "exec"), namespace)  # noqa: S102 — execute compiler output from fixed fixtures
    assert namespace["measure"]([1], [2, 3]) == 3


def test_teaching_reads_refusals_from_separate_snapshots_and_agrees_with_its_reference():
    built = _refusing()
    taught = teaching.derive(built, "measure")
    assert isinstance(taught, dict), taught
    assert not any(taught["skipped"].values()), taught["skipped"]
    measured = 0
    for test in taught["tests"]:
        for case in test["cases"]:
            items = ast.literal_eval(case["call"]["args"][0])
            if "value" in case:
                assert ast.literal_eval(case["value"]) == len(items)
                measured += 1
            if "raises" in case:
                assert case["raises"] == "TypeError" and items == []
    assert measured > 0
    contract._find(built, "measure")[0]["intent_test"]["source"] = teaching.render(taught)
    assert premises.authoring_gate(built) == []


def test_teaching_open_regions_do_not_mutate_the_inputs_of_later_definitions():
    built = _contract(_function("measure", {"items": "list"}, [
        _relation("always_open", "SILENT if items.clear() is None else result == 0"),
        _relation("nonempty", "SILENT if len(items) == 0 else result == len(items)"),
        _relation("elements", "all(isinstance(item, int) for item in items)"),
    ]))
    taught = teaching.derive(built, "measure")
    assert isinstance(taught, dict), taught
    assert taught["skipped"]["silent"] == ["measure([])"]
    assert not taught["skipped"]["conflict"] and not taught["skipped"]["undecided"]
    definitions = [test for test in taught["tests"] if test["kind"] == "defines"]
    assert definitions and all(test["premise"] == "nonempty" for test in definitions)
    for test in definitions:
        for case in test["cases"]:
            items = ast.literal_eval(case["call"]["args"][0])
            assert items and ast.literal_eval(case["value"]) == len(items)


def test_silent_identity_and_named_unobserved_effects_survive_snapshots():
    built = _contract(_function("measure", {"items": "list"}, [
        _relation("open", "(raised == 'ValueError') == SILENT"),
        _relation("value", "result == len(items)"),
        _relation("unchanged", "after.items == items"),
    ]))
    compiled = premises.compile_premises(built, "measure")
    assert premises.effects(compiled) == ["unchanged"]
    status, judged = premises.decide_records(built, "measure", [_record("measure([1])", 1)])
    assert status == "checked"
    assert judged["r0"]["verdict"] == "not_entailed" and judged["r0"]["by"] == []
    assert premises.UNOBSERVED == {"applies": False, "unobserved": True}


def test_a_mutating_nonboolean_relation_remains_a_named_unknown():
    built = _contract(_function("measure", {"items": "list"}, [
        _relation("not_boolean", "items.clear()"),
        _relation("value", "result == len(items)"),
    ]))
    status, judged = premises.decide_records(built, "measure", [_record("measure([1, 2])", 2)])
    assert status == "checked"
    assert judged["r0"]["verdict"] == "cannot_tell"
    assert judged["r0"]["clause"] == "relations_failed:not_boolean"
    assert judged["r0"]["by"] == ["not_boolean"]

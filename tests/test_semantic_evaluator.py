"""Pin the frozen semantic evaluator and controller interfaces with authored answers."""

import copy
import json
from pathlib import Path

import pytest

from uroboros.harness import semantic_contract, semantic_epoch, semantic_questions
from uroboros.semantics import relational_contract, relational_eval, semantic_operators

FIXTURE = Path(__file__).parent / "fixtures" / "semantic_evaluator.json"
PERMISSION = FIXTURE.with_name("semantic_permission.json")


@pytest.fixture
def case():
    return json.loads(FIXTURE.read_text())


def _validate(case):
    validated = relational_contract.validate(case["contract"])
    assert validated["code"] == "semantic_contract:ready", validated
    return validated


def _seat(case, *, probes=None, declarations=None):
    if declarations is None:
        declarations = {
            "put": "def put(self, expiry: int) -> None",
            "save": "def save(self, now: int) -> None",
            "restore": "def restore(self, now: int) -> None",
            "visible_at": "def visible_at(self, now: int) -> bool",
        }
    seated = semantic_contract.seat(
        {
            "contract": case["contract"],
            "authority": {"kind": "authored", "source": "authored fixture"},
            "probes": case["probes"] if probes is None else probes,
        },
        declarations,
        case["policy"],
    )
    assert seated["code"] == "semantic_seat:ready", seated
    return seated


def _family(validated, case, limits=None):
    return semantic_operators.generate(validated, case["policy"], None, limits)


def _fact(validated, name, **bindings):
    return {"id": name, "basis": validated["basis"], "bindings": bindings}


def _visible(validated, facts, limits=None):
    return relational_eval.evaluate(validated, facts, {"ref": "visible"}, limits)


def test_validated_contract_detaches_its_wire_from_the_caller(case):
    original = copy.deepcopy(case["contract"])
    checked = _validate(case)
    assert checked["contract"] == original
    assert all(len(checked[key]) == 64 for key in ("basis", "meaning"))

    case["contract"]["roles"]["capture_time"]["domain"].append(9)
    assert checked["contract"] == original
    assert _validate(case)["basis"] != checked["basis"]


def test_instantiation_substitutes_formals_and_keeps_lexical_shadowing():
    free = {"op": "lt", "args": [{"ref": "value"}, {"literal": 8}]}
    local = {"quantifier": "all", "binder": "value", "body": free}
    definition = {
        "parameters": ["value"],
        "body": {"op": "and", "args": [free, local]},
    }
    result = relational_contract.instantiate(
        definition, {"value": {"ref": "current"}}, ["current"]
    )
    assert result == {
        "code": "semantic_contract:instantiated",
        "term": {
            "op": "and",
            "args": [
                {"op": "lt", "args": [{"ref": "current"}, {"literal": 8}]},
                local,
            ],
        },
    }


def test_instantiation_freshens_a_binder_without_changing_its_domain():
    result = relational_contract.instantiate(
        {
            "parameters": ["candidate"],
            "body": {
                "quantifier": "all",
                "binder": "value",
                "body": {
                    "op": "eq",
                    "args": [{"ref": "candidate"}, {"ref": "value"}],
                },
            },
        },
        {"candidate": {"ref": "value"}},
        ["value"],
    )
    assert result["code"] == "semantic_contract:instantiated", result
    term = result["term"]
    assert term["binder"] != "value"
    assert term["domain"] == "value"
    assert term["body"]["args"] == [{"ref": "value"}, {"ref": term["binder"]}]


def test_recursive_definition_cannot_become_an_admitted_contract(case):
    case["contract"]["definitions"]["remaining"]["body"] = {
        "call": "remaining",
        "args": [{"ref": "original_expiry"}, {"ref": "capture_time"}],
    }
    result = relational_contract.validate(case["contract"])
    assert result["code"].startswith("semantic_contract:")
    assert result["code"] != "semantic_contract:ready"
    assert result["detail"]


def test_entailment_refutation_and_open_are_observed_on_same_contract(case):
    checked = _validate(case)
    early = _visible(checked, [_fact(checked, "early", capture_time=2)])
    late = _visible(checked, [_fact(checked, "late", capture_time=7)])
    open_result = _visible(checked, [])

    assert early["code"] == "semantic_eval:entailed"
    assert early["forced"]["visible"] is True
    assert {"early", "visibility"} <= set(early["support"])
    assert late["code"] == "semantic_eval:refuted"
    assert late["forced"]["visible"] is False
    assert {"late", "visibility"} <= set(late["support"])
    assert open_result["code"] == "semantic_eval:open"
    assert open_result["witnesses"]["positive"]["capture_time"] == 2
    assert open_result["witnesses"]["negative"]["capture_time"] == 7
    assert "visible" not in open_result["forced"]


def test_current_support_survives_retraction_and_last_support_reopens(case):
    checked = _validate(case)
    fact = _fact(checked, "first", capture_time=2)
    independent = _fact(checked, "independent", capture_time=2)
    assert _visible(checked, [fact, independent])["code"] == "semantic_eval:entailed"

    retained = _visible(checked, [independent])
    assert retained["code"] == "semantic_eval:entailed"
    assert "independent" in retained["support"] and "first" not in retained["support"]
    assert _visible(checked, [])["code"] == "semantic_eval:open"


def test_colliding_fact_and_obligation_id_do_not_alias_required_support(case):
    checked = _validate(case)
    collided = _visible(checked, [_fact(checked, "visibility", capture_time=2)])
    assert collided["code"] == "semantic_eval:invalid", collided
    assert collided["forced"] == {}


@pytest.mark.parametrize("bindings", [{"capture_time": True}, {"visible": 1}])
def test_bool_and_int_are_distinct_admitted_fact_types(case, bindings):
    checked = _validate(case)
    invalid = _visible(checked, [_fact(checked, "mistyped", **bindings)])
    assert invalid["code"] == "semantic_eval:invalid", invalid
    assert invalid["forced"] == {}


def test_foreign_facts_and_inconsistent_premises_supply_no_determination(case):
    checked = _validate(case)
    foreign = dict(_fact(checked, "early", capture_time=2), basis="f" * 64)
    invalid = _visible(checked, [foreign])
    assert invalid["code"] == "semantic_eval:invalid", invalid
    assert invalid["forced"] == {}

    inconsistent = _visible(
        checked,
        [
            _fact(checked, "early", capture_time=2),
            _fact(checked, "late", capture_time=7),
        ],
    )
    assert inconsistent["code"] == "semantic_eval:inconsistent"
    assert inconsistent["forced"] == {}


def test_bounded_evaluation_cannot_generalize_from_first_witness(case):
    result = _visible(_validate(case), [], {"assignments": 1, "steps": 100000})
    assert result["code"] == "semantic_eval:bounded", result
    assert "visible" not in result["forced"]
    assert "capture_time" not in result["forced"]


def test_operator_changes_owning_definition_and_preserves_other_meanings(case):
    checked = _validate(case)
    family = _family(checked, case)
    assert family["code"] == "semantic_variants:ready", family
    by_site = {row["site"]: row for row in family["variants"]}
    assert set(by_site) == {"remaining_anchor", "restart_full_lifetime"}
    rival = by_site["remaining_anchor"]["contract"]
    edited = copy.deepcopy(case["contract"])
    edited["definitions"]["remaining"]["body"]["args"][1] = {"ref": "restore_time"}
    assert rival["contract"] == edited
    assert checked["contract"] == case["contract"]
    assert rival["basis"] != checked["basis"]

    for probe in case["probes"]:
        subject = _fact(rival, probe["id"], **probe["bind"])
        result = _visible(rival, [subject])
        assert result["code"] == "semantic_eval:refuted"


def test_variant_limit_keeps_an_explicit_residual(case):
    checked = _validate(case)
    limited = _family(checked, case, {"variants": 1})
    assert limited["code"] == "semantic_variants:bounded", limited
    assert len(limited["variants"]) == 1
    assert limited["residuals"]


TWO = {"literal": 2}
VALUE = {"ref": "value"}
SELECTS_TWO = {"op": "eq", "args": [VALUE, TWO]}
ALL_MEMBERS = {
    "quantifier": "all",
    "binder": "member",
    "domain": "value",
    "body": {"op": "le", "args": [{"ref": "member"}, VALUE]},
}


@pytest.mark.parametrize(
    ("operator", "target", "rival", "target_code", "rival_code"),
    [
        (
            "vary_boundary",
            {"op": "lt", "args": [VALUE, TWO]},
            {"op": "le", "args": [VALUE, TWO]},
            "refuted",
            "open",
        ),
        (
            "vary_polarity",
            SELECTS_TWO,
            {"op": "not", "args": [SELECTS_TWO]},
            "entailed",
            "refuted",
        ),
        (
            "vary_quantifier",
            ALL_MEMBERS,
            {**ALL_MEMBERS, "quantifier": "any"},
            "entailed",
            "open",
        ),
    ],
    ids=["closed-boundary", "inverted-obligation", "quantifier-scope"],
)
def test_registered_operator_requires_its_own_relation_shape(
    operator, target, rival, target_code, rival_code
):
    case = {
        "contract": {
            "format": "semantic.contract/1",
            "id": "one_relation",
            "roles": {"value": {"sort": "int", "domain": [1, 2]}},
            "definitions": {},
            "obligations": [
                {
                    "id": "bound",
                    "predicate": target,
                    "source": "authored integer relation",
                }
            ],
        },
        "policy": {
            "format": "semantic.policy/1",
            "sites": [
                {
                    "id": "bound_reading",
                    "operator": operator,
                    "owner": "obligation",
                    "name": "bound",
                    "path": [],
                    "alternatives": [rival, {"literal": True}],
                }
            ],
        },
    }
    checked = _validate(case)
    family = _family(checked, case)
    [variant] = family["variants"]
    assert variant["operator"] == operator
    assert variant["contract"]["contract"]["obligations"][0]["predicate"] == rival
    [refusal] = family["residuals"]
    assert refusal["code"] == "semantic_variants:inapplicable"
    assert refusal["site"] == variant["site"] == "bound_reading"
    for version, outcome in ((checked, target_code), (variant["contract"], rival_code)):
        result = relational_eval.evaluate(version, [], SELECTS_TWO, None)
        assert result["code"] == f"semantic_eval:{outcome}", result


def test_planner_obtains_both_separators_from_same_authored_fixture(case):
    seated = _seat(case)
    family = _family(seated["validated"], case)
    by_id = {row["id"]: row["site"] for row in family["variants"]}
    asked = []
    for key in ("first_question", "second_question"):
        plan = semantic_questions.plan(seated, family, {"asked": asked}, None)
        if not asked:
            assert plan["coverage"]["size"] == case["expected"]["minimum_histories"]
            assert set(plan["coverage"]["chosen"]) == set(case["expected"]["target"])
        selected = plan["selected"]
        expected_id = case["expected"][key]
        assert selected["id"] == expected_id, plan
        assert selected["expected"] is case["expected"]["target"][expected_id]
        assert selected["basis"] == seated["basis"]
        assert [by_id[variant] for variant in selected["separates"]] == case[
            "expected"
        ]["separates"][expected_id]
        asked.append(expected_id)

    assert len(asked) == case["expected"]["minimum_histories"]
    exhausted = semantic_questions.plan(seated, family, {"asked": asked}, None)
    assert exhausted["selected"] is None


def test_plan_cannot_treat_unmeasured_predictions_as_equivalence(case):
    seated = _seat(case)
    family = _family(seated["validated"], case)
    incomplete = semantic_questions.plan(
        seated, family, {"asked": []}, {"probes": 2, "assignments": 0, "steps": 0}
    )
    exhausted = semantic_questions.plan(
        seated, family, {"asked": [probe["id"] for probe in case["probes"]]}, None
    )
    assert incomplete["selected"] is None
    assert incomplete["code"] != exhausted["code"]
    assert incomplete["residuals"]


def test_probe_catalog_changes_seat_basis_even_when_laws_agree(case):
    first = _seat(case)
    second = _seat(case, probes=list(reversed(case["probes"])))
    assert first["validated"]["basis"] == second["validated"]["basis"]
    assert first["basis"] != second["basis"]


def test_probe_identity_is_distinct_from_an_equally_named_obligation(case):
    early = dict(case["probes"][0], id="visibility")
    seated = _seat(case, probes=[early, case["probes"][1]])
    family = _family(seated["validated"], case)
    plan = semantic_questions.plan(seated, family, {"asked": []}, None)
    selected = plan["selected"]
    assert selected["id"] == early["id"], plan
    assert selected["expected"] is True
    assert [row["probe"] for row in plan["comparisons"]] == [
        "visibility",
        "capture_late",
    ]


def test_planner_preserves_permission_question_when_runtime_result_can_agree():
    case = json.loads(PERMISSION.read_text())
    expected = case["expected"]
    intent = case["probes"][0]
    runtime = {
        **intent,
        "id": "run_existing_choice",
        "mode": "call",
        "execution": {"name": "choose", "args": [], "kwargs": {}},
    }
    declarations = {"choose": "def choose() -> str"}
    seated = _seat(case, probes=[runtime, intent], declarations=declarations)
    family = _family(seated["validated"], case)
    [variant] = family["variants"]
    plan = semantic_questions.plan(seated, family, {"asked": []}, None)

    selected = plan["selected"]
    assert selected["id"] == intent["id"] and selected["mode"] == "intent", plan
    assert plan["coverage"]["size"] == 1
    assert plan["coverage"]["chosen"] == [intent["id"]]
    [comparison] = [row for row in plan["comparisons"] if row["probe"] == intent["id"]]
    assert comparison["target"] == expected["target"]
    assert comparison["rivals"][variant["id"]] == expected["rival"]
    assert set(comparison["rivals"][variant["id"]]) - set(comparison["target"]) == {
        expected["distinguishing_membership"]
    }

    event = {"basis": seated["basis"], "kind": "question", "plan": plan}
    decision = semantic_epoch.advance(None, event, seated, None)
    assert decision["action"] == expected["action"], decision
    assert decision["epoch"]["asked"] == [intent["id"]]
    duplicate = semantic_epoch.advance(decision["epoch"], event, seated, None)
    assert duplicate["epoch"]["asked"] == [intent["id"]]

    calls_only = _seat(case, probes=[runtime], declarations=declarations)
    assert (
        semantic_questions.plan(calls_only, family, {"asked": []}, None)["selected"]
        is None
    )


def _snapshot(source, prerequisite, behavior, *, stable="passed", observer="d" * 64):
    return {
        "source": source * 64,
        "observer": observer,
        "rows": [
            {"id": "constructor", "standing": prerequisite, "kind": "prerequisite"},
            {"id": "visibility", "standing": behavior, "kind": "behavior"},
            {"id": "public_name", "standing": stable, "kind": "behavior"},
        ],
    }


def _check(state, seated, observation, *, basis=None):
    event = {
        "basis": seated["basis"] if basis is None else basis,
        "kind": "checked",
        "observation": observation,
    }
    return semantic_epoch.advance(state, event, seated, None)


def test_newly_runnable_candidate_is_repaired_without_calling_it_a_regression(case):
    seated = _seat(case)
    baseline = _snapshot("a", "contradicted", "unreached")
    blocked = _check(None, seated, baseline)
    assert blocked["action"] == "repair_prerequisite", blocked
    assert blocked["epoch"]["incumbent"] == baseline

    runnable = _snapshot("b", "passed", "contradicted")
    revealed = _check(blocked["epoch"], seated, runnable)
    assert revealed["action"] == "repair", revealed
    assert revealed["epoch"]["incumbent"] == runnable

    mixed = _snapshot("c", "passed", "passed", stable="contradicted")
    guarded = _check(revealed["epoch"], seated, mixed)
    assert guarded["action"] == "test_subpatch", guarded
    assert guarded["epoch"]["incumbent"] == runnable


def test_stale_basis_cannot_replace_incumbent_or_authorize_delivery(case):
    seated = _seat(case)
    baseline = _snapshot("a", "passed", "contradicted")
    checked = _check(None, seated, baseline)
    usable = _snapshot("b", "passed", "passed")
    foreign = _check(checked["epoch"], seated, usable, basis="e" * 64)
    assert foreign["action"] != "deliver"
    assert foreign["epoch"]["incumbent"] == baseline

    accepted = _check(checked["epoch"], seated, usable)
    assert accepted["action"] == "deliver", accepted
    assert accepted["epoch"]["incumbent"] == usable


def test_changed_observer_and_missing_protected_pass_do_not_adopt_new_source(case):
    seated = _seat(case)
    baseline = _snapshot("a", "passed", "contradicted")
    checked = _check(None, seated, baseline)

    changed_engine = _snapshot("b", "passed", "passed", observer="f" * 64)
    foreign = _check(checked["epoch"], seated, changed_engine)
    assert foreign["action"] == "inspect_observation", foreign
    assert foreign["epoch"]["incumbent"] == baseline

    unobserved = _snapshot("b", "passed", "passed", stable="unavailable")
    blocked = _check(checked["epoch"], seated, unobserved)
    assert blocked["action"] == "inspect_observation", blocked
    assert blocked["epoch"]["incumbent"] == baseline
    assert blocked["evidence"]["unverified_protected"] == ["public_name"]
    assert blocked["evidence"]["lost"] == []


def test_public_execution_identity_keeps_types_order_and_handle_effects():
    construct = {"args": [], "kwargs": {"x": 1, "y": 2}}
    history = {"construct": construct, "steps": [
        {"method": "view", "capture": "h", "args": [True], "kwargs": {"x": 1, "y": 2}},
        {"action": "set_item", "handle": "h", "path": [0], "value": 2},
        {"method": "read"},
    ]}
    original = semantic_questions.execution_keys(history, 2)
    for modify, first_changed in (
        (lambda h: h["construct"].update(kwargs={"y": 2, "x": 1}), 0),
        (lambda h: h["steps"][0].update(args=[1]), 1),
        (lambda h: h["steps"][0].update(kwargs={"y": 2, "x": 1}), 1),
        (lambda h: h["steps"][1].update(value=3), 2),
    ):
        changed = copy.deepcopy(history)
        modify(changed)
        keys = semantic_questions.execution_keys(changed, 2)
        assert original[:first_changed] == keys[:first_changed]
        assert set(original[first_changed:]).isdisjoint(keys[first_changed:])


@pytest.mark.parametrize("standing,observed,reason", [
    ("unavailable", None, "unavailable"),
    ("unreached", None, "unreached"),
    ("interrupted", None, "interrupted"),
    ("contradicted", {"return": 1}, "outside_output_domain"),
    ("contradicted", {"raises": "TypeError"}, "unsupported_outcome_channel"),
])
def test_public_blockers_do_not_exclude_a_behavior_hypothesis(case, standing, observed, reason):
    seated = _seat(case)
    family = _family(seated["validated"], case)
    probe = case["probes"][0]
    execution = probe["execution"]
    key = semantic_questions.execution_keys(execution["history"], execution["point"])[-1]
    snapshot = _snapshot("a", "passed", "contradicted")
    point = {"key": key, "row": "history:0:3", "standing": standing}
    if observed is not None:
        point["outcome"] = observed
    snapshot["public"] = {"basis": seated["basis"], "behavior_basis": "b" * 64, "points": [point]}
    checked = _check(None, seated, snapshot)
    plan = semantic_questions.plan(seated, family, checked["epoch"], receiver={
        "source": snapshot["source"], "observer": snapshot["observer"], "repair": True,
    })
    residual = plan["behavioral_residual"]
    assert plan["selected"] is None
    assert residual["direct"] == [] and residual["inferred_exclusions"] == {}
    assert {row["probe"]: row["reason"] for row in residual["blockers"]}[probe["id"]] == reason
    assert all(rival["standing"] == "unclassified" for rival in residual["rivals"].values())


def test_public_residual_learns_only_from_the_exact_source_observer_and_authority(case):
    seated = _seat(case)
    family = _family(seated["validated"], case)
    probe = case["probes"][0]
    execution = probe["execution"]
    key = semantic_questions.execution_keys(execution["history"], execution["point"])[-1]
    snapshot = _snapshot("a", "passed", "contradicted")
    point = {"key": key, "row": "history:0:3", "standing": "passed", "outcome": {"return": True}}
    snapshot["public"] = {"basis": seated["basis"], "behavior_basis": "c" * 64, "points": [point]}
    checked = _check(None, seated, snapshot)

    def residual(epoch, source="a" * 64, observer=snapshot["observer"]):
        return semantic_questions.plan(seated, family, epoch, receiver={
            "source": source, "observer": observer,
        })["behavioral_residual"]

    measured = residual(checked["epoch"])
    assert len(measured["direct"]) == 1
    assert len(measured["inferred_exclusions"]) == 1
    assert measured["unrepresented_behavior"] == "open"
    assert residual(checked["epoch"], source="b" * 64)["direct"] == []
    assert residual(checked["epoch"], observer="e" * 64)["direct"] == []
    stale = copy.deepcopy(snapshot)
    stale["public"]["basis"] = "e" * 64
    refused = _check(checked["epoch"], seated, stale)
    assert refused["code"] == "semantic_epoch:public_basis"
    assert refused["epoch"] == checked["epoch"]

    reread = copy.deepcopy(snapshot)
    reread["public"]["points"][0]["outcome"] = {"return": False}
    ambiguous = _check(checked["epoch"], seated, reread)
    open_again = residual(ambiguous["epoch"])
    assert open_again["direct"] == [] and open_again["inferred_exclusions"] == {}
    assert any(row["reason"] == "ambiguous" for row in open_again["blockers"])

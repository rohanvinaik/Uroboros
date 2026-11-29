"""Ordinary receiver authority and reviewed compound observations; no live calls."""

import ast
import json
from copy import deepcopy
from pathlib import Path

import pytest

from uroboros.harness import (
    contract,
    detective,
    model,
    receiver_coverage as coverage,
    receiver_inquiry,
    receiver_semantic,
    receiver_semantic_authoring as authoring,
    semantic_questions,
    state_contract,
)


# Use the real annotated heading register, including a positional-only role.
PROSE = '''- actuate(self, route, /) -> bool:
  If `route` is 1, return False.
  If `route` is True, return True.
  Observe the following state with `count`.
- count(self) -> int:
  Return the current number of activations. A Boolean route adds one activation; the integer route leaves it unchanged.

actuate(1) returns False
count() returns 0
'''
SIGNATURES = {"actuate": "def actuate(self, route, /) -> bool:", "count": "def count(self) -> int:"}
NS = "receiver_coverage:"


def _prepare(prose=PROSE, signatures=SIGNATURES, histories=None):
    semantics = state_contract.derive(prose, signatures, histories)
    return coverage.prepare(prose, signatures, semantics)


def _cases(receipt):
    return [row for row in receipt["obligations"] if row["kind"] == "partition_case"]


def _call(method, *args, expected=...):
    step = {"method": method, "args": list(args)}
    if expected is not ...:
        step["expect"] = {"return": expected}
    return step


@pytest.mark.parametrize(("act", "read", "role"), [
    ("actuate", "count", "route"), ("transmit", "pending", "kind"),
])
def test_source_linked_typed_cases_do_not_depend_on_callable_or_example_names(act, read, role):
    def rename(text):
        return text.replace("actuate", act).replace("count", read).replace("route", role)

    prose = rename(PROSE).replace("\n", "\r\n")
    signatures = {rename(name): rename(decl) for name, decl in SIGNATURES.items()}
    receipt = _prepare(prose, signatures)
    assert receipt["code"] == coverage.OPEN
    represented, missing = _cases(receipt)
    assert represented["case"] == 1 and type(represented["case"]) is int
    assert missing["case"] is True
    assert represented["standing"] == "represented" and missing["standing"] == "observation_gap"
    assert len(represented["witnesses"]) == 1
    assert represented["witnesses"][0]["action"] == 0 and represented["witnesses"][0]["point"] == 1
    reason = receipt["review_needed"]
    assert reason["code"] == coverage.REVIEW and reason["obligations"] == [missing]
    [observation] = reason["missing_observations"]
    assert observation["method"] == act and observation["observer_methods"] == [read]
    assert observation["channels"] == ["action_return", "following_state"]
    source = missing["source"]
    assert source["line"] == 3
    assert prose[slice(*source["span"])] == source["text"] == f"  If `{role}` is True, return True."


def test_identical_history_has_one_coverage_warrant_and_a_detached_result():
    duplicate = {"steps": [_call("actuate", 1, expected=False), _call("count", expected=0)]}
    first = _prepare()
    repeated = _prepare(histories=[duplicate, duplicate])
    assert _cases(first) == _cases(repeated)
    literals = [item for item in repeated["obligations"] if item["kind"] == "literal_history"]
    assert len(literals) == 2 and all(len(p["witnesses"]) == 3 for p in literals)
    repeated["review_needed"]["public_histories"][0]["steps"][0]["args"][0] = 99
    assert _prepare(histories=[duplicate])["review_needed"]["public_histories"][0]["steps"][0]["args"] == [1]


def test_only_one_history_with_both_judgments_counts_as_coverage():
    action_only = {"steps": [_call("actuate", True, expected=True)]}
    quote_only = {"steps": [_call("actuate", True), _call("count", expected=1)]}
    result = _prepare(histories=[action_only, quote_only])
    assert _cases(result)[1]["standing"] == "observation_gap"
    assert result["review_needed"]["missing_observations"][0]["case"] is True


def _both():
    return {"steps": [_call("actuate", True, expected=True), _call("count", expected=1)]}


def test_fully_represented_cases_seat_literal_authority_with_existing_operators():
    receipt = _prepare(histories=[_both()])
    assert receipt["code"] == coverage.READY and "review_needed" not in receipt
    assert all(row["standing"] == "represented" for row in _cases(receipt))
    compiled = receipt["prepared"]
    assert compiled["code"] == receiver_semantic.READY
    assert {v["operator"] for v in compiled["family"]["variants"]} == {"replace_relation"}
    assert len(compiled["family"]["variants"]) == 2
    plan = semantic_questions.plan(compiled["seated"], compiled["family"], None)
    assert plan["code"] == "semantic_questions:ready"
    outcomes = {row["probe"]: row["target"][0] for row in plan["comparisons"]}
    assert sorted(type(value).__name__ for value in outcomes.values()) == ["bool", "bool", "int", "int"]
    lowered = receiver_semantic.history(plan)["prefix"]
    assert lowered["steps"][0]["expect"]["return"] is False
    assert lowered["steps"][1]["expect"] == {"return": 0}
    assert receipt["limits"][0] == {"code": NS + "unrepresented_behavior", "standing": "open"}


def test_ordered_keyword_prefixes_and_constructor_are_not_normalized_away():
    signatures = {"__init__": "def __init__(self, seed):", "take": "def take(self, **values):",
                  "read": "def read(self):"}
    histories = []
    for seed, kw, answer in [(1, {"x": 1, "y": 2}, 7), (1, {"y": 2, "x": 1}, 8),
                              (True, {"x": 1, "y": 2}, 9)]:
        histories.append({"construct": {"args": [seed]},
                          "steps": [dict(_call("take"), kwargs=kw), _call("read", expected=answer)]})
    result = _prepare("Public examples follow.", signatures, histories)
    points = result["obligations"]
    assert len(points) == len({point["prefix"] for point in points}) == 3
    compiled = result["prepared"]
    assert len(compiled["family"]["variants"]) == 2  # only the shared exact constructor
    probes = compiled["seated"]["probes"]
    assert list(probes[1]["execution"]["history"]["steps"][0]["kwargs"]) == ["y", "x"]
    assert probes[2]["execution"]["history"]["construct"]["args"][0] is True


def test_prospective_legacy_plan_is_not_a_checked_history_or_duplicate_review():
    initial = state_contract.derive(PROSE, SIGNATURES)
    extra = state_contract.derive(PROSE, SIGNATURES, [_both()])
    plan = {"code": receiver_inquiry.READY, "checks": [{"history": extra["histories"][-1]}], "semantics": extra}
    receipt = coverage.prepare(PROSE, SIGNATURES, initial, derived=plan)
    assert _cases(receipt)[1]["standing"] == "planned"
    assert "review_needed" not in receipt
    assert len(receipt["prepared"]["seated"]["probes"]) == 2


@pytest.mark.parametrize(("prose", "histories", "reason"), [
    (PROSE.replace("  If `route` is True, return True.",
                   "  If `route` is 1, return True."), None, "competing_partition"),
    (PROSE, [{"steps": [_call("actuate", 1, expected=0), _call("count", expected=0)]}],
     "state_contract_unavailable"),
    (PROSE, [{"steps": [_call("actuate", True, expected=1), _call("count", expected=1)]}],
     "conflicting_case_expectation"),
    (PROSE.replace("`route` is True", "`undeclared` is True"), None, "unsupported_guard"),
])
def test_named_limits_preserve_conflicts_and_refusals(prose, histories, reason):
    receipt = _prepare(prose, histories=histories)
    assert "review_needed" not in receipt
    [limit] = [row for row in receipt["limits"] if row["code"] == NS + reason]
    if reason == "state_contract_unavailable":
        assert limit["reason"] == "state_contract:conflicting_history"


def test_real_catalog_bound_and_malformed_history_never_produce_a_partial_seat():
    histories = [{"steps": [_call("actuate", n), _call("count", expected=n)]} for n in range(50, 83)]
    result = _prepare(histories=histories)
    assert result["code"] == coverage.BOUNDED
    assert result["limits"][-1]["code"] == NS + "relational_point_bound"
    assert "prepared" not in result and "review_needed" not in result
    assert _cases(result)[1]["standing"] == "observation_gap"
    semantics = state_contract.derive(PROSE, SIGNATURES)
    semantics["histories"][0]["steps"][0]["method"] = "_private"
    refused = coverage.prepare(PROSE, SIGNATURES, semantics)
    assert refused["code"] == coverage.OPEN and refused["limits"][-1]["reason"] == "state_contract:method"
    assert "prepared" not in refused and "review_needed" not in refused


def _term(name):
    return {"ref": name}


def _lit(value):
    return {"literal": value}


def _action(id_, method, requires, *args, **fields):
    return {"id": id_, "method": method, "requires": requires, "args": list(args), **fields}


def _draft(prose, *, roles, earlier, later, output, actions, law_lines, action_lines):
    def refs(nums):
        return [{"line": n, "text": prose.splitlines()[n - 1]} for n in nums]

    return {
        "contract": {
            "format": "semantic.contract/1", "id": "following_state", "roles": roles,
            "definitions": {"remaining": {"parameters": [earlier, later], "body": _term(later)}},
            "obligations": [{"id": "projection", "predicate": {"op": "eq", "args": [
                _term(output), {"call": "remaining", "args": [_term(earlier), _term(later)]},
            ]}}],
        },
        "policy": {"format": "semantic.policy/1", "sites": [{
            "id": "before_instead_of_after", "owner": "definition", "name": "remaining", "path": [],
            "operator": "substitute_reference", "alternatives": [_term(earlier)],
        }]},
        "probes": [],
        "experiments": [{"id": "joint_observation", "roles": [role for role in roles if role != output],
                         "output": output, "actions": actions, "observe": "inspect"}],
        "citations": {"obligations": {"projection": refs(law_lines)}, "definitions": {"remaining": refs(law_lines)},
                      "probes": {}, "experiments": {"joint_observation": {
                          "actions": {action: refs(lines) for action, lines in action_lines.items()},
                      }}},
    }


def _script(draft, decision="confirm"):
    prompts = []
    replies = iter([{"decision": "propose", "semantic": draft},
                    {"decision": decision, "reason": "Scripted review of only the original brief and projection."}])

    def chat(_endpoint, payload, _timeout, _api):
        prompts.append(json.loads(payload["messages"][-1]["content"]))
        return json.dumps({"answer": next(replies)}), {"scripted": True}

    return prompts, chat


def _seat(draft, prose=PROSE, signatures=SIGNATURES, *, receipt=None, decision="confirm"):
    prompts, chat = _script(draft, decision)
    result = authoring.seat(prose, signatures, "qwen3.5-4b", chat=chat,
                            coverage=_prepare(prose, signatures) if receipt is None else receipt)
    return result, prompts


def _fresh_draft():
    roles = {"before": {"sort": "int", "domain": [0]}, "after": {"sort": "int", "domain": [1]},
             "seen": {"sort": "int", "domain": [0, 1]}, "route": {"sort": "bool", "domain": [True]}}
    actions = [_action("inspect", "count", ["run"]),
               _action("run", "actuate", [], _term("route"), expect={"return": True})]
    return _draft(PROSE, roles=roles, earlier="before", later="after", output="seen", actions=actions,
                  law_lines=[3, 4, 6], action_lines={"run": [3, 6], "inspect": [4, 6]})


def test_a_fresh_partition_can_be_seated_only_after_independent_review():
    result, prompts = _seat(_fresh_draft())
    assert result["code"] == "receiver_semantic_authoring:ready", result.get("detail")
    assert len(prompts) == 2 and result["authority"]["independence"] == "known"
    [witness] = prompts[1]["coverage_witnesses"]
    assert witness["source"]["line"] == 3
    assert witness["witnesses"][0]["terminal_point"] == 1
    declined, prompts = _seat(_fresh_draft(), decision="dissent")
    assert declined["code"] == "receiver_semantic_authoring:review_dissent"
    assert len(prompts) == 2 and "document" not in declined


@pytest.mark.parametrize("fault", ["terminal_only", "independent_actions", "wrong_case", "wrong_citation"])
def test_review_refuses_an_unjoined_or_uncited_case_before_second_call(fault):
    draft = _fresh_draft()
    inspect, run = draft["experiments"][0]["actions"]
    if fault == "terminal_only":
        run.pop("expect")
    elif fault == "independent_actions":
        inspect["requires"] = []
    elif fault == "wrong_case":
        run["args"] = [_lit(1)]
        run["expect"] = {"return": False}
        draft["contract"]["definitions"]["remaining"]["body"] = _term("before")
        draft["policy"]["sites"][0]["alternatives"] = [_term("after")]
    else:
        draft["citations"]["experiments"]["joint_observation"]["actions"]["run"][0] = {
            "line": 2, "text": PROSE.splitlines()[1],
        }
    result, prompts = _seat(draft)
    assert result["code"] == "receiver_semantic_authoring:coverage_gap", result.get("detail")
    assert len(prompts) == 1 and "document" not in result


def test_context_cannot_fabricate_a_case_or_ignore_a_structured_literal():
    receipt = _prepare()
    altered = deepcopy(receipt)
    altered["review_needed"]["obligations"][0]["case"] = 1
    result, prompts = _seat(_fresh_draft(), receipt=altered)
    assert result["code"] == "receiver_semantic_authoring:coverage_basis" and not prompts

    quote_only = {"steps": [_call("actuate", True), _call("count", expected=5)]}
    receipt = _prepare(histories=[quote_only])
    assert receipt["review_needed"]["obligations"][0]["case"] is True
    result, prompts = _seat(_fresh_draft(), receipt=receipt)
    assert result["code"] == "receiver_semantic_authoring:history_conflict" and len(prompts) == 1


def test_ordinary_build_checks_both_reviewed_outcomes_without_an_opt_in_flag(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    brief = tmp_path / "brief.txt"
    brief.write_text(PROSE)
    interface = tmp_path / "receiver.py"
    # Implementation is only the subject of observation, never a premise.
    # The projection matches on True, but the action's own return is wrong.
    interface.write_text("""class Receiver:
    def __init__(self):
        self.total = 0

    def actuate(self, route, /) -> bool:
        self.total += type(route) is bool
        return False

    def count(self) -> int:
        return self.total
""")
    out = tmp_path / "run"
    prompts, author_chat = _script(_fresh_draft())
    writer = []

    def chat(endpoint, payload, timeout, api):
        if len(prompts) < 2:
            return author_chat(endpoint, payload, timeout, api)
        writer.append(payload)
        raise model.TransportError("writer reply withheld")

    monkeypatch.setattr(model, "chat", chat)
    status = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(interface),
                            "--path", interface.name, "--out", str(out), "--interface-attempts", "1"])
    assert status == 1
    build = json.loads((out / "build.json").read_text())
    [attempt] = build["attempts"]
    assert attempt["code"] == "interface:transport_unavailable"
    assert len(writer) == 1 and len(prompts) == 2
    assert "Current editable module" not in json.dumps(prompts)
    observation = json.loads((out / "semantic_observations_01" / "observations.json").read_text())
    action, projection = observation["rows"][-2:]
    assert action["status"] == "contradicted" and action["observed"] == {"return": False}
    assert projection["status"] == "passed" and projection["observed"] == {"return": 1}
    assert action["id"].rsplit(":", 1)[0] == projection["id"].rsplit(":", 1)[0]


def test_public_order_book_brief_seats_a_prospective_fill_and_quote_history():
    # Only original public inputs. No reference frame, starter implementation,
    # recorded reply, or grader supplies a target answer to this test.
    inputs = (Path(__file__).parents[1] / "experiments" / "corpus-20261128-full-v3-d0973f5"
              / "runs" / "59-wave6-freaky-08-limit-orderbook" / "raw" / "inputs")
    prose = (inputs / "brief.txt").read_text()
    declaration = next(node for node in ast.parse((inputs / "orderbook_base.py").read_text()).body
                       if isinstance(node, ast.ClassDef))
    signatures = {fn.name: f"def {fn.name}({ast.unparse(fn.args)}) -> {ast.unparse(fn.returns)}:"
                  for fn in declaration.body if isinstance(fn, ast.FunctionDef)}
    receipt = _prepare(prose, signatures)
    buy, sell = _cases(receipt)
    assert (buy["case"], buy["standing"], sell["case"], sell["standing"]) == (
        "buy", "represented", "sell", "observation_gap",
    )
    assert buy["ordered_selection"] and sell["ordered_selection"]
    assert sell["channels"] == ["action_return", "following_state"]
    assert sell["source"]["line"] == 8 and sell["effect_sources"][0]["line"] == 10
    assert [p["expect"]["return"] for p in receipt["obligations"]
            if p["kind"] == "literal_history" and p.get("language_gap")][2] == [
        ["b1", "s2", 98, 3], ["b1", "s1", 100, 3],
    ]

    roles = {"top": {"sort": "int", "domain": [18]}, "next": {"sort": "int", "domain": [17]},
             "quote": {"sort": "int", "domain": [17, 18]}, "incoming": {"sort": "side", "domain": ["sell"]}}
    fills = {"return": [["H", "S", 18, 2], ["L", "S", 17, 1]]}
    actions = [
        _action("inspect", "best_bid", ["sweep"]),
        _action("sweep", "add_order", ["higher"], _lit("S"), _term("incoming"), _term("next"), _lit(3), expect=fills),
        _action("higher", "add_order", ["lower"], _lit("H"), _lit("buy"), _term("top"), _lit(2)),
        _action("lower", "add_order", [], _lit("L"), _lit("buy"), _term("next"), _lit(4)),
    ]
    draft = _draft(prose, roles=roles, earlier="top", later="next", output="quote", actions=actions,
                   law_lines=[8, 9, 10, 14], action_lines={"lower": [5, 10], "higher": [5, 10],
                                                           "sweep": [5, 8, 9, 10], "inspect": [14]})
    reviewed, prompts = _seat(draft, prose, signatures, receipt=receipt)
    assert reviewed["code"] == "receiver_semantic_authoring:ready", reviewed.get("detail")
    assert len(prompts) == 2 and reviewed["authority"]["independence"] == "known"
    prepared = receiver_semantic.prepare(reviewed["document"], signatures)
    plan = semantic_questions.plan(prepared["seated"], prepared["family"], None)
    assert plan["selected"]["expected"] == 17
    semantics = state_contract.derive(prose, signatures)
    lowered = receiver_semantic.coverage(plan, semantics, signatures)
    assert lowered["code"] == receiver_semantic.HISTORY
    assert lowered["semantics"]["histories"][:-1] == semantics["histories"]
    steps = lowered["semantics"]["histories"][-1]["steps"]
    assert [step["args"] for step in steps] == [["L", "buy", 17, 4], ["H", "buy", 18, 2], ["S", "sell", 17, 3], []]
    assert steps[-2]["expect"] == fills and steps[-1]["expect"] == {"return": 17}

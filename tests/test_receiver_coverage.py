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
    receiver_inquiry,
    receiver_semantic,
    semantic_questions,
    state_contract,
)
from uroboros.harness import (
    receiver_coverage as coverage,
)
from uroboros.harness import (
    receiver_semantic_authoring as authoring,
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


def test_typed_event_contrast_preserves_the_return_and_exception_channels():
    signatures = {"set": "def set(self, mode: int) -> None:", "read": "def read(self) -> object:"}
    prose = """First example:
| Call | Expected |
|---|---|
| set(1) | returns None |
| read() | returns "ValueError" |

Second example:
| Call | Expected |
|---|---|
| set(2) | returns None |
| read() | raises ValueError |
"""
    semantics = state_contract.derive(prose, signatures)
    receipt = coverage.prepare(prose, signatures, semantics, typed_outcomes=True)
    frame = receipt["prepared"]
    plan = semantic_questions.plan(frame["seated"], frame["family"], None)
    readings = [row for row in plan["comparisons"] if row["separates"]]
    assert {json.dumps(row["target"]) for row in readings} == {
        json.dumps([{"return": "ValueError"}]), json.dumps([{"raises": "ValueError"}]),
    }
    lowered = receiver_semantic.history(plan)
    assert lowered["prefix"]["steps"][-1]["expect"] == plan["selected"]["expected"]
    from uroboros.semantics.relational_contract import same_outcome

    assert same_outcome({"return": {"a": [True, 1], "b": None}}, {"return": {"b": None, "a": [True, 1]}})
    assert not same_outcome({"return": {"a": [True, 1]}}, {"return": {"a": [1, True]}})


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


STATE_PROSE = '''- close(self, token) -> bool:
  If token is currently "active", mark it "closed" and return True; else return False.
- read(self, token) -> str:
  Return the token's current state.

read(1) returns "active"
close(1) returns True
read(1) returns "closed"
close(1) returns False
'''
STATE_SIGNATURES = {"close": "def close(self, token) -> bool:", "read": "def read(self, token) -> str:"}


@pytest.mark.parametrize("projection", ["Return the token's current state.",
                                        'Return "active", "closed", or None for an unknown token.'])
def test_current_state_guard_is_represented_only_as_exact_projection_action_pairs(projection):
    prose = STATE_PROSE.replace("Return the token's current state.", projection)
    result = _prepare(prose, STATE_SIGNATURES)
    [guard] = [row for row in result["obligations"] if row["kind"] == "current_state_guard"]
    assert guard["standing"] == "represented" and guard["scope"] == "finite_projection_and_action_returns_only"
    assert guard["observer_sources"]["read"][0]["text"].strip() == projection
    assert [(w["projection"], w["action"], w["branch"]) for w in guard["witnesses"]] == [
        (0, 1, "positive"), (2, 3, "negative"),
    ]
    assert not _cases(result) and "review_needed" not in result
    assert len(result["prepared"]["seated"]["probes"]) == 4


@pytest.mark.parametrize("change", [
    lambda p: p.replace('read(1) returns "closed"', 'read(True) returns "closed"'),
    lambda p: p.removesuffix('close(1) returns False\n'),
    lambda p: p.replace("Return the token's current state.", "Return the token's display label."),
    lambda p: p.replace('read(1) returns "closed"', 'read(1) returns None'),
])
def test_current_state_guard_without_exact_joint_evidence_remains_language_bound(change):
    result = _prepare(change(STATE_PROSE), STATE_SIGNATURES)
    [guard] = [row for row in result["obligations"] if row["kind"] == "current_state_guard"]
    assert guard["standing"] == "state_guard_language_bound" and guard["witnesses"] == []
    assert any(limit["code"] == NS + "unrepresented_current_state_guard" for limit in result["limits"])
    assert not any(limit["code"] == NS + "unsupported_guard" for limit in result["limits"])
    assert not _cases(result) and "review_needed" not in result


def test_a_present_state_guard_does_not_hide_an_unsupported_argument_guard():
    prose = STATE_PROSE.replace('- read(', '  If token is computed, return False.\n- read(')
    result = _prepare(prose, STATE_SIGNATURES)
    [guard] = [row for row in result["obligations"] if row["kind"] == "current_state_guard"]
    assert guard["standing"] == "represented"
    assert any(
        limit["code"] == NS + "unsupported_guard" and "computed" in limit["source"]["text"]
        for limit in result["limits"]
    )


def test_a_typed_state_projection_action_conflict_is_not_a_language_gap():
    result = _prepare(STATE_PROSE.replace("close(1) returns False", "close(1) returns 0"), STATE_SIGNATURES)
    [guard] = [row for row in result["obligations"] if row["kind"] == "current_state_guard"]
    assert guard["standing"] == "conflict" and guard["conflicts"][0]["branch"] == "negative"
    assert "review_needed" not in result and "prepared" not in result


@pytest.mark.parametrize(("first", "second", "standing"), [
    ('"job"', '"job"', "represented"),
    ('"job"', '"other"', "observation_gap"),
    ("1", "True", "observation_gap"),
])
def test_repeated_guard_uses_the_same_exact_key_and_never_infers_membership_from_count(first, second, standing):
    prose = f"""- reserve(self, ticket, value) -> None:
  If ticket is already registered, raise ValueError. Register ticket.
- size(self) -> int:
  Return the current number of tickets.

reserve({first}, 2) returns None
reserve({second}, 3) raises ValueError
size() returns 1
"""
    result = _prepare(prose, {"reserve": "def reserve(self, ticket, value) -> None:",
                              "size": "def size(self) -> int:"})
    [guard] = [row for row in result["obligations"] if row["kind"] == "repeated_key_guard"]
    assert guard["standing"] == standing
    assert guard["effect_standing"] == "unestablished"
    assert all(witness["point"] == 1 for witness in guard["witnesses"])


def test_repeated_key_coverage_requires_the_current_complete_outcomes_not_a_total():
    prose = """- remove(self, key) -> bool:
  If key is currently present, remove it and return True; otherwise return False.
- size(self) -> int:
  Return the current number of keys.

remove("x") returns True
remove("x") returns False
size() returns 0
"""
    signatures = {"remove": "def remove(self, key) -> bool:", "size": "def size(self) -> int:"}
    semantics = state_contract.derive(prose, signatures)
    result = coverage.prepare(prose, signatures, semantics)
    [raw] = [row for row in result["obligations"] if row["kind"] == "repeated_key_guard"]
    assert raw["standing"] == "represented"
    for completed, standing in [
        ({"history:0:2"}, "unavailable"),
        ({"history:0:0"}, "unavailable"),
        ({"history:0:0", "history:0:1"}, "checked"),
    ]:
        [checked] = coverage.checked_repeated_guards(result, semantics["histories"], signatures, completed)
        assert checked["standing"] == standing
        assert checked["effect_standing"] == "unestablished"


@pytest.mark.parametrize(("annotation", "key", "state", "contrast", "standing"), [
    ("str", '"x"', "registered", False, "checked"),
    ("str", '"x"', "archived", False, "guard_open"),
    ("int", "True", "registered", False, "observation_gap"),
    ("int", "1", "registered", False, "checked"),
    ("bool", "True", "registered", False, "checked"),
    ("str", '"x"', "registered", True, "checked"),
])
def test_public_build_distinguishes_repeated_outcomes_from_observed_guard(
    tmp_path, monkeypatch, annotation, key, state, contrast, standing,
):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    prose = f'''- add(self, key: {annotation}) -> None:
  If key is already {state}, raise ValueError. Register key.
- status(self, key: {annotation}) -> str:
  Returns the current status.

add({key}) returns None
add({key}) raises ValueError
'''
    if contrast:
        prose += f'''
status({key}) returns "new"
add({key}) returns None
status({key}) returns "registered"
add({key}) raises ValueError
'''
    brief = tmp_path / "brief.txt"
    brief.write_text(prose)
    source = tmp_path / "registry.py"
    source.write_text(f'''class Registry:
    def __init__(self):
        self.items = set()

    def add(self, key: {annotation}) -> None:
        if key in self.items:
            raise ValueError
        self.items.add(key)

    def status(self, key: {annotation}) -> str:
        return "registered" if key in self.items else "new"
''')

    def unexpected(*_):
        pytest.fail("the supplied histories already pass")

    monkeypatch.setattr(model, "chat", unexpected)
    out = tmp_path / "run"
    status = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--path", source.name,
                            "--interface", str(source), "--out", str(out)])
    assert status == 0
    delivery = json.loads((out / "receiver_coverage_checked.json").read_text())
    result = json.loads((out / "build.json").read_text())
    assert bool(result.get("receiver_unmeasured")) is (standing != "checked")
    [guard] = delivery["repeated_key_guards"]
    assert guard["standing"] == standing
    assert guard["guard_standing"] == ("separated" if contrast else "unseparated")
    assert guard["effect_standing"] == "unestablished"
    assert bool(guard["checked"]) is (standing != "observation_gap")
    if standing == "guard_open":
        assert guard["source"]["text"].strip().startswith("If key is already archived")
        assert guard["next_action"] == "supply_guard_relation_or_separating_history"


def _wire_call(method, source_lines, *args, **fields):
    return {"method": method, "args": list(args), "source_lines": source_lines, **fields}


def _script(witnesses, decision="confirm"):
    prompts = []
    replies = iter([{"decision": "propose", "witnesses": witnesses},
                    {"decision": decision, "reason": "Scripted review of only the original brief and projection."}])

    def chat(_endpoint, payload, _timeout, _api):
        prompts.append(json.loads(payload["messages"][-1]["content"]))
        return json.dumps({"answer": next(replies)}), {"scripted": True}

    return prompts, chat


def _seat(witnesses, prose=PROSE, signatures=SIGNATURES, *, receipt=None, decision="confirm"):
    prompts, chat = _script(witnesses, decision)
    result = authoring.seat(prose, signatures, "qwen3.5-4b", chat=chat,
                            coverage=_prepare(prose, signatures) if receipt is None else receipt)
    return result, prompts


def _fresh_witnesses():
    case = _prepare()["review_needed"]["obligations"][0]
    return [{"case": case["id"], "required_point": 0, "observed_point": 1, "steps": [
        _wire_call("actuate", [3, 6], True),  # literal action return is compiler-owned
        _wire_call("count", [4, 6], expect_return=1),
    ]}]


def test_a_fresh_partition_can_be_seated_only_after_independent_review():
    result, prompts = _seat(_fresh_witnesses())
    assert result["code"] == "receiver_semantic_authoring:ready", result.get("detail")
    assert len(prompts) == 2 and result["authority"]["independence"] == "known"
    assert prompts[0]["protocol"] == "receiver.coverage.witness/1"
    sheet = prompts[1]
    assert sheet["supplied_intent"] == PROSE
    assert sheet["frame"]["contract"]["definitions"] == {} and "authority" not in sheet["frame"]
    [witness] = sheet["coverage_witnesses"]
    assert witness["source"]["line"] == 3
    assert witness["witnesses"][0]["terminal_point"] == 1
    [origin] = sheet["witness_recipe"]["probes"].values()
    assert sheet["witness_recipe"]["basis"] == sheet["coverage"]["basis"]
    assert origin["contrast"]["origin"] == "public_histories" and origin["contrast"]["expected"] == 0
    [variant] = sheet["counterfactuals"]
    assert variant["operator"] == "substitute_reference"
    declined, prompts = _seat(_fresh_witnesses(), decision="dissent")
    assert declined["code"] == "receiver_semantic_authoring:review_dissent"
    assert len(prompts) == 2 and "document" not in declined


@pytest.mark.parametrize(("fault", "code"), [
    ("missing_terminal", "coverage_gap"), ("missing_join", "coverage_gap"), ("wrong_case", "coverage_gap"),
    ("wrong_case_citation", "coverage_gap"), ("wrong_projection_citation", "coverage_gap"),
    ("same_prediction", "no_grounded_alternative"), ("wrong_rival_sort", "no_grounded_alternative"),
    ("unasserted_contrast", "no_grounded_alternative"), ("conflicting_literal", "history_conflict"),
    ("non_scalar", "unsupported_terminal"), ("duplicate_keyword", "duplicate_keyword"),
    ("ill_bound", "public_operation"),
])
def test_without_a_grounded_typed_join_no_reviewer_can_seat_the_case(fault, code):
    witnesses = _fresh_witnesses()
    [witness] = witnesses
    run, inspect = witness["steps"]
    if fault == "missing_terminal":
        del inspect["expect_return"]
    elif fault == "missing_join":
        witness["steps"].insert(1, _wire_call("count", [4, 6]))
        witness["observed_point"] = 2
    elif fault == "wrong_case":
        run.update(args=[1], expect_return=False)
    elif fault == "wrong_case_citation":
        run["source_lines"] = [2]
    elif fault == "wrong_projection_citation":
        inspect["source_lines"] = [2]
    elif fault == "same_prediction":
        inspect["expect_return"] = 0
    elif fault == "wrong_rival_sort":
        inspect["expect_return"] = True
    elif fault == "unasserted_contrast":
        witness.update(contrast_point=0, required_point=1, observed_point=2)
        witness["steps"].insert(0, _wire_call("count", [4, 6]))
    elif fault == "conflicting_literal":
        run["expect_return"] = 1
    elif fault == "non_scalar":
        inspect["expect_return"] = [1]
    elif fault == "duplicate_keyword":
        run["kwargs"] = [{"name": "route", "value": True}, {"name": "route", "value": 1}]
    elif fault == "ill_bound":
        run.update(args=[], kwargs=[{"name": "route", "value": True}])
    result, prompts = _seat(witnesses)
    assert result["code"] == "receiver_semantic_authoring:" + code, result.get("detail")
    assert len(prompts) == 1 and "document" not in result


def test_context_cannot_fabricate_a_case_or_ignore_a_structured_literal():
    receipt = _prepare()
    altered = deepcopy(receipt)
    altered["review_needed"]["obligations"][0]["case"] = 1
    result, prompts = _seat(_fresh_witnesses(), receipt=altered)
    assert result["code"] == "receiver_semantic_authoring:coverage_basis" and not prompts

    quote_only = {"steps": [_call("actuate", True), _call("count", expected=5)]}
    receipt = _prepare(histories=[quote_only])
    assert receipt["review_needed"]["obligations"][0]["case"] is True
    result, prompts = _seat(_fresh_witnesses(), receipt=receipt)
    assert result["code"] == "receiver_semantic_authoring:history_conflict" and len(prompts) == 1


@pytest.mark.usefixtures("archived_v6_receiver_wire")
def test_archived_build_checks_both_reviewed_outcomes(tmp_path, monkeypatch):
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
    prompts, author_chat = _script(_fresh_witnesses())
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
    opening = json.loads((out / "receiver_semantic_opening.json").read_text())
    assert opening["checks"] and attempt["opening_authority"] == opening["plan"]["basis"]
    observation = json.loads((out / "baseline" / "observations.json").read_text())
    action, projection = observation["rows"][-2:]
    assert action["status"] == "contradicted" and action["observed"] == {"return": False}
    assert projection["status"] == "passed" and projection["observed"] == {"return": 1}
    assert action["id"].rsplit(":", 1)[0] == projection["id"].rsplit(":", 1)[0]
    warrant = attempt["construction"]["warrant"]
    assert warrant["row"] == action["id"] and projection["id"] not in warrant["protected"]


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

    from scripts.replay_corpus_decisions import orderbook_fixture

    script = orderbook_fixture(prose)
    turns = []

    def chat(_endpoint, payload, _timeout, _api):
        role, reply, telemetry = script(payload)
        turns.append(role)
        return reply, telemetry

    reviewed = authoring.seat(prose, signatures, "qwen3.5-4b", chat=chat, coverage=receipt)
    assert reviewed["code"] == "receiver_semantic_authoring:ready", reviewed.get("detail")
    assert turns == ["author", "reviewer"] and reviewed["authority"]["independence"] == "known"
    prepared = receiver_semantic.prepare(reviewed["document"], signatures)
    plan = semantic_questions.plan(prepared["seated"], prepared["family"], None)
    assert plan["selected"]["expected"] == 98
    semantics = state_contract.derive(prose, signatures)
    lowered = receiver_semantic.coverage(plan, semantics, signatures)
    assert lowered["code"] == receiver_semantic.HISTORY
    assert lowered["semantics"]["histories"][:-1] == semantics["histories"]
    steps = lowered["semantics"]["histories"][-1]["steps"]
    assert [step["args"] for step in steps] == [["s1", "buy", 100, 5], ["s2", "buy", 98, 3], [], ["b1", "sell", 98, 6], []]
    assert steps[2]["expect"] == {"return": 100}
    assert steps[-2]["expect"] == {"return": [["s1", "b1", 100, 5], ["s2", "b1", 98, 1]]}
    assert steps[-1]["expect"] == {"return": 98}
    [origin] = reviewed["witness_recipe"]["probes"].values()
    assert origin["contrast"]["origin"] == "proposed_prefix" and origin["contrast"]["point"] == 2
    assert origin["plan"] in {p["id"] for p in receipt["call_planning"]["plans"]}

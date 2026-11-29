"""Source-only finite ordered-selection controls, with explicitly scripted authority."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from scripts.semantic_arc import _Index
from uroboros.harness import interface_build, receiver_coverage, receiver_semantic, semantic_questions, state_contract

PROSE = '''cycle(self, mode, label) -> str | None:
  Validate mode in ("left", "right").
  Incoming "left" chooses the first stored right label, in arrival order.
  Incoming "right" chooses the last stored left label, in arrival order.
  Remove and return the selected label without storing the incoming label; if none qualifies, store the incoming label on its side and return None.
  Observe the following state with size().
size(self) -> int:
  Return current total stored labels.

Worked example:

| Call | Expected |
|---|---|
| `cycle("right", "a")` | returns `None` |
| `cycle("right", "b")` | returns `None` |
| `cycle("left", "c")` | returns `"a"` |
| `size()` | returns `1` |
'''
SIGNATURES = {"cycle": "def cycle(self, mode, label):", "size": "def size(self):", "tick": "def tick(self):"}
SETUP = [{"steps": [
    {"method": "cycle", "args": ["left", "a"], "expect": {"return": None}},
    {"method": "cycle", "args": ["left", "b"], "expect": {"return": None}},
    {"method": "size", "args": [], "expect": {"return": 2}},
]}]


def _prepare(prose=PROSE, signatures=SIGNATURES, extra=()):
    semantics = state_contract.derive(prose, signatures, list(extra))
    assert semantics["code"] == "state_contract:ready", semantics
    return semantics, receiver_coverage.prepare(prose, signatures, semantics)


def _script(prompts, *, decision="confirm", mutate=None, abstain=False):
    def chat(_endpoint, payload, _timeout, _api):
        prompt = json.loads(payload["messages"][0]["content"])
        prompts.append(prompt)
        if len(prompts) == 1:
            catalog = prompt["coverage"]["call_planning"]
            chosen = catalog["plans"][0]
            assert chosen["unlock"] == [3, 4] and chosen["steps"][2]["outcome"]["expect"] == {"return": 2}
            results = [{"point": 3, "return": "b", "source_lines": [2, 4, 5]},
                       {"point": 4, "return": 1, "source_lines": [5, 6, 8]}]
            selection = {"plan": chosen["id"], "results": results}
            if mutate:
                mutate(selection)
            result = {"decision": "propose", "selections": [selection]}
            if abstain:
                result = {"decision": "abstain", "reason": "Scripted unavailable values."}
        else:
            [probe] = prompt["grounded_probes"]
            steps = probe["execution"]["history"]["steps"]
            # Separate fixture judgment: two left records, right selects last,
            # consumes exactly one and does not store the incoming record.
            assert [step["args"] for step in steps] == [["left", "a"], ["left", "b"], [], ["right", "c"], []]
            assert steps[3]["expect"] == {"return": steps[1]["args"][1]}
            [comparison] = prompt["grounding"]["comparisons"]
            assert comparison["target"] == [len(steps[:2]) - 1] and [2] in comparison["rivals"].values()
            result = {"decision": decision, "reason": "Scripted independent coverage judgment."}
        return json.dumps({"answer": result}), {"scripted": True}

    return chat


@pytest.mark.parametrize("fault", [
    None, "contrast_value", "contrast_type", "contrast_prefix", "contrast_point", "contrast_authority",
    "terminal_value", "terminal_type", "terminal_prefix", "terminal_authority",
])
def test_generic_call_sheet_keeps_exact_checked_prefix_and_joins_action_and_projection(fault):
    semantics, receipt = _prepare(extra=SETUP)
    catalog = receipt["call_planning"]
    first, *alternates = catalog["plans"]
    assert alternates and [p["point"] for p in first["steps"]] == list(range(5))
    assert first["steps"][0]["outcome"]["expect"] == {"return": None}
    assert first["steps"][2]["outcome"]["standing"] == "checked_public_history"
    assert all("expect" not in first["steps"][point]["outcome"] for point in first["unlock"])
    assert first["domain_standing"] == "provisional_requires_independent_review"
    assert receipt == _prepare(extra=SETUP)[1]
    prompts = []
    admitted, prepared, authored, block = interface_build._ordinary_coverage(
        PROSE, SIGNATURES, semantics, None, "qwen3.5-4b", _script(prompts),
    )
    assert block is None and len(prompts) == 2, authored
    plan = semantic_questions.plan(prepared["seated"], prepared["family"], None)
    lowered = receiver_semantic.coverage(plan, semantics, SIGNATURES)
    assert lowered["code"] == receiver_semantic.HISTORY
    histories = lowered["semantics"]["histories"]
    assert histories[:-1] == semantics["histories"]
    assert [s["expect"] for s in histories[-1]["steps"]][-3:] == [{"return": 2}, {"return": "b"}, {"return": 1}]
    [origin] = authored["witness_recipe"]["probes"].values()
    assert origin["plan"] == first["id"] and origin["call_sheet"] == first

    target = origin["contrast"] if fault and fault.startswith("contrast_") else origin
    if fault and fault.endswith("_value"):
        target["expected"] = 999
    elif fault and fault.endswith("_type"):
        target["expected"] = float(target["expected"])
    elif fault and fault.endswith("_prefix"):
        target["prefix"] = first["steps"][first["required_point"]]["prefix"]
    elif fault == "contrast_point":
        target["point"] = first["required_point"]
    elif fault == "contrast_authority":
        origin["outcomes"][first["contrast_point"]]["standing"] = "proposed_awaiting_independent_review"
    elif fault == "terminal_authority":
        origin["outcomes"][first["observed_point"]]["standing"] = "checked_public_history"

    scope = Path("run")
    author_path = scope / "receiver_semantic_authoring.json"
    records = {scope / "receiver_coverage.json": admitted, author_path: authored,
               scope / "receiver_semantic.json": prepared,
               scope / "semantic_question_01.json": {"plan": plan}}
    index = _Index(Path(), {p.as_posix(): {} for p in records}, (), records.__getitem__)
    events = {}

    def add_event(folder, kind, ordinal):
        return events.setdefault((folder.as_posix(), kind, ordinal), {"id": kind})

    index.receiver(scope, events, add_event)
    selected = events[(scope.as_posix(), "semantic_question", 1)]
    if fault is None:
        assert selected["grounding"] == [{"artifact": author_path.as_posix(),
                                          "pointer": "/witness_recipe/probes/" + plan["selected"]["id"]}]
    else:
        assert "grounding" not in selected


@pytest.mark.parametrize(("kind", "reason"), [
    ("no_seed", "no_represented_sibling"), ("branch_sort", "incompatible_branch_sorts"),
    ("arg_sort", "unsupported_seed_prefix"), ("prefix", "unsupported_seed_prefix"),
    ("observer", "unsupported_observer_signature"),
])
def test_unavailable_plan_keeps_its_reason_when_requesting_review(kind, reason):
    prose, signatures = PROSE, dict(SIGNATURES)
    if kind == "no_seed":
        prose = prose.replace('returns `"a"`', 'returns `None`')
    elif kind == "branch_sort":
        prose = prose.replace('"right"', 'True')
    elif kind == "arg_sort":
        prose = prose.replace('cycle("right", "b")', 'cycle("right", 1)')
    elif kind == "prefix":
        prose = prose.replace('| `cycle("left", "c")`', '| `tick()` | returns `None` |\n| `cycle("left", "c")`')
    else:
        signatures["size"] = "def size(self, key):"
        prose = prose.replace('size(self)', 'size(self, key)').replace('`size()`', '`size("all")`')
    _, receipt = _prepare(prose, signatures)
    request = receipt["review_needed"]
    assert "prepared" not in receipt
    assert request["fallback"] == receiver_coverage.WITNESS_FALLBACK
    catalog = receipt["call_planning"]
    assert catalog == request["call_planning"] and catalog["code"] == "plan_unavailable"
    assert catalog["basis"] == request["basis"] == receipt["basis"]
    assert {c["standing"] for c in catalog["cases"]} == {reason}
    assert receipt["limits"][-1] == {"code": "receiver_coverage:call_plan_unavailable", "cases": catalog["cases"]}


@pytest.mark.parametrize(("fault", "code"), [
    (None, "ready"), ("dissent", "review_dissent"),
    ("missing_action", "coverage_gap"), ("missing_projection", "coverage_gap"),
    ("unsupported_projection", "unsupported_terminal"),
])
def test_unsupported_initialization_can_use_the_independently_reviewed_witness(fault, code):
    prose = '''prime(self) -> None:
  Initialize empty stores before any selection.
choose(self, side, label) -> str | None:
  If side is "near", chooses the first far label in arrival order.
  If side is "far", chooses the last near label in arrival order.
  Remove and return the selected label; if no label qualifies, store the incoming label and return None.
  Observe the following state with pending().
pending(self) -> int:
  Return the number of stored labels.

| Call | Expected |
|---|---|
| `prime()` | returns `None` |
| `choose("far", "a")` | returns `None` |
| `choose("far", "b")` | returns `None` |
| `choose("near", "c")` | returns `"a"` |
| `pending()` | returns `1` |
'''
    signatures = {"prime": "def prime(self):", "choose": "def choose(self, side, label):",
                  "pending": "def pending(self):"}
    semantics, receipt = _prepare(prose, signatures)
    request = receipt["review_needed"]
    [case] = request["obligations"]
    assert case["case"] == "far" and case["ordered_selection"]
    assert case["partition_scope"] == "known_cases_only" and not case["domain_source"]
    assert receipt["call_planning"]["cases"] == [
        {"case": case["id"], "standing": "unsupported_seed_prefix", "plans": []},
    ]
    steps = [
        {"method": "prime", "args": [], "source_lines": [2]},
        {"method": "choose", "args": ["near", "a"], "source_lines": [4, 6]},
        {"method": "choose", "args": ["near", "b"], "source_lines": [4, 6]},
        {"method": "pending", "args": [], "expect_return": 2, "source_lines": [6, 7, 9]},
        {"method": "choose", "args": ["far", "c"], "expect_return": "b", "source_lines": [5, 6]},
        {"method": "pending", "args": [], "expect_return": 1, "source_lines": [6, 7, 9]},
    ]
    if fault in {"missing_action", "missing_projection"}:
        del steps[4 if fault == "missing_action" else 5]["expect_return"]
    if fault == "unsupported_projection":
        steps[5]["expect_return"] = [1]
    prompts = []

    def chat(_endpoint, payload, _timeout, _api):
        prompt = json.loads(payload["messages"][0]["content"])
        prompts.append(prompt)
        if len(prompts) == 1:
            assert prompt["protocol"] == "receiver.coverage.witness/1"
            assert prompt["coverage"] == request
            answer = {"decision": "propose", "witnesses": [{"case": case["id"], "steps": steps,
                      "contrast_point": 3, "required_point": 4, "observed_point": 5}]}
        else:
            assert len(prompts) == 2 and prompt["supplied_intent"] == prose
            [probe] = prompt["grounded_probes"]
            calls = probe["execution"]["history"]["steps"]
            assert [s["method"] for s in calls] == ["prime", "choose", "choose", "pending", "choose", "pending"]
            assert calls[4]["expect"] == {"return": calls[2]["args"][1]}
            [comparison] = prompt["grounding"]["comparisons"]
            assert comparison["target"] == [1] and [2] in comparison["rivals"].values()
            answer = {"decision": "dissent" if fault else "confirm", "reason": "Scripted review of finite outcomes."}
        return json.dumps({"answer": answer}), {"scripted": True}

    admitted, prepared, authored, block = interface_build._ordinary_coverage(
        prose, signatures, semantics, None, "qwen3.5-4b", chat,
    )
    assert admitted == receipt
    assert authored["code"] == "receiver_semantic_authoring:" + code, authored.get("detail")
    assert authored["fallback"] == request["fallback"]
    assert authored["call_planning"] == receipt["call_planning"] and "plan_selections" not in authored
    assert len(prompts) == (2 if fault in {None, "dissent"} else 1)
    if fault:
        assert prepared is None and "document" not in authored
        assert block["code"] == authored["code"]
    else:
        assert prepared["code"] == receiver_semantic.READY and block is None
        assert authored["authority"]["independence"] == "known"
        assert authored["coverage"]["basis"] == request["basis"] == authored["witness_recipe"]["basis"]
        [origin] = authored["witness_recipe"]["probes"].values()
        assert not {"plan", "call_sheet"} & origin.keys()
        [reviewed] = authored["coverage"]["witnesses"]
        [witness] = reviewed["witnesses"]
        assert "plan" not in witness
        plan = semantic_questions.plan(prepared["seated"], prepared["family"], None)
        lowered = receiver_semantic.coverage(plan, semantics, signatures)
        assert lowered["code"] == receiver_semantic.HISTORY
        histories = lowered["semantics"]["histories"]
        assert histories[:-1] == semantics["histories"]
        assert [s["expect"] for s in histories[-1]["steps"][-3:]] == [
            {"return": 2}, {"return": "b"}, {"return": 1},
        ]

        # Exercise the v3 join on these exact native receipts, without any run
        # archive or grade. Grounding points to the reviewed witness only.
        scope = Path("run")
        author_path = scope / "receiver_semantic_authoring.json"
        records = {scope / "receiver_coverage.json": admitted, author_path: authored,
                   scope / "receiver_semantic.json": prepared}
        index = _Index(Path(), {p.as_posix(): {} for p in records}, (), records.__getitem__)
        recipe = index.receiver_coverage(scope, {}, None, None)
        assert recipe == authored["witness_recipe"]
        evidence = {}
        index.recipe_grounding(evidence, scope, plan, recipe)
        assert evidence == {"grounding": [{"artifact": author_path.as_posix(),
                                           "pointer": "/witness_recipe/probes/" + witness["probe"]}]}


@pytest.mark.parametrize(("value", "code"), [(2, "non_separating_plan"), (True, "contrast_sort"), (None, "contrast_sort")])
def test_no_projection_separation_refuses_before_review(value, code):
    from uroboros.harness.receiver_semantic_authoring import seat

    _, coverage = _prepare(extra=SETUP)
    prompts = []
    chat = _script(prompts, mutate=lambda selection: selection["results"][1].update({"return": value}))
    result = seat(PROSE, SIGNATURES, "qwen3.5-4b", chat=chat, coverage=coverage)
    assert result["code"] == "receiver_semantic_authoring:" + code
    assert "document" not in result and len(prompts) == 1 and result["plan_selections"]


@pytest.mark.parametrize("kind", ["known", "missing", "duplicate", "rewrite", "stale", "abstain", "dissent", "review_abstain"])
def test_only_exact_unlocked_addresses_and_fresh_confirmation_can_activate(kind):
    from uroboros.harness.receiver_semantic_authoring import seat

    _, coverage = _prepare(extra=SETUP)
    coverage = deepcopy(coverage)
    prompts = []

    def mutate(selection):
        if kind == "known":
            selection["results"][0]["point"] = 2
        if kind == "missing":
            selection["results"].pop()
        if kind == "duplicate":
            selection["results"][1]["point"] = 3
        if kind == "rewrite":
            selection["steps"] = []

    if kind == "stale":
        coverage["review_needed"]["call_planning"]["plans"][0]["steps"][1]["args"][1] = "forged"
    decision = {"dissent": "dissent", "review_abstain": "abstain"}.get(kind, "confirm")
    result = seat(PROSE, SIGNATURES, "qwen3.5-4b", coverage=coverage,
                  chat=_script(prompts, mutate=mutate, decision=decision, abstain=kind == "abstain"))
    code = {"known": "plan_addresses", "missing": "plan_addresses", "duplicate": "plan_addresses",
            "rewrite": "call:schema_violation", "stale": "coverage_basis", "abstain": "author_abstained",
            "dissent": "review_dissent", "review_abstain": "review_abstain"}[kind]
    assert result["code"] == "receiver_semantic_authoring:" + code, result
    assert "document" not in result
    assert len(prompts) == (0 if kind == "stale" else 2 if decision != "confirm" else 1)

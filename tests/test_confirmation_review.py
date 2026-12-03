"""The review presentation keeps scope, guards and recording policy apart, and leaves every earlier digest alone.

No model is called: confirmers are scripted at the production wire (``local_calls``). The archived stress runs are
only read.
"""

import ast
import copy
import hashlib
import json
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import proposal
from tests.test_premises import BANDS, bands, seated
from uroboros.harness import (
    authoring,
    build,
    confirmation,
    contract,
    premises,
    premises_review,
    project_translation,
)

RUNS = Path(__file__).parents[1] / "experiments/corpus-20261127/runs"
# premises.digest of each archived draft's legacy restatement; the confirmations recorded under them stay valid.
LEGACY = {
    "06-transfer-donor": "431504e9d8036261db60c60ba5d9f6f7f0d604904cdc8f86ab77a3878818f093",
    "06-transfer-recipient-empty": "50326f7c95f0b93a0334304d94e559fa78c8dc0dc2b0a7353ff79140834b374b",
}
BRIEFS = {
    "06-transfer-donor": {"path": "bundle_sheets.py", "doc": "Compute the minimum number of 12-item sheets required to hold a non-negative order.",
                          "functions": [{"name": "bundle_sheets", "prose": "units is a non-negative integer. Return (units + 11) // 12.", "inputs": {"units": "int"}}]},
    "06-transfer-recipient-empty": {"path": "overage_fee.py", "doc": "Compute the overage fee in cents for usage above a 12-unit allowance.",
                                    "functions": [{"name": "overage_fee", "inputs": {"units": "int"},
                                                   "prose": "units is a non-negative integer. If units <= 12 return 0. Otherwise return (units - 12) * 5."}]},
}
AUTHOR = {"kind": "person", "model": None, "call": "supplied-brief:test"}
POLICY = ("recorded, never asked", "never decided", "Outside it nothing is decided")


def drafted(run):
    spec = BRIEFS[run]
    draft = authoring.draft(spec, AUTHOR)
    assert draft["outcome"] == "drafted", draft["residuals"]
    [qualname] = contract.call_order(draft["contract"])
    return spec, draft["contract"], qualname


def wire(call):
    return call["request"]["payload"]["messages"][0]["content"]


@pytest.mark.parametrize("run", list(BRIEFS))
def test_legacy_restatement_digest_is_byte_stable_against_the_archived_request(run):
    _, draft, qualname = drafted(run)
    compiled = premises.compile_premises(draft, qualname)
    assert premises.digest(compiled) == LEGACY[run]
    saved = RUNS / run / "raw/run/calls.json"
    if saved.is_file():  # the exact restatement the historical confirmer received
        sheet = json.loads(wire(json.loads(saved.read_text())[0]))["sheet"]
        assert hashlib.sha256(sheet["restatement"].encode()).hexdigest() == LEGACY[run]
        assert sheet["restatement"] == premises.restatement(compiled)


def test_confirmation_under_the_legacy_digest_stays_known_whatever_the_view_says():
    built = bands()
    qualname = contract.call_order(built)[0]
    assert premises.state(built, qualname) == "known"
    compiled = premises.compile_premises(built, qualname)
    assert compiled["confirmation"]["restatement"] == premises.digest(compiled)
    before = premises.restatement(compiled)
    premises_review.view(compiled)
    assert premises.restatement(compiled) == before and premises.state(built, qualname) == "known"


def test_default_request_is_the_legacy_sheet_and_view_mode_is_distinct():
    original = {"path": "m.py", "doc": "D.", "functions": [{"name": "f", "inputs": {"x": "int"}, "prose": "Return x."}]}
    legacy = confirmation.request(original, original, "f", "TEXT")
    assert legacy["sheet"]["glossary"] == confirmation.GLOSSARY and "review_mode" not in legacy["sheet"]
    shown = confirmation.request(original, original, "f", "TEXT", view=True)
    assert shown["sheet"]["glossary"] == confirmation.REVIEW_GLOSSARY and shown["sheet"]["review_mode"] == premises_review.MODE
    assert shown["instructions"] == legacy["instructions"] and shown["sheet"]["restatement"] == "TEXT"
    assert not any(term in json.dumps(confirmation.REVIEW_GLOSSARY) for term in POLICY)


@pytest.mark.parametrize("run", list(BRIEFS))
def test_view_separates_scope_from_behavior_and_drops_recording_policy(run):
    _, draft, qualname = drafted(run)
    shown = premises_review.view(premises.compile_premises(draft, qualname))
    assert "Input scope" in shown and "Declared domain: units >= 0." in shown and "units is an integer" in shown
    assert not any(term in shown for term in POLICY) and "recorded" not in shown
    assert "Clauses (each says something only where its stated condition holds)" in shown
    assert "Coverage" not in shown and "left open" not in shown and "inactive" not in shown


def test_definition_with_silent_region_shows_its_actual_applicability_and_no_global_claim():
    _, draft, qualname = drafted("06-transfer-recipient-empty")
    shown = premises_review.view(premises.compile_premises(draft, qualname))
    assert 'Rule r1: where units is at most 12: it returns 0. The brief: "If units <= 12 return 0"' in shown
    assert "Relation r2: where not (units < 13): the result is (units - 12) * 5." in shown
    assert "SILENT" not in shown and "always" not in shown and "where no rule applies" not in shown
    for claim in ("every call in scope", "left open", "still apply", "no single clause", "Coverage", "redundan"):
        assert claim not in shown


def test_guard_and_silent_complement_combine_and_unguarded_is_not_called_total():
    _, draft, qualname = drafted("06-transfer-donor")
    compiled = premises.compile_premises(draft, qualname)
    shown = premises_review.view(compiled)
    assert "Relation r1: the result is (units + 11) // 12." in shown and "every call" not in shown
    guarded = copy.deepcopy(compiled)
    guarded["relations"][0].update(when=[["units", ">=", 5]], open="units > 20")
    assert "Relation r1: where units is at least 5 and not (units > 20): the result is" in premises_review.view(guarded)


def test_narrowed_domain_refusal_condition_and_outcomes_remain_visible():
    base = premises.compile_premises(bands(domain="age >= 0", confirm=False), "age_band")
    shown = premises_review.view(base)
    assert "Declared domain: age >= 0." in shown
    assert "Rule negative: where age is less than 0: it raises ValueError." in shown
    assert "exactly one of these, and nothing else" in shown
    other = copy.deepcopy(BANDS)
    other["rules"][4]["when"] = [["age", "<", 1]]
    changed = premises_review.view(premises.compile_premises(seated("age-bands.form.json", {"age_band": other}, {"age_band": "age >= 0"}), "age_band"))
    assert changed != shown and "where age is less than 1: it raises ValueError" in changed
    wider = premises_review.view(premises.compile_premises(bands(confirm=False), "age_band"))
    assert "No narrower domain is declared." in wider and wider != shown


def test_refusal_relation_is_stated_with_its_exact_condition():
    built = seated("age-bands.form.json", {"age_band": {
        "status": "proposed", "inputs": {"age": "int"},
        "relations": [{"id": "refuse", "when": [], "holds": "(raised == 'ValueError') == (age < 0)", "clause": "A negative age is refused"}]}})
    shown = premises_review.view(premises.compile_premises(built, "age_band"))
    assert "Refusal refuse: it raises ValueError exactly when age < 0, and then no definition applies." in shown
    assert premises.CLOSURE in shown


def test_unexpressed_obligation_and_cited_test_stay_visible_and_equal_legacy_lines():
    compiled = premises.compile_premises(bands(confirm=False), "age_band")
    compiled["unexpressed"] = [{"clause": "Log each call.", "held_by": "test_log", "test": "test_log", "code": "def test_log():\n    assert True"},
                               {"clause": "Be fast.", "held_by": "the author", "test": "test_missing", "code": None}]
    shown = premises_review.view(compiled)
    lines = premises.unexpressed_lines(compiled)
    assert all(line in shown for line in lines) and "def test_log():" in shown and "define no test named test_missing" in shown
    assert "Not decided by these premises" in shown
    assert all(line in premises.restatement(compiled) for line in lines)


def scripted_confirmation(replies, run):
    spec = BRIEFS[run]
    return build.build(spec, None, MODEL, chat=_chat(*replies)) if False else None


@pytest.mark.parametrize("run", list(BRIEFS))
def test_automated_confirmation_sends_the_exact_view_and_records_the_legacy_digest(run, tmp_path):
    spec, draft, qualname = drafted(run)
    result = {"original": spec, "spec": spec, "calls": [], "confirmations": [], "residuals": [], "artifacts": {}}
    confirmed = build._confirm(tmp_path, result, draft, MODEL, _chat(AGREE))
    assert confirmed is not None and not result["residuals"]
    [call] = result["calls"]
    compiled = premises.compile_premises(draft, qualname)
    expected = confirmation.request(spec, spec, qualname, premises_review.view(compiled), view=True)
    form = confirmation.ordinary_review(expected, compiled, spec["functions"][0], framed=False,
                                        citations=confirmation.intent_citations(spec, spec, spec["functions"][0]), required=[])
    assert wire(call) == json.dumps(expected, ensure_ascii=False)
    assert call["request"]["slots"][0]["form"] == form
    assert expected["sheet"]["positional_binding"] == {"declaration_basis": "supplied declaration", "declared": ["units"],
                                                        "compiled": ["units"], "compiled_keyword_only": []}
    [row] = result["confirmations"]
    assert row["restatement"] == premises.restatement(compiled) and row["identity"] == call["identity"]
    assert row["review"] == {"mode": premises_review.MODE, "view_sha256": hashlib.sha256(premises_review.view(compiled).encode()).hexdigest(),
                             "restatement_sha256": LEGACY[run], "wire_sha256": hashlib.sha256(wire(call).encode()).hexdigest()}
    assert premises.restatement(compiled) not in wire(call)
    assert premises.state(confirmed, qualname) == "known"
    recorded = premises.compile_premises(confirmed, qualname)["confirmation"]
    assert recorded["restatement"] == LEGACY[run] and recorded["confirmer"] == call["identity"]


@pytest.mark.parametrize("decision", ["dissent", "abstain"])
@pytest.mark.parametrize("run", list(BRIEFS))
def test_rejection_and_abstention_stay_rejection(run, decision, tmp_path):
    spec, draft, qualname = drafted(run)
    result = {"original": spec, "spec": spec, "calls": [], "confirmations": [], "residuals": [], "artifacts": {}}
    reply = {"decision": decision, "reason": "The scope is not what the brief says."}
    if decision == "dissent":
        reply["objection"] = {"kind": "addition", "candidate": {"source": "restatement", "quote": "Declared domain: units >= 0."}}
    assert build._confirm(tmp_path, result, draft, MODEL, _chat(reply)) is None
    assert not result["confirmations"] and result["residuals"][-1]["code"] == f"build:build_confirm:{decision}"
    assert "review" not in json.dumps(result["residuals"])
    assert premises.state(draft, qualname) == premises.UNCONFIRMED


@pytest.mark.parametrize(("last", "action", "status"), [
    (AGREE, "confirm", None),
    ({"decision": "abstain", "reason": "I cannot settle the domain."}, "abstain", "build:build_confirm:abstain"),
    ({"decision": "dissent", "reason": "The source states an effect.",
      "objection": {"kind": "omission", "intent": "Also record each calculation."}}, "dissent", "build:build_confirm:dissent"),
    ({"decision": "dissent", "reason": "A literal order is reversed.",
      "objection": {"kind": "positional_order", "declared": ["given", "used"], "compiled": ["given", "used"]}},
     "objection_unresolved", "build:confirmation:unsupported_objection"),
])
def test_absent_order_claim_carries_checked_binding_into_a_fresh_complete_review(tmp_path, last, action, status):
    declaration = {"name": "difference", "inputs": {"given": "int", "used": "int"}, "prose": "Return used minus given."}
    spec = {"path": "difference.py", "doc": "Compute a signed result.", "functions": [declaration]}
    original = copy.deepcopy(spec)
    if action == "dissent":
        original["functions"][0]["prose"] += " Also record each calculation."
    draft = authoring.draft(spec, AUTHOR)["contract"]
    result = {"original": original, "spec": original, "calls": [], "confirmations": [], "residuals": [], "artifacts": {}}
    absent = {"decision": "dissent", "reason": "The formula reverses the signature.",
              "objection": {"kind": "positional_order", "declared": ["given", "used"], "compiled": ["used", "given"]}}
    confirmed = build._confirm(tmp_path, result, draft, MODEL, _chat(absent, last))
    initial, recheck = result["calls"]
    initial_prompt, recheck_prompt = json.loads(wire(initial)), json.loads(wire(recheck))
    assert initial["identity"] != recheck["identity"]
    first, second = result["premise_reviews"]
    assert first["identity"] == initial["identity"] and second["identity"] == recheck["identity"]
    assert first["action"] == "recheck" and second["action"] == action
    assert first["sheet_sha256"] == second["sheet_sha256"]
    assert recheck_prompt.pop("recheck")["finding"] == first["grounding"]
    assert recheck_prompt == initial_prompt
    binding = initial_prompt["sheet"]["positional_binding"]
    assert binding["declared"] == binding["compiled"] == ["given", "used"]
    assert "the result is used - given" in initial_prompt["sheet"]["restatement"]
    assert first["grounding"] == {"code": "position_claim_absent", "evidence": binding}
    if status is None:
        assert premises.state(confirmed, "difference") == "known"
        assert result["confirmations"][0]["identity"] == recheck["identity"] and not result["residuals"]
    else:
        assert confirmed is None and not result["confirmations"]
        assert result["residuals"][-1]["code"] == status
        if action == "objection_unresolved":
            assert second["grounding"]["code"] == "position_agrees"


def test_semantic_contradiction_uses_both_sides_and_authored_test_excerpts():
    sheet = {"intent_citations": {"callable": "At zero return None."},
             "restatement": "convert(x)\nAt zero it returns 0.",
             "authored_scope_and_tests": {"intent_test": {"source": "assert convert(0) == 0"}}}
    objection = {"kind": "contradiction", "intent": "At zero return None.",
                 "candidate": {"source": "authored_scope_and_tests", "quote": "assert convert(0) == 0"}}
    assert confirmation.check_objection(sheet, objection)["code"] == "grounded"
    objection["candidate"]["source"] = "restatement"
    finding = confirmation.check_objection(sheet, objection)
    assert finding["code"] == "quote_absent" and [row["present"] for row in finding["evidence"]] == [True, False]


def test_absent_excerpt_recheck_preserves_required_coverage(tmp_path):
    spec, draft, qualname = drafted("06-transfer-recipient-empty")
    coverage = {"structural": [], "behavioral": [{"spans": [{"id": "a"}, {"id": "b"}]}]}
    result = {"original": spec, "spec": spec, "calls": [], "confirmations": [], "residuals": [], "artifacts": {},
              "reading_revision": {"coverage": coverage}}
    absent = {"decision": "dissent", "reason": "The proposal has a restriction.",
              "objection": {"kind": "addition", "candidate": {"source": "restatement", "quote": "Over 24 only."}}}
    duplicate = {**AGREE, "covered": ["a", "a"]}
    assert build._confirm(tmp_path, result, draft, MODEL, _chat(absent, duplicate)) is None
    first, second = result["calls"]
    assert json.loads(wire(first))["sheet"] == json.loads(wire(second))["sheet"]
    assert json.loads(wire(second))["sheet"]["source_coverage"] == coverage
    assert first["request"]["slots"][0]["form"] == second["request"]["slots"][0]["form"]
    assert result["premise_reviews"][0]["grounding"]["code"] == "quote_absent"
    assert result["residuals"][-1]["code"] == "build:confirmation:coverage_open"
    assert not result["confirmations"] and premises.state(draft, qualname) == premises.UNCONFIRMED


def test_order_claim_uses_compiled_signature_as_distinct_from_input_inventory():
    prompt = {"instructions": "", "sheet": {}}
    compiled = {"inputs": {"one": "int", "two": "int"}, "signature": {"positional": ["two"], "keyword": ["one"]}}
    confirmation.ordinary_review(prompt, compiled, {"inputs": compiled["inputs"]}, framed=True, citations={}, required=[])
    binding = prompt["sheet"]["positional_binding"]
    assert binding == {"declaration_basis": "reviewed frame", "declared": ["one", "two"],
                       "compiled": ["two"], "compiled_keyword_only": ["one"]}
    objection = {"kind": "positional_order", "declared": ["one", "two"], "compiled": ["two"]}
    assert confirmation.check_objection(prompt["sheet"], objection) == {"code": "grounded", "evidence": binding}


def test_dissent_cannot_use_another_framed_callable_as_its_sole_source(tmp_path):
    spec = {"path": "numbers.py", "doc": "Two arithmetic operations.", "functions": [
        {"name": "balance", "inputs": {"spent": "int", "received": "int"}, "prose": "Return spent minus received."},
        {"name": "increment", "inputs": {"amount": "int"}, "prose": "Return amount plus 1."},
    ]}
    draft = authoring.draft(spec, AUTHOR)["contract"]
    result = {"original": spec, "spec": spec, "calls": [], "confirmations": [], "residuals": [], "artifacts": {}}
    wrong = {"decision": "dissent", "reason": "This obligation is missing.",
             "objection": {"kind": "omission", "intent": "Return amount plus 1."}}
    assert build._confirm(tmp_path, result, draft, MODEL, _chat(wrong, AGREE, AGREE)) is not None
    first, retry, increment = result["calls"]
    first_wire, retry_wire, inc_wire = [json.loads(wire(call)) for call in (first, retry, increment)]
    assert "Return amount plus 1." in json.dumps(first_wire["sheet"]["supplied_intent"])
    assert "Return amount plus 1." not in json.dumps(first_wire["sheet"]["intent_citations"])
    assert "Return amount plus 1." in json.dumps(inc_wire["sheet"]["intent_citations"])
    assert retry_wire["recheck"]["finding"]["code"] == "quote_absent"


def test_free_prose_offers_current_source_and_unassigned_module_words():
    module = "Both functions accept integers."
    current = {"name": "one", "prose": "One returns the first input."}
    other = {"name": "two", "prose": "Two raises on a negative argument."}
    original = {"prose": "\n".join((module, current["prose"], other["prose"]))}
    cited = confirmation.intent_citations(original, {"functions": [current, other]}, current)
    assert cited == {"callable": current["prose"], "module": [module + "\n"]}


@pytest.mark.parametrize("required_effect", [True, False])
def test_withdrawing_an_obligation_changes_the_compiler_action(tmp_path, required_effect):
    spec, draft, qualname = drafted("06-transfer-donor")
    original = copy.deepcopy(spec)
    effect = "Also log each order."
    if required_effect:
        original["functions"][0]["prose"] += " " + effect
    result = {"original": original, "spec": spec, "calls": [], "confirmations": [], "residuals": [], "artifacts": {}}
    reply = {"decision": "dissent", "reason": "The compiled scope lacks the effect.",
             "objection": {"kind": "omission", "intent": effect}}
    confirmed = build._confirm(tmp_path, result, draft, MODEL, _chat(reply, AGREE))
    if required_effect:
        assert confirmed is None and result["residuals"][0]["code"] == "build:build_confirm:dissent"
        assert len(result["calls"]) == 1
    else:
        assert premises.state(confirmed, qualname) == "known" and not result["residuals"]
        assert json.loads(wire(result["calls"][1]))["recheck"]["finding"]["code"] == "quote_absent"


def test_positional_dissent_accepts_the_whole_legal_parameter_frame(tmp_path):
    names = [*[f"p{i}" for i in range(16)], "extra_" + "a" * 90]
    spec = {"path": "wide.py", "doc": "Select the first input.", "functions": [
        {"name": "wide", "inputs": dict.fromkeys(names, "int"), "prose": "Return p0."},
    ]}
    draft = authoring.draft(spec, AUTHOR)["contract"]
    result = {"original": spec, "spec": spec, "calls": [], "confirmations": [], "residuals": [], "artifacts": {}}
    answer = {"decision": "dissent", "reason": "The order differs.",
              "objection": {"kind": "positional_order", "declared": names, "compiled": names}}
    assert build._confirm(tmp_path, result, draft, MODEL, _chat(answer, answer)) is None
    assert result["residuals"][-1]["code"] == "build:confirmation:unsupported_objection"
    assert [row["grounding"]["code"] for row in result["premise_reviews"]] == ["position_agrees"] * 2


@pytest.mark.parametrize("parameters", ["x, *more", "x, *, flag", "x, **options"])
def test_authored_form_does_not_supply_unframed_bindings(parameters):
    parsed = ast.parse(f"def f({parameters}): pass").body[0]
    status, args = contract.json_from_ast(parsed.args)
    assert status == "ok"
    node = {"ast_template": {"signature": {"args": args}}}
    assert not build._form_signature(node, {"inputs": {"x": "int"}})


def test_translated_project_confirmation_uses_the_view_with_its_quote_check_and_receipt(tmp_path):
    record = project_translation.translate(*_project_arguments(tmp_path))
    assert record["code"] == "project:ready", record["residuals"]
    confirmations = [call for call in record["calls"] if call["operation"] == "build_confirm"]
    assert len(confirmations) == len(record["confirmations"]) == 2
    for call, row in zip(confirmations, record["confirmations"], strict=True):
        request = json.loads(wire(call))
        sheet = request["sheet"]
        assert request["instructions"] == confirmation.PROJECT_INSTRUCTIONS
        assert sheet["review_mode"] == premises_review.MODE and sheet["glossary"] == confirmation.REVIEW_GLOSSARY
        assert sheet["restatement"].startswith(sheet["function"] + "(") and "Input scope" in sheet["restatement"]
        assert row["restatement"] not in wire(call) and row["identity"] == call["identity"]
        assert row["review"]["wire_sha256"] == hashlib.sha256(wire(call).encode()).hexdigest()
        assert row["review"]["view_sha256"] == hashlib.sha256(sheet["restatement"].encode()).hexdigest()
        assert row["review"]["restatement_sha256"] == hashlib.sha256(row["restatement"].encode()).hexdigest()
        assert confirmation.objection_sources(sheet)["restatement"] == (sheet["restatement"],)


def _project_arguments(tmp_path):
    return proposal_brief(), tmp_path, MODEL, [], _chat(proposal(), AGREE, AGREE, AGREE)


def proposal_brief():
    from tests.test_module_project import BRIEF

    return BRIEF


def test_project_quote_must_come_from_the_view_the_reviewer_received(tmp_path):
    seen = []

    def chat(_endpoint, payload, _timeout, _api):
        sheet = json.loads(payload["messages"][0]["content"]).get("sheet", {})
        seen.append(sheet)
        if not sheet:
            return json.dumps({"answer": proposal() if len(seen) == 1 else AGREE}), {}
        if sheet["function"] == "width":
            return json.dumps({"answer": AGREE}), {}
        quote = "Outside it nothing is decided"  # legacy words; absent from the view the reviewer received
        return json.dumps({"answer": {"decision": "dissent", "reason": "The scope reads as a rule.", "source": "restatement", "quote": quote}}), {}

    record = project_translation.translate(proposal_brief(), tmp_path, MODEL, [], chat)
    assert record["code"] != "project:ready"
    assert all(finding["code"] == "project:callable_quote_absent" for finding in record.get("unsupported_callable_objections", []))
    assert not record["confirmations"] or all(row["function"] != "measure" for row in record["confirmations"])

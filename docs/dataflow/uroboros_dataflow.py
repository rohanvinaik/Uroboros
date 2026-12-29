"""Uroboros core line/selection dataflow, as an Apache Hamilton module (docs/DATAFLOW.md).

This is a MODEL of the code, not the code: function name = the value produced, parameters = the values consumed.
Each node's ``source`` tag is the real producer (file:symbol, traced 2026-12-28, refreshed 2026-12-29 at HEAD 1c7d9041 / slice 4); the body is a stub
(``...``-style returns) because only the wiring is the fact. Nothing here imports Uroboros.

Validate and draw (from this directory):
    ~/miniconda3/bin/python -c "import uroboros_dataflow as m; from hamilton import driver; \
        d = driver.Builder().with_modules(m).build(); d.display_all_functions('dag', orient='LR')"

Roles (tag ``role``): input | stage | value | output.  An ``output`` is a terminal artifact written to disk.
A non-output node with no consumer would be an orphan; ``orphan_probe`` lists none by construction, and the ``pending_*``
nodes are the PENDING-INTEGRATION values (built, consumed only by tests) -- they are declared as
terminal ``pending`` nodes so the graph shows them dangling.

The two selection paths and the sigma-vs-coverage split are the point: see ``sel_*`` nodes.
"""

from hamilton.function_modifiers import tag


# ── inputs (external): the person's words and the run's options ──────────────────────────────────────────────────
# brief_text, ceiling, learning_budget are Hamilton inputs (not defined here): the DAG treats them as externals.
# repair_memory, teacher_answers: prior-round / person-supplied externals (the cross-round and cross-run edges are
# NOT DAG edges: a DAG cannot express the loop; see DATAFLOW.md section f).
# learning_budget: `line` default 0, `build` default 2 (contract.py:4333, 4353).


# ── 1. brief -> confirmed contract ───────────────────────────────────────────────────────────────────────────────
@tag(role="stage", source="uroboros/semantics/* (brief reader) via harness/build.py; harness/brief.py is NOT on this path")
def framed_brief(brief_text: str) -> dict:
    return {"prose": brief_text}


@tag(role="stage", source="harness/contract.py seat; premises.py compile_premises")
def contract_form(framed_brief: dict) -> dict:
    return {"premises": [], "intent_tests": [], "holes": []}


@tag(role="stage", source="harness/confirmation.py; premises_review.py (independent confirmation)")
def confirmed_contract(contract_form: dict) -> dict:
    return contract_form


# ── 2. the line: per open function, one play ─────────────────────────────────────────────────────────────────────
@tag(role="value", source="sigma.py:257 measure -> _converged -> _followed -> _count:190 (adds :bounded_cover when payload cover_exactness == bounded; slice 3); contract.py:3934")
def sigma_reference(confirmed_contract: dict) -> dict:
    """sigma of the function's REFERENCE (its premises), measured on teaching examples. Not a selection."""
    return {"sigma": 0, "regime": "teaching"}


@tag(role="stage", source="budget.py:497 route; contract.py:3937 (decompose vs call)")
def route_decision(sigma_reference: dict) -> str:
    return "call"


@tag(role="stage", source="learning_questions.py:plan (called contract.py:3949, learning_project.py:105)")
def selection_plan(confirmed_contract: dict, learning_budget: int, repair_memory: dict) -> dict:
    """Exact finite-family plan: per open function, up to learning_budget questions chosen by _cover."""
    return {"questions": [], "live": [], "rejected": []}


@tag(role="value", source="learning_questions.py:_next_question:221 -> receiver_specification.py:176 _cover")
def sel_cover_sigma(selection_plan: dict) -> dict:
    """THE exact min-cover: {standing exact|bounded, sigma, lower, upper, chosen_histories(=calls)}.
    Rows=calls, points=candidate-pair distinctions on the LIVE reply family. Consumed by plan -> learning.json."""
    return {"standing": "exact", "sigma": 0, "chosen_calls": []}


@tag(role="stage", source="premises.decide_records via learning_questions._ask (judge, not a person)")
def judged_choice(sel_cover_sigma: dict, confirmed_contract: dict) -> dict:
    return {"verdict": "entailed|contradicts"}


@tag(role="value", source="learning.retain; learning-memory.json")
def learning_memory(judged_choice: dict) -> dict:
    return {"rules": []}


@tag(role="stage", source="contract.py:call_payload; writer_*.py; local_calls.py")
def writer_reply(selection_plan: dict, learning_memory: dict, route_decision: str, sigma_reference: dict) -> dict:
    return {"code": ""}


@tag(role="stage", source="contract.py play -> daemon.drive -> detective.run (--json); contract._step_payloads:3612")
def converge_payload(writer_reply: dict) -> dict:
    """Detective converge --json payload per function (decision.state, survivor_report, cover_standing)."""
    return {"decision": {}, "survivor_report": []}


@tag(role="value", source="detective.py _json_file(tests/detective/certificates.json)")
def certificates(converge_payload: dict) -> dict:
    return {}


@tag(role="stage", source="junction.py; contract.py play result['junction'] (line.py:1487)")
def junction_records(converge_payload: dict) -> dict:
    """Per function: pinned records (call, mutant_id usually EMPTY), handbacks, judge verdicts."""
    return {"records": [], "handbacks": []}


@tag(role="stage", source="residual.py:102 residual (line.py:1182 _negative_survivor_entry)")
def two_sign_residual(converge_payload: dict, certificates: dict) -> dict:
    return {"standing": "complete", "survivors": []}


@tag(role="value", source="line.py:1198 negative_survivors_map")
def negative_survivors(two_sign_residual: dict) -> dict:
    return {}


@tag(role="value", source="line.py:1096 completeness (completeness_map:1140). Carries completion_state (line.py:1124, Detective's three-valued verdict from the final converge payload): REPORT-ONLY, no gate reads it. open_questions (line.py:1899) picks the questions outcome")
def completeness(junction_records: dict, converge_payload: dict) -> dict:
    return {"open_questions": 0}


# ── 3. teacher-question path (the SECOND selection) ──────────────────────────────────────────────────────────────
@tag(role="value", source="answer.py:67 coverage: max(1, #pinned records at this call). NO _cover, NO sigma")
def sel_coverage_proxy(junction_records: dict) -> dict:
    """The immediate-coverage proxy kappa-lower-bound that orders teacher questions."""
    return {"call": 1}


@tag(role="stage", source="answer.py:148 questions; sort at answer.py:169 (found.sort(key=-coverage))")
def teacher_questions(confirmed_contract: dict, junction_records: dict, negative_survivors: dict,
                      sel_coverage_proxy: dict, completeness: dict) -> dict:
    return {"questions": []}


# ── 4. outcomes ──────────────────────────────────────────────────────────────────────────────────────────────────
@tag(role="output", source="contract.py:3895 play -> RUN/round_*/learning.json (candidate-reply side of selection)")
def learning_json(selection_plan: dict, sel_cover_sigma: dict, judged_choice: dict) -> dict:
    return {}


@tag(role="output", source="line.py:1897 -> RUN/questions.json (teacher side of selection)")
def questions_json(teacher_questions: dict) -> dict:
    return teacher_questions


@tag(role="stage", source="admission.py admit (line.py:1903). Gates on certificate standing == complete (admission.py:425), NOT on completion_state; the completeness edge is the outcome switch at line.py:1899 (open_questions/fences -> questions, else admit)")
def admission_receipt(converge_payload: dict, completeness: dict, negative_survivors: dict) -> dict:
    return {"outcome": "checked"}


@tag(role="output", source="line.py:1912 -> RUN/line.json (outcome done|questions|escalated...)")
def line_json(admission_receipt: dict, questions_json: dict, learning_memory: dict, completeness: dict) -> dict:
    return {}


@tag(role="output", source="admission.py -> selected source / Git commit")
def checked_code(admission_receipt: dict) -> str:
    return ""


# ── 5. teacher answers close the loop (second turn) ──────────────────────────────────────────────────────────────
@tag(role="stage", source="answer.py:399 apply_answers / 479 answer_command (CLI `uroboros answer`)")
def revised_contract(questions_json: dict, confirmed_contract: dict, teacher_answers: dict) -> dict:
    """Re-confirmed contract, fed back into a fresh `line` run (a manual cross-run edge, not an in-process loop)."""
    return confirmed_contract


# ── 6. PENDING INTEGRATION: built, no production consumer (tests only) ───────────────────────────────────────────
@tag(role="pending", source="sigma.py:320 reading -> SigmaReading (sigma_hat, unproven), via _sigma_gate:305(cover_standing, has_count, cover_exactness); tests only (tests/test_sigma_reading.py); BUILD.md A2, intended pending (slice 3 U2)")
def pending_sigma_reading(converge_payload: dict, two_sign_residual: dict) -> dict:
    return {"sigma_hat": 0, "unproven": 0}


@tag(role="pending", source="dof.py classify (BUILD.md A3)")
def pending_dof(converge_payload: dict, two_sign_residual: dict) -> dict:
    return {}


@tag(role="pending", source="regions.py diagnose/decomposition (BUILD.md A4)")
def pending_regions(converge_payload: dict, two_sign_residual: dict) -> dict:
    return {}


@tag(role="pending", source="decisions.py:1594 flag_argv(target, mutant_id, note, root): no caller at all (not even tests) since slice 4 / Task U1 retired the model freedom path (no 'freedom' symbol remains in uroboros/). Kept deliberately; its intended consumer is slice 5's fence write-back (answer.apply_answers fences, BUILD.md B4)")
def pending_flag_argv(confirmed_contract: dict) -> list:
    return []

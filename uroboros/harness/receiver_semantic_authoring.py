"""Source-linked proposal and independent review for finite receiver semantics.

``seat(prose, signatures, model_key, *, chat=None, coverage=None)`` returns a ready
``document`` for ``receiver_semantic.prepare`` or a named refusal without a document.
Both retain the local ``calls``. The opt-in proposal still uses ``semantic_json``.
Ordinary builds pass the entire ``receiver_coverage.prepare`` result only when it
requests source-linked review, and use a structured ``semantic`` proposal on the
wire. Both compile and independently review the same frame. In the coverage
route each requested case must have a grounded,
separating public execution; a compound case asserts the returned effect, then
observes the derived following state in the SAME history. Existing histories are
protected. The context and a successful compile do not confer authority; only
independent review can confirm the new frame. No implementation is consulted.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from . import (
    contract,
    premises,
    receiver_coverage,
    receiver_semantic,
    semantic_contract,
    semantic_questions,
    semantic_synthesis,
    state_binding_authoring,
    state_contract,
    state_proposal,
)

_NS = "receiver_semantic_authoring:"
_ABSTAIN = state_proposal._object({"decision": {"enum": ["abstain"]}, "reason": state_proposal._TEXT})
_PROPOSE = {
    "anyOf": [
        state_proposal._object({
            "decision": {"enum": ["propose"]},
            "semantic_json": {"type": "string", "minLength": 1, "maxLength": 16000},
        }),
        _ABSTAIN,
    ],
}

# Constrain the wire envelopes, not the term language. The compiler and citation
# checks still own the contents of open catalogs and ordered records.
_MAP = {"type": "object", "additionalProperties": True}
_ROWS = {"type": "array", "items": _MAP}
_COVERAGE_FRAME = {
    "type": "object",
    "required": ["contract", "policy", "probes", "citations"],
    "additionalProperties": False,
    "properties": {
        "contract": state_proposal._object({
            "format": {"enum": ["semantic.contract/1"]}, "id": {"type": "string"},
            "roles": _MAP, "definitions": _MAP, "obligations": _ROWS,
        }),
        "policy": state_proposal._object({"format": {"enum": ["semantic.policy/1"]}, "sites": _ROWS}),
        "probes": _ROWS,
        "citations": state_proposal._object({"obligations": _MAP, "definitions": _MAP, "probes": _MAP, "experiments": _MAP}),
        "experiments": _ROWS,
    },
}
_COVERAGE_PROPOSE = {"anyOf": [
    state_proposal._object({"decision": {"enum": ["propose"]}, "semantic": _COVERAGE_FRAME}),
    _ABSTAIN,
]}
_INTRO = (
    "Propose a scoped relation linking the supplied receiver's public calls, state roles at\n"
    "named events, allowed effects and their observations. "
)
_GRAMMAR = """ (no duplicate keys or code fences), with contract, policy, probes, citations,
and optional experiments. Do not supply authority. Abstain if the prose does not support a
finite relation, legal observations, and grounded alternatives in this language. Do not
infer a private representation or use Python to compute predictions.

contract: {"format":"semantic.contract/1","id":NAME,"roles":{NAME:{"sort":NAME,"domain":[SCALAR,...]},...},
"definitions":{NAME:{"parameters":[ROLE,...],"body":TERM},...},"obligations":[{"id":NAME,"predicate":TERM},...]}.
Use homogeneous exact scalar domains; true is not 1. Represent state in lexical roles or
relation parameters, named for the event and phase they denote. TERM is {"literal":SCALAR},
{"ref":ROLE}, {"call":DEFINITION,"args":[TERM,...]}, {"op":OP,"args":[TERM,...]}, or
{"quantifier":"all"|"any","binder":NAME,"body":TERM} with optional "domain":ROLE.
Ops: eq (exact equality), add/sub/mul/lt/le (binary integers), and/or/implies (binary
Boolean), not (unary Boolean), if (Boolean and two compatible branches). Predicates are
Boolean. Definitions cannot recur. Obligation source fields are added from your citations.

policy: {"format":"semantic.policy/1","sites":[{"id":NAME,"operator":OP,"owner":"definition"|"obligation",
"name":NAME,"path":[STRING_OR_INDEX,...],"alternatives":[TERM,...] or "derive"},...]}.
A path selects one term inside the body or predicate (empty path selects the whole term).
Operators: substitute_reference (same nominal sort, in scope), vary_boundary (lt/le),
vary_polarity (add/remove not), vary_quantifier (all/any), replace_relation (explicit
Boolean alternatives only). Rivals are counterfactual commitments, never additional intent.

Prefer experiments for grounding public calls and role bindings together. An experiment
is {"id":NAME,"roles":[ROLE,...],"output":ROLE,"actions":[ACTION,...],"observe":ACTION_ID}
with optional literal "construct":{"args":[JSON,...],"kwargs":{NAME:JSON,...}}.
Every ACTION has id, requires (list of predecessor IDs), optional Boolean when, and either
method and args, with optional kwargs, capture, expect; or action:"set_item", handle, path,
value. Calls use declared public methods; their args/kwargs values are literal or bound ref
terms. Only set_item on a preceding captured return is supported (bounded nonempty list
of exact string or integer keys). Only a prior call may have expect:{"return":JSON} or
{"raises":NAME}. The observed public call's output is derived, not supplied by the model.
Use small legal finite domains and entailed guards; a history spans setup and observation.

probes is an ordered list (possibly empty with experiments). A probe is
{"id":NAME,"mode":"intent"|"receiver","bind":{ROLE:SCALAR,...},"output":ROLE}.
A receiver probe also has execution:{"history":{"steps":[STEP,...], optional construct},
"point":INDEX_OF_LAST_STEP}. Each STEP is a public call with literal args and optional
kwargs, capture, and prior expect; or the set_item action as above without id/requires/when.
An intent probe has no execution or expected answer. Leave unresolved permission open.

citations has exactly obligations, definitions, probes, experiments (each a map keyed by
its corresponding IDs/names, empty if none). Each obligation, definition and explicit probe
maps to a nonempty list of {"line":NUMBER,"text":EXACT_ORIGINAL_FULL_LINE}. An experiment maps
to {"actions":{ACTION_ID:[CITATION,...],...}} with "construct":[CITATION,...] when it has a
constructor. Cite what warrants each relation, argument domain, action, guard and asserted
expectation, including prior calls' literal expectations. An unrelated line is not support.
Do not add source attributes to execution steps or invent outcomes that the prose leaves open."""


class _Refusal(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def _require(condition, code, detail):
    if not condition:
        raise _Refusal(code, detail)


def _object(value, required, optional=()):
    return type(value) is dict and required <= value.keys() <= required | set(optional)


def _call(calls, model_key, operation, prompt, schema, chat):
    call = state_proposal._call(calls, model_key, operation, prompt, schema, chat)
    # Generic cassette admission can recover a value from permissive JSON. At
    # this authority boundary a duplicate decision or answer is not a verdict.
    try:
        reply = state_binding_authoring.load_json(call["records"]["records"][-1]["content"])
        exact = _object(reply, {"answer"}) and semantic_contract._wire(reply["answer"]) == semantic_contract._wire(call["value"])
    except (ValueError, KeyError, TypeError, IndexError, RecursionError) as error:
        raise _Refusal("invalid_reply", f"{operation}: {error}") from error
    _require(exact, "invalid_reply", f"{operation}: expected one exact JSON answer")
    return call


def _cite(refs, lines, location):
    _require(type(refs) is list and bool(refs), "source", f"Missing citation at {location}")
    seen = set()
    for ref in refs:
        _require(_object(ref, {"line", "text"}), "source", f"Invalid citation at {location}")
        n, text = ref["line"], ref["text"]
        _require(
            type(n) is int and 1 <= n <= len(lines) and n not in seen
            and type(text) is str and text.strip() and text == lines[n - 1],
            "source", f"Citation at {location} does not identify a unique, exact supplied line: {n!r}",
        )
        seen.add(n)
    return "\n".join(f"line {ref['line']}: {ref['text']}" for ref in refs)


def _citation_keys(citations, names, location):
    _require(type(citations) is dict and citations.keys() == set(names),
             "source", f"Expected one citation entry per item at {location}")


def _draft(proposal, lines):
    _require(_object(proposal, {"contract", "policy", "probes", "citations"}, {"experiments"}),
             "invalid_proposal", "Expected a semantic frame and citations, with no model-supplied authority")
    frame = {key: deepcopy(value) for key, value in proposal.items() if key != "citations"}
    laws, citations = frame["contract"], proposal["citations"]
    _require(_object(laws, {"format", "id", "roles", "definitions", "obligations"})
             and type(laws["obligations"]) is list and type(laws["definitions"]) is dict,
             "invalid_proposal", "Expected a semantic.contract/1 declaration")
    _require(_object(citations, {"obligations", "definitions", "probes", "experiments"}),
             "source", "Expected a complete source citation catalog")
    _require(all(_object(item, {"id", "predicate"}) and type(item["id"]) is str
                 for item in laws["obligations"]),
             "invalid_proposal", "Proposed obligations have only id and predicate")
    _citation_keys(citations["obligations"], (item["id"] for item in laws["obligations"]), "obligations")
    for item in laws["obligations"]:
        name = item["id"]
        item["source"] = _cite(citations["obligations"][name], lines, f"obligation {name}")
    _citation_keys(citations["definitions"], laws["definitions"], "definitions")
    for name, refs in citations["definitions"].items():
        _cite(refs, lines, f"definition {name}")
    return frame


def _protocol_sources(frame, citations, lines):
    # Called after prepare, which checks the catalog shapes and IDs.
    _citation_keys(citations["probes"], (p["id"] for p in frame["probes"]), "probes")
    for probe in frame["probes"]:
        name = probe["id"]
        _cite(citations["probes"][name], lines, f"probe {name}")
        _require(probe["mode"] in {"intent", "receiver"}, "unsupported_probe", name)
        if probe["mode"] == "receiver":
            execution = probe["execution"]
            history = execution["history"]
            steps = history["steps"]
            _require("construct_source" not in history and all("source" not in step for step in steps),
                     "source", f"Use only the verified citation catalog for probe {name}")
            _require(execution["point"] == len(steps) - 1 and "expect" not in steps[-1],
                     "unsupported_probe", f"Probe {name} must end at a derived return")
    experiments = frame.get("experiments", [])
    _citation_keys(citations["experiments"], (e["id"] for e in experiments), "experiments")
    for experiment in experiments:
        name = experiment["id"]
        entry = citations["experiments"][name]
        _require(_object(entry, {"actions", "construct"} if "construct" in experiment else {"actions"}),
                 "source", f"Expected citations for all actions and any constructor at {name}")
        if "construct" in entry:
            _cite(entry["construct"], lines, f"constructor of {name}")
        _citation_keys(entry["actions"], (a["id"] for a in experiment["actions"]), f"actions of {name}")
        for action, refs in entry["actions"].items():
            _cite(refs, lines, f"action {name}/{action}")


def _check_history(raw, methods, name):
    state_contract._construct(raw, methods)
    captures = set()
    for index, step in enumerate(raw["steps"]):
        if state_contract.check_handle_step(step, captures, normalized=True) is None:
            call = {"args": [], **step}
            state_contract._checked(call, {"probe": name, "step": index}, methods)


def _check_declarations(frame, probes, methods):
    # Even an action outside the observed closure may not name an undeclared
    # operation or supply a call that fails to bind. Values for actual histories
    # are the synthesizer's, not these placeholders used only to bind signatures.
    for experiment in frame.get("experiments", []):
        state_contract._construct(experiment, methods)
        for action in experiment["actions"]:
            if "method" in action:
                call = {
                    "method": action["method"],
                    "args": [term.get("literal") for term in action["args"]],
                    "kwargs": {key: term.get("literal") for key, term in action.get("kwargs", {}).items()},
                }
                state_contract._checked(call, action["id"], methods)
    for probe in probes:
        if probe["mode"] == "receiver":
            _check_history(probe["execution"]["history"], methods, probe["id"])


def _grounded(frame, compiled):
    family, probes = compiled["family"], compiled["seated"]["probes"]
    synthesis = compiled.get("synthesis")
    if synthesis is not None:
        grounded = {p["id"].rsplit(":", 1)[0] for p in synthesis["probes"]}
        _require(synthesis["code"] == "semantic_synthesis:ready"
                 and all(r["code"] == "semantic_synthesis:guard_refuted" for r in synthesis["residuals"])
                 and all(e["id"] in grounded for e in frame["experiments"]),
                 "ungrounded_graph", "Every proposed graph needs a legal grounding; unresolved guards grant none")
    _require(any(p["mode"] == "receiver" for p in probes),
             "insufficient_evidence", "No grounded public receiver observation")
    _require(family["code"] == "semantic_variants:ready" and not family["residuals"],
             "invalid_policy", "The typed policy has refused or bounded alternatives")
    _require(bool(frame["contract"]["obligations"]) and bool(family["variants"]),
             "insufficient_evidence", "Expected a source-linked obligation and a typed alternative")
    return probes


def _check_predictions(prose, signatures, probes, plan, basis, context):
    _require(plan["code"] in {"semantic_questions:ready", "semantic_questions:open"}
             and not any(r["code"] == "semantic_questions:insufficient_evidence" for r in plan["residuals"])
             and any(row["differs"] for row in plan["comparisons"]),
             "insufficient_evidence", "No adequately grounded finite contrast, or query bounds were reached")
    comparisons = {row["probe"]: row for row in plan["comparisons"]}
    histories = []
    for probe in probes:
        row = comparisons[probe["id"]]
        target = row["target"]
        if probe["mode"] == "receiver" and target is not None and len(target) == 1:
            lowered = receiver_semantic.history({"selected": {
                **probe, "expected": target[0], "basis": basis, "separates": row["separates"],
            }})
            _require(lowered["code"] == receiver_semantic.HISTORY, "public_operation", str(lowered))
            histories.append((probe, lowered["prefix"], row["separates"]))
    # Protect structured and planned histories too, not just examples readable
    # from prose. Keep a prior step's expectation as a separate judgment.
    prior = [] if context is None else [*context["public_histories"], *context["planned_histories"]]
    plain = [receiver_coverage._plain(h) for h in prior]
    checked = state_contract.derive(prose, signatures, [*plain, *(h for _, h, _ in histories)])
    acceptable = {"state_contract:ready"}
    if not histories:
        acceptable |= {"state_contract:no_evidence", "state_contract:no_cross_call_observation"}
    if checked["code"] not in acceptable:
        return checked, []
    normalized = checked["histories"][-len(histories):] if histories else []
    return None, [(probe, h, separates) for (probe, _, separates), h in zip(histories, normalized, strict=True)]


def _review_context(prose, signatures, coverage):
    request = coverage.get("review_needed") if type(coverage) is dict else None
    _require(type(request) is dict and coverage.get("code") == receiver_coverage.OPEN
             and request.get("code") == receiver_coverage.REVIEW
             and request.get("source_sha256") == state_contract._digest(prose)
             and request.get("declarations_sha256") == semantic_contract._digest(signatures)
             and type(request.get("public_histories")) is list
             and type(request.get("planned_histories")) is list,
             "coverage_basis", "Expected applicable source-linked coverage from the ordinary receiver")
    histories, planned = request["public_histories"], request["planned_histories"]
    semantics = {"code": "state_contract:ready", "histories": histories,
                 "methods": {name: {"signature": signature} for name, signature in signatures.items()}}
    derived = None if not planned else {"code": "receiver_inquiry:ready",
                                         "checks": [{"history": h} for h in planned],
                                         "semantics": {"histories": [*histories, *planned]}}
    rebuilt = receiver_coverage.prepare(prose, signatures, semantics, derived=derived)
    _require("review_needed" in rebuilt
             and semantic_contract._wire(request) == semantic_contract._wire(rebuilt["review_needed"]),
             "coverage_basis", "Coverage request no longer follows from the exact supplied basis")
    return rebuilt["review_needed"]


def _review_witnesses(context, histories, methods, frame, citations, validated):
    """Require each uncovered case to be observable and cited before calling review."""
    from ..semantics.relational_contract import _prepare

    _, language = _prepare(validated["contract"])
    linked = []
    for case in context["obligations"]:
        line = case["source"]["line"]
        witnesses = []
        for probe, history, separates in histories:
            points, conflicts = receiver_coverage._case_points(case, [history], methods)
            _require(not conflicts, "history_conflict", f"Proposal contradicts the stated return at line {line}")
            if not separates:
                continue
            if not any(language.names[probe["output"]] in term.free
                       and any(ref["line"] == line for ref in citations["obligations"][name])
                       for name, term in language.obligations):
                continue
            for point in points:
                end = point["point"]
                if end != probe["execution"]["point"]:
                    continue
                if line not in _cited_lines(frame, citations, probe, point["action"]):
                    continue
                if "following_state" in case["channels"]:
                    observer = history["steps"][end]["method"]
                    observer_lines = {s["line"] for s in case["observer_sources"][observer]}
                    if not observer_lines & _cited_lines(frame, citations, probe, end):
                        continue
                witnesses.append({"probe": probe["id"], "separates": separates,
                                  "action_point": point["action"], "terminal_point": end})
        _require(bool(witnesses), "coverage_gap",
                 f"No source-linked separating history asserting {case['channels']} together for line {line}")
        linked.append({"obligation": case["id"], "source": case["source"], "witnesses": witnesses})
    return linked


def _cited_lines(frame, citations, probe, point):
    refs = citations["probes"].get(probe["id"])
    if refs is None:
        experiment_id = probe["id"].rsplit(":", 1)[0]
        refs = citations["experiments"][experiment_id]["actions"]
        # Match the action occurrence in the checked topological closure, not
        # any other action in the graph that happens to cite this case.
        experiment = next(item for item in frame["experiments"] if item["id"] == experiment_id)
        ordered = semantic_synthesis.observed_actions(experiment)
        refs = refs[ordered[point]["id"]]
    return {ref["line"] for ref in refs}


def _compiler_code(code):
    if code == "semantic_seat:execution":
        return "public_operation"
    if code.startswith("semantic_synthesis:"):
        return "ungrounded_graph"
    return "compiler_refused"


def seat(prose, signatures, model_key, *, chat=None, coverage=None):
    """Return a checked frame only after a fresh, independently identified confirmation."""
    calls = []
    authority = {"standing": "no_confirmed_proposal"}
    evidence = {"authority": authority, "calls": calls}

    def refused(code, detail):
        return {**evidence, "outcome": "refused", "code": _NS + code, "detail": detail}

    if not isinstance(prose, str) or not prose.strip():
        return refused("no_source", "No supplied receiver requirements")
    if type(model_key) is not str or model_key not in contract.MODELS:
        return refused("unknown_model", model_key)
    if type(signatures) is not dict or not signatures:
        return refused("declarations", "Expected supplied receiver signatures")
    reviewing = False
    try:
        methods = {name: state_contract._signature(name, text) for name, text in signatures.items()}
        _require(any(not name.startswith("_") for name in methods), "declarations", "No public receiver methods")
        lines = prose.splitlines()
        context = _review_context(prose, signatures, coverage) if coverage is not None else None
        schema, form = (
            (_PROPOSE, "Return semantic_json as one strict\nJSON object") if context is None
            else (_COVERAGE_PROPOSE, "Return the frame in semantic as a JSON object, not a string")
        )
        prompt = {
            "instructions": _INTRO + form + _GRAMMAR,
            "supplied_lines": [{"line": n, "text": line} for n, line in enumerate(lines, 1)],
            "declared_methods": signatures,
        }
        if context is not None:
            prompt["instructions"] += (
                "\nAddress each requested uncovered case; do not repeat a covered case instead. "
                "Cite the case on the corresponding action and the relation predicting the output. "
                "For a compound observation, the case action has an exact prior return expectation "
                "and the following state call depends on that action, immediately after it. "
                "Use one history, not independent probes for the two outcomes. The grounded terminal "
                "outcome must separate an alternative. Protect all supplied history specifications."
            )
            prompt["coverage"] = context
        author = _call(calls, model_key, "receiver_semantic_propose", prompt, schema, chat)
        authority["author"] = author["identity"]
        answer = author["value"]
        if answer["decision"] == "abstain":
            authority["standing"] = "author_abstained"
            return refused("author_abstained", answer["reason"])
        authority["standing"] = "unconfirmed_model_proposal"
        proposal = state_binding_authoring.load_json(answer["semantic_json"]) if context is None else answer["semantic"]
        frame = _draft(proposal, lines)
        citations = proposal["citations"]
        evidence["source"] = {"sha256": hashlib.sha256(prose.encode()).hexdigest(), "citations": citations}
        # The closed frame requires an authored-kind source token even during
        # validation. The draft token is never returned as usable authority.
        compiled = receiver_semantic.prepare({**frame, "authority": {
            "kind": "authored", "source": _NS + "unconfirmed_model_proposal",
        }}, signatures)
        if compiled["code"] != receiver_semantic.READY:
            evidence["compiler"] = compiled
            return refused(_compiler_code(compiled["code"]), compiled.get("detail", compiled["code"]))
        evidence["synthesis"] = compiled.get("synthesis")
        evidence["policy_residuals"] = compiled["family"]["residuals"]
        _protocol_sources(frame, citations, lines)
        probes = _grounded(frame, compiled)
        _check_declarations(frame, probes, methods)
        seated = compiled["seated"]
        plan = semantic_questions.plan(seated, compiled["family"], None)
        evidence["grounding"] = {key: plan[key] for key in ("code", "comparisons", "residuals")}
        problem, predictions = _check_predictions(prose, signatures, probes, plan, seated["basis"], context)
        if problem is not None:
            evidence["compiler"] = problem
            return refused("history_conflict" if problem["code"] == "state_contract:conflicting_history"
                           else "history_refused", problem["detail"])
        if context is not None:
            evidence["coverage"] = {
                "basis": context["basis"],
                "witnesses": _review_witnesses(context, predictions, methods, frame, citations, seated["validated"]),
            }
        sheet = {
            "instructions": (
                "Independently check the exact frame against the original prose and declarations. "
                "Check whether each cited line actually supports its commitment, each named state role has the "
                "right event and scope, and each full history is legal and observes the stated effect. Check "
                "the exact types, binds, call order and every literal prerequisite expectation. Finite domains "
                "are witness bounds, not new requirements. Compiler predictions are consequences of the "
                "proposal, not evidence of intent. Alternatives are counterfactual; do not settle an open "
                "permission by inference from an execution. Dissent on unsupported commitments, abstain if "
                "you cannot confirm the scoped relation. Confirm only this frame, not a Python realization."
            ),
            "supplied_intent": prose,
            "declared_methods": signatures,
            "frame": frame,
            "citations": citations,
            "grounded_probes": probes,
            "counterfactuals": [
                {key: variant[key] for key in ("id", "site", "operator", "change")}
                for variant in compiled["family"]["variants"]
            ],
            "grounding": evidence["grounding"],
        }
        if context is not None:
            sheet["coverage"] = context
            sheet["coverage_witnesses"] = evidence["coverage"]["witnesses"]
            sheet["instructions"] += (
                " Independently check that each uncovered case is actually exercised, and that the same "
                "case action's returned effect and the following state are both correct on that prefix. "
                "A correct terminal projection alone does not establish the coverage obligation."
            )
        authority["sheet_sha256"] = hashlib.sha256(json.dumps(sheet, ensure_ascii=False).encode()).hexdigest()
        reviewing = True
        reviewer = _call(calls, model_key, "receiver_semantic_review", sheet, state_proposal._REVIEW, chat)
        independence = premises.independence(author["identity"], reviewer["identity"])
        review = reviewer["value"]
        authority.update(confirmer=reviewer["identity"], independence=independence, **review)
        if independence != "known":
            return refused("independence", independence)
        if review["decision"] != "confirm":
            authority["standing"] = "review_" + review["decision"]
            return refused(authority["standing"], review["reason"])
        authority["standing"] = "independent_model_confirmation"
        frame["authority"] = {
            "kind": "authored",  # Compatibility envelope; the attributed source is reviewed prose.
            "source": _NS + authority["standing"] + ":" + semantic_contract._digest(authority),
        }
        return {**evidence, "outcome": "ready", "code": _NS + "ready", "document": frame}
    except state_proposal._CallFailed as error:
        code, detail = error.args
        return refused(("review_" if reviewing else "author_") + code if code == "identity" else code, detail)
    except _Refusal as error:
        return refused(error.code, str(error))
    except state_contract._Refused as error:
        evidence["cause"] = error.code
        return refused("public_operation", str(error))
    except (ValueError, TypeError, KeyError, SyntaxError, RecursionError, OverflowError) as error:
        return refused("invalid_proposal", str(error))

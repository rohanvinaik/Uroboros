"""Try a small Python experiment on one open project declaration.

The author chooses the function body and one or two literal calls. The ordinary
inquiry renderer checks the exact declared signature and the bounded Python
observer runs each call in isolation. The receipt identifies the proposal,
author, source and observer. Only the scoped design decision consumes it.

With two selections available, a static refusal on every requested call can
open one revision of the experiment. Recheck the refusal on the same frame,
preserve its bounded diagnostic sites and exclude the rejected source
from the next decode. When the same whole-definition policy refusal holds
on its complete Python stem, also exclude its terminal space, tab and CR/LF
variants. A failure confined to particular calls excludes only
that definition/call combination. A changed experiment has its own identity
and execution. Runtime faults, compiler observations and mixed results return
to the ordinary design decision with their original standing.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from uroboros.semantics import formal

from . import authoring, detective, inquiry, inquiry_schema, writer_source


def _form(frame, *, excluded_definitions=(), terminal_trivia=(), definition=None, excluded_calls=()):
    fields = {
        "outcome": {"enum": ["experiment"]},
        "definition": (inquiry_schema.string_form(prefix=frame["prefix"], maximum=inquiry_schema.MAX_DEFINITION,
                                                  excluded=excluded_definitions, terminal_trivia=terminal_trivia)
                       if definition is None else {"enum": [definition]}),
        "calls": {"type": "array", "minItems": 1, "maxItems": 2, "items": inquiry_schema.string_form(
            prefix=frame["target"] + "(", suffix=")", multiline=False, maximum=inquiry_schema.MAX_CALL, excluded=excluded_calls,
        )},
    }
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def offer(current):
    """Use the authoring signature and the execution observer's supported frame."""
    name = current["name"]
    signature = authoring._signature(current["inputs"], current.get("returns"))
    frame = inquiry_schema.frame({"body": [{"function": name, "signature": signature}]}, name)
    if frame["status"] != "ready":
        return None
    return {"frame": frame, "form": _form(frame),
            "guidance": {
                "header": frame["header"],
                "task": "If a fact about Python affects this design decision, choose experiment before deciding. "
                        "Write the smallest function body that tests the question under this exact header. Choose one or two "
                        "literal calls to distinguish the possibilities. You will see what Python did and decide again. "
                        "Use a self-contained function. The observer accepts if, return, comparisons, and direct "
                        "raise ValueError(...). Only direct list.append, set.add and str.join are available as methods.",
            }}


def _design_selection(call):
    [raw] = call["records"]["records"]
    return {"origin": call["identity"], "selection": call["value"],
            "reply_sha256": hashlib.sha256(raw["content"].encode("utf-8")).hexdigest()}


def construction_question(request, decision):
    """Offer to express the author's post-experiment redesign in the same declaration.

    The input is the scoped question and its admitted redesign reply. Leave the
    previous experiment's retry instructions in its recorded request. Preserve
    the actual observations, including any capability refusals. The two line prefixes
    and operations below belong to the existing GSE reader for the prose choice.
    The author supplies all predicates, literals, parameter choices and results.
    """
    return {
        **{key: value for key, value in request.items() if key not in ("experiment_revision", "branch_experiment")},
        "prior_design_decision": _design_selection(decision),
        "task": "Express your conclusion for this function. Choose replace if it fits. For typed notation use "
                "behavior.kind=prose and put the lines below in behavior.text. The brief sets the obligation. "
                "Python facts apply to their calls. If an interface must change, choose redesign and name it, or abstain.",
        "typed_behavior": {
            "lines": [formal.REFUSE + "<condition that raises>", formal.RETURN + "<successful result>"],
            "syntax": "One expression per line. Guard optional. Use inputs, integers, *, -, comparisons, and/or/not.",
            "operations": "size(x), split_count(s, delim, limit), component(s, delim, index), ascii_decimal(s, digits), integer(s). "
                          "Quote delimiters. Check count before component and ASCII digits before integer. Guards short-circuit.",
        },
    }


def objection_question(basis, current, request, first, experiment):
    """Return the exact objection alongside the existing project binding and CLI contract."""
    # Translation imports the revision driver. Read its authoritative interface
    # projection here, once the modules and the previously checked basis exist.
    from . import project_translation

    proposal = basis["choice"]
    _, _, owners, cli = project_translation._declarations(proposal)
    public = proposal["public"]
    roles = {"standing": basis["standing"], "owners": owners,
             "target_role": "public_callable" if current["name"] == public["name"] else "helper",
             "public_interface": project_translation._public_interface(public, cli)}
    # The native receiver has one raw response for its one constrained answer.
    # Bind the objection to its exact bytes, including the original JSON formatting.
    objection = _design_selection(first)
    return {
        "task": "Review the stated objection for this function. The binding record identifies the callable, its owner "
                "and the command that handles process I/O. Choose reconsider if these facts resolve the objection, "
                "and explain which binding changed your decision. If execution can distinguish the possibilities, "
                "choose experiment and supply your own definition and literal calls. If the objection survives "
                "this scope check or concerns intent Python cannot settle, choose uphold and state the reason.",
        "original": request["original"], "basis": basis["identity"], "function": current, "declarations": request["declarations"],
        "scope": request["scope"], "residuals": request["residuals"], "standing": basis["standing"],
        "roles": roles, "objection": objection, "python_experiment": experiment["guidance"],
    }


def observe(offer, choice, basis, origin):
    """Record what Python did for each literal call or why the observer refused."""
    frame = offer["frame"]
    observations = []
    for call in choice["calls"]:
        rendered = inquiry_schema.render(frame, {"operation": "execute", "definition": choice["definition"], "call": call})
        row = {"call": call}
        if rendered["status"] == "rendered":
            source = rendered["source"]
            row.update(source=source, observation=inquiry._execute(source))
        else:
            row["observation"] = {"status": "refused", "code": rendered["code"]}
        observations.append(row)
    return {
        "standing": "design_experiment", "basis": basis, "function": frame["target"], "origin": origin,
        "definition": choice["definition"], "observations": observations,
        "runtime": {"implementation": sys.implementation.name, "version": sys.version, "executable": sys.executable,
                    "sandbox": detective.sandbox_state(), "policy": inquiry.POLICY,
                    "observer_sha256": hashlib.sha256(Path(inquiry.__file__).read_bytes()).hexdigest(),
                    "renderer_sha256": hashlib.sha256(Path(inquiry_schema.__file__).read_bytes()).hexdigest()},
    }


def feedback(record):
    """Keep complete observations on disk. Mark outcomes too large for the next question."""
    rows = []
    for row in record["observations"]:
        observation = row["observation"]
        encoded = json.dumps(observation, ensure_ascii=True).encode()
        if len(encoded) > 4096:
            observation = {"status": observation["status"], "detail": "Full observation exceeds the prompt budget.",
                           "bytes": len(encoded), "sha256": hashlib.sha256(encoded).hexdigest()}
        rows.append({"call": row["call"], "observation": observation})
    return {key: record[key] for key in ("standing", "basis", "function", "origin", "definition")} | {
        "observations": rows, "scope": "Each outcome applies to this definition and this call. Use the original brief for "
                                       "the intended behavior. Choose the scoped design decision now.",
    }


def _reason(code):
    if code.startswith("inquiry:syntax_not_allowed:"):
        return f"The observer cannot run the Python {code.rsplit(':', 1)[1]} construct. Omit that construct from the smaller experiment."
    if code == "inquiry:call_not_allowed":
        return "The observer accepts direct calls to supported builtins, local functions, list.append, set.add or str.join."
    if code == "inquiry:name_not_allowed:ValueError":
        return "ValueError is supported at a direct raise ValueError(...) site. Catching or inspecting the exception is outside the observer."
    return inquiry._feedback({"status": "refused", "code": code})


def _static_diagnostic(frame, record, row, provenance):
    """Freshly reproduce one refusal without running any code."""
    observation = row["observation"]
    if observation["status"] != "refused":
        return None
    call = row["call"]
    value = {"operation": "execute", "definition": record["definition"], "call": call, "claim": "", "revision_of": None}
    rendered = inquiry_schema.render(frame, value)
    if rendered["status"] == "refused":
        checked = inquiry_schema.constraint(frame, value, record["basis"], inquiry._digest(record["runtime"]), provenance)
        if checked.get("observation") != observation:
            return None
        return {"call": call, "code": observation["code"], "reason": checked["reason"], "stage": "request"}
    source = rendered["source"]
    if source != row.get("source") or inquiry._static_refusal("execute", source) != observation:
        return None
    diagnostics = inquiry.execution_diagnostics(source)
    return {"call": call, "code": observation["code"], "reason": _reason(observation["code"]), "stage": "observer",
            "policy": diagnostics, "rules": {site["code"]: _reason(site["code"]) for site in diagnostics["diagnostics"]}}


def _body_refusal(frame, definition):
    neutral = inquiry_schema.render(frame, {"operation": "execute", "definition": definition, "call": frame["target"] + "()"})
    if neutral["status"] == "refused":
        return {"status": "refused", "code": neutral["code"]}
    return inquiry._static_refusal("execute", neutral["source"])


def _terminal_form(frame, definition, refusal, diagnostics):
    if not all(row["stage"] == "observer" and row["code"] == refusal["code"] for row in diagnostics):
        return None
    stem = writer_source._terminal_stem(definition)
    if stem is None or (stem != definition and _body_refusal(frame, stem) != refusal):
        return None
    try:
        form = _form(frame, terminal_trivia=(stem,))
    except ValueError:
        return None
    if len(json.dumps(form, ensure_ascii=False, separators=(",", ":")).encode()) <= inquiry_schema.MAX_SCHEMA_BYTES:
        return form
    return None


def retry(experiment, record, provenance):
    """Offer one narrower experiment only when every call was refused before execution.

    Recheck a definition against the same frame with the shortest ordinary call.
    That synthetic source is inspected statically, never executed or supplied
    as a model-chosen question. If it passes, exclude only the failing calls in
    combination with this exact definition. Other definitions retain all calls.
    """
    frame = experiment["frame"]
    diagnostics = [_static_diagnostic(frame, record, row, provenance) for row in record["observations"]]
    if not diagnostics or any(item is None for item in diagnostics):
        return None
    policies, rules = [], {}
    for row in diagnostics:
        rules[row["code"]] = row.pop("reason")
        rules.update(row.pop("rules", {}))
        if "policy" in row:
            policy = row.pop("policy")
            row["source_sha256"] = policy.pop("source_sha256")
            if policy not in policies:
                policies.append(policy)
            row["policy_index"] = policies.index(policy)
    definition = record["definition"]
    body_refusal = _body_refusal(frame, definition)
    calls = [row["call"] for row in record["observations"]]
    context = {
        "origin": record["origin"], "definition_sha256": hashlib.sha256(definition.encode()).hexdigest(),
        "diagnostics": diagnostics, "policies": policies, "rules": rules,
        "exclusion": "definition" if body_refusal else "definition_and_calls", "definition_refusal": body_refusal,
        "task": "Python did not execute the previous experiment. Use the listed diagnostics to choose a smaller "
                "self-contained discriminating example on the same declaration. Choose inputs that isolate your "
                "question. You may also make an ordinary design decision now. One experiment remains.",
    }
    try:
        forms = [_form(frame, excluded_definitions=[definition])]
        if body_refusal is None:
            forms.append(_form(frame, definition=definition, excluded_calls=calls))
        else:
            terminal = _terminal_form(frame, definition, body_refusal, diagnostics)
            if terminal is not None:
                forms = [terminal]
                context["terminal_trivia"] = "ascii_space_tab_cr_lf"
    except ValueError as error:
        context.update(exclusion="unavailable", residual=str(error), task="The exact exclusion does not fit the reply grammar. Choose the scoped design decision.")
        forms = []
    return {"forms": forms, "context": context}

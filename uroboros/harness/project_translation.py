"""Review one proposed project translation against the original prose brief.

translate(brief, directory, model_key, previous, chat) returns the recorded
proposal, local judgments, exact semantic residuals and finalized unit if any.
Helpers may have new names and contracts. Independent review binds the entire
translation, including the CLI and the relationships between helpers, to the
original brief on every attempt. The ordinary compiler and authoring gate then
check each function. No acceptance cases or reference implementation enter a
request. This first project interface supports a flat unary string command.
The project controller can offer a model-selected Python experiment during
scoped repair. A second selection can revise an experiment refused before
execution. Direct decision replays default to their original, zero budget.

The decode form declares one public callable with its name, parameter,
implementation module and prose, an independent command module and error
convention, and zero to seven other helpers. The composed proposal additionally
declares each helper's result type and chooses a typed expression, a guarded
result, delegation or verbatim prose for each function. In a draft expression
tree each call supplies its positional operands. Typed expressions must reread as their exact GSE predicate
before review. The public parameter is always str. The command exports and calls
the public declaration by its own name.
The reviewer receives these concrete bindings and the command's observable
behavior before judging the entire translation. A dissent is preserved for the
next attempt. Only declared, semantically read helper calls form graph edges.

The semantic interface reader supplies the original source span of an explicit
positive public declaration. Its function name, string parameter, result type
and public module become singleton choices in the proposal's decoding form.
Unresolved prose leaves each field open in the bounded proposal. Conflicting
declarations stop the translation before any model call. Every proposed
interface selects exactly one result type (int or str), which both the reviewer
and the downstream command declaration receive. Reading an interface grants no
confirmation of the proposed behavior.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from uroboros.semantics.interface import read_interface
from uroboros.semantics.read import project_source

from . import (
    authoring,
    build,
    contract,
    local_calls,
    module_layout,
    premises,
    project_behavior,
    project_behavior_repair,
    project_formula,
    project_organization,
    project_partition,
    project_public,
    project_review,
    repair,
    semantic_continuation,
)


def _object(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


NAME = {"type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_]{0,63}$"}
TEXT = {"type": "string", "minLength": 1, "maxLength": 2000}
ARG = _object({"name": NAME, "type": {"enum": list(contract.PREMISE_TYPES)}})
RESULT = {"enum": ["int", "str"]}
HELPER = _object({"name": NAME, "implementation_module": NAME, "inputs": {"type": "array", "items": ARG, "minItems": 1, "maxItems": 8}, "prose": TEXT})


def source_scope(brief, reading=None):
    """Derive the represented project constraints and retain the exact source gaps."""
    reading = read_interface(brief) if reading is None else reading
    source = project_source(brief, reading)
    scalar, owners, requires, forbids, no_imports, conflicts = {}, {}, [], [], set(), []
    for fact in source["facts"]:
        field, value = fact["field"], fact["value"]
        if field == "owner":
            function, module = value
            if owners.setdefault(function, module) != module:
                conflicts.append(fact)
        elif field in {"requires_edge", "forbids_edge"}:
            edges = requires if field == "requires_edge" else forbids
            if value not in edges:
                edges.append(value)
        elif field == "forbids_project_imports":
            no_imports.add(value)
        elif scalar.setdefault(field, value) != value:
            conflicts.append(fact)
    if reading["status"] == "identified" and scalar.get("command", reading["module"]) != reading["module"]:
        conflicts.extend(fact for fact in source["facts"] if fact["field"] == "command")
    if any(edge in forbids or edge[0] in no_imports for edge in requires):
        conflicts.extend(fact for fact in source["facts"] if fact["field"].endswith("_edge"))
    organization = {
        **({"module_count": scalar["module_count"]} if "module_count" in scalar else {}),
        **({"owners": owners} if owners else {}),
        **({"requires_edges": requires} if requires else {}),
        **({"forbids_edges": forbids} if forbids else {}),
    }
    if organization and not conflicts:
        try:
            organization = project_organization.validate(organization)
        except ValueError:
            conflicts.extend(fact for fact in source["facts"] if fact["field"] not in {"error_text", "error_exit"})
    return {**source, "scalars": scalar, "organization": organization,
            "forbids_project_imports": sorted(no_imports), "conflicts": conflicts}


def check_source_scope(source, layout, cli, edges=None):
    """Enforce the stated facts on actual declarations and concrete import edges."""
    def finding(code, **detail):
        return {"code": code, **detail, "source_facts": source["facts"]}

    for field in ("command", "error_text", "error_exit"):
        expected = source["scalars"].get(field)
        actual = cli["module" if field == "command" else field]
        if expected is not None and expected != actual:
            return finding("project:source_cli_conflict", field=field, required=expected, observed=actual)
    org = source["organization"]
    if issue := project_organization.check_layout(org, layout, cli):
        return {**issue, "source_facts": source["facts"]}
    if edges is not None:
        if issue := project_organization.check_edges(org, edges):
            return {**issue, "source_facts": source["facts"]}
        for module in source["forbids_project_imports"]:
            if imported := edges.get(module):
                return finding("project:source_forbidden_import", module=module, imports=imported)
    return None


def proposal_form(reading, source=None):
    """Build the constrained wire form from settled interface fields; validate their representability."""
    domains = {"name": NAME, "parameter": NAME, "return_type": RESULT, "module": NAME}
    if reading["status"] == "identified":
        if not all(local_calls.matches(reading[field], domain) for field, domain in domains.items()):
            raise ValueError("project:interface_unrepresentable")
        domains = {field: {"enum": [reading[field]]} for field in domains}
    elif reading["status"] == "conflict":
        raise ValueError("project:interface_conflict")
    elif reading["status"] == "unresolved":
        if reading["reason"] in {"unsupported_signature", "unsupported_module", "missing_brief"}:
            raise ValueError("project:interface_" + reading["reason"])
    else:
        raise ValueError("project:interface_reading_invalid")
    source = source or {"organization": {}, "scalars": {}}
    owner = source["organization"].get("owners", {}).get(reading.get("name"))
    scalar = source["scalars"]
    public_fields = {"name": domains["name"], "parameter": domains["parameter"], "return_type": domains["return_type"],
                     "implementation_module": {"enum": [owner]} if owner is not None else NAME}
    public = _object({**public_fields, "prose": TEXT})
    command = _object({
        "module": {"enum": [scalar["command"]]} if "command" in scalar else domains["module"],
        "error_text": {"enum": [scalar["error_text"]]} if "error_text" in scalar else TEXT,
        "error_exit": {"enum": [scalar["error_exit"]]} if "error_exit" in scalar else
        {"type": "integer", "minimum": 1, "maximum": 125},
    })
    behavior = project_behavior.schema(full_draft=True)
    composed_public = _object({**public_fields, "behavior": behavior})
    composed_helper = _object({"name": NAME, "implementation_module": NAME, "inputs": HELPER["properties"]["inputs"],
                               "return_type": RESULT, "behavior": behavior})
    return {"anyOf": [
        _object({"outcome": {"enum": ["proposed"]}, "public": public, "command": command,
                 "helpers": {"type": "array", "items": HELPER, "maxItems": 7}}),
        _object({"outcome": {"enum": ["abstain"]}, "reason": TEXT}),
        _object({"outcome": {"enum": ["composed"]}, "public": composed_public, "command": command,
                 "helpers": {"type": "array", "items": composed_helper, "maxItems": 7}}),
    ]}


def _declarations(choice):
    public = choice["public"]
    rows = [{**public, "inputs": [{"name": public["parameter"], "type": "str"}]}, *choice["helpers"]]
    names = {row["name"] for row in rows}
    functions, layout = [], {}
    cli = {**choice["command"], "function": public["name"], "return_type": public["return_type"]}
    for row in rows:
        inputs = {arg["name"]: arg["type"] for arg in row["inputs"]}
        if len(inputs) != len(row["inputs"]) or row["name"] in layout:
            return {"outcome": "refused", "code": "project:duplicate_binding", "detail": row["name"]}, [], {}, cli
        function = {"name": row["name"], "inputs": inputs}
        if "prose" in row:
            function["prose"] = row["prose"]
        if "return_type" in row:
            function["returns"] = row["return_type"]
        functions.append(function)
        layout[row["name"]] = row["implementation_module"]
    checked = module_layout.check_bindings(layout, cli)
    if checked["outcome"] == "ready":
        for row in functions:
            for parameter in row["inputs"]:
                if not module_layout._name(parameter):
                    return {"outcome": "refused", "code": "layout:parameter_name", "detail": parameter}, functions, layout, cli
                if parameter in names:
                    return {"outcome": "refused", "code": "layout:shadowed_function", "detail": parameter}, functions, layout, cli
    return checked, functions, layout, cli


def _render_behaviors(choice, functions):
    """Compile the composed proposal in its validated declaration scope."""
    declarations = {function["name"]: function for function in functions}
    behaviors = {row["name"]: row["behavior"] for row in [choice["public"], *choice["helpers"]]}
    traces, residuals = {}, []
    for name, behavior in behaviors.items():
        compiled = project_behavior.compile_behavior(behavior, function=name, functions=declarations)
        traces[name] = compiled["trace"]
        if compiled["outcome"] == "rendered":
            declarations[name]["prose"] = compiled["prose"]
        else:
            residuals.extend(compiled["residuals"])
    return traces, residuals


def _public_interface(public, cli):
    name, parameter, module = public["name"], public["parameter"], cli["module"]
    return {
        "import": f"from {module} import {name}", "implementation": f"{public['implementation_module']}.{name}",
        "python_call": f"{name}({parameter})", "parameter_type": "str", "return_type": public["return_type"],
        "command": ["python", "-m", module, f"<{parameter}>"], "positional_arguments": 1,
        "on_return": {"stdout": "the returned integer in decimal" if public["return_type"] == "int" else "the returned text", "stdout_suffix": "\n",
                      "stderr": "", "exit": 0},
        "on_invalid_arity_or_ValueError": {"stdout": "", "stderr": cli["error_text"] + "\n", "exit": cli["error_exit"]},
        "direct_python_exception": "A ValueError raised by the implementation propagates to the Python caller.",
    }


def _rendered_frame(functions, traces):
    calls = {name: list(dict.fromkeys(step["name"] for step in trace.get("lowered_steps", trace["proposal"].get("steps", []))
                                      if step["kind"] == "call"))
             for name, trace in traces.items() if trace["proposal"]["kind"] in {"expression", "tree"}}
    calls.update({name: [trace["proposal"]["helper"]] for name, trace in traces.items()
                  if trace["proposal"]["kind"] == "delegate"})
    return {"rendered_functions": functions, "expression_helper_calls": calls}


def _review_prompt(brief, reading, choice, public_interface, partition, rendered, organization=None, public_authority=None):
    return {
        "task": "Independently compare this proposal and its rendered public interface with the entire original brief. Check behavior, exceptions, input alphabet, boundaries, public interfaces and effects. Confirm only if the assembled design covers the brief. On dissent, give one concrete Python call, command argv, or public import. State what the brief requires there, what the proposal permits, and the missing case if relevant.",
        "original": brief, "interface_reading": reading, "source_reading": source_scope(brief, reading),
        "proposal": choice, "public_interface": public_interface,
        **({"partition_revision": partition} if partition is not None else {}), **rendered,
        **({"public_authority": public_authority} if public_authority is not None else {}),
        **({"organization": organization,
            "organization_note": "Module count, owners, and dependency edges are binding. Only the guidance field is advisory."}
           if organization is not None else {}),
    }


def _reviewed_composition(translation, choice, proposal, inherited):
    """Reconstruct what the previous reviewer actually approved before reusing its typed frame."""
    brief = translation["original"]["prose"]
    calls = translation["calls"]
    first = next(i for i, call in enumerate(calls) if call["operation"] == "project_translation_review")
    origin = project_review.recorded_prompt(proposal)
    if (origin is None or repair.candidate_key(proposal["value"]) != repair.candidate_key(translation["proposal"])
            or (proposal["operation"] == "project_translation" and origin.get("brief") != brief)):
        return None
    contributors = calls[:first]
    if any(project_review.recorded_prompt(call) is None for call in contributors if call is not proposal):
        return None
    authors = [call["identity"] for call in contributors] + inherited.get("prior_authors", [])
    reading = read_interface(brief)
    bindings, functions, layout, cli = _declarations(choice)
    if (reading != translation["interface_reading"] or bindings["outcome"] != "ready"
            or layout != translation["layout"] or cli != translation["cli"]):
        return None
    traces, findings = _render_behaviors(choice, functions)
    if findings or traces != translation["behavior_traces"] or translation["spec"] != {"path": "project_unit.py", "doc": brief, "functions": functions}:
        return None
    partition = translation.get("partition_revision") if any(c["operation"] == "project_partition_selection" for c in contributors) else None
    prompt = _review_prompt(brief, reading, choice, _public_interface(choice["public"], cli), partition,
                            _rendered_frame(functions, traces), translation.get("organization"), translation.get("review_public_authority"))
    source = prompt["source_reading"]
    if "source_reading" in translation:
        if repair.candidate_key(translation["source_reading"]) != repair.candidate_key(source):
            return None
        if (proposal["operation"] == "project_translation"
                and repair.candidate_key(origin.get("source_reading")) != repair.candidate_key(source)):
            return None
    else:
        # Old review calls have a distinct, byte-checkable prompt shape. A
        # legacy approval establishes only that proposal's reviewed roles.
        # Present-day source facts and choices require a current review.
        if "source_reading" in origin or source["facts"] or source["choices"]:
            return None
        del prompt["source_reading"]
    review = project_review.replay_confirmation(calls[first:], prompt, authors, translation.get("unsupported_objections", []))
    if review is None:
        return None
    basis = {"choice": choice, "proposer": proposal["identity"], "reviewer": review["identity"]}
    return {**basis, "reviewed_composition": project_behavior_repair.composition_key(brief, basis), **inherited}


def _moved_predecessor(translation):
    record = translation.get("partition_revision")
    warrant = translation.get("partition_constraint")
    if not isinstance(record, dict) or not isinstance(warrant, dict) or "basis" not in warrant:
        return None
    scoped = "choice" in record
    raw = record["choice"] if scoped else record
    if not isinstance(raw, dict) or raw.get("outcome") != "move_owners":
        return None
    operation = "project_partition_selection" if scoped else "project_translation"
    proposal = next((call for call in translation["calls"] if call.get("operation") == operation
                     and call.get("outcome") == "admitted" and call.get("value") == raw), None)
    if proposal is None:
        return None
    prior = {"code": "layout:module_count", "layout": warrant["layout"], "cli": warrant["cli"],
             "identity": warrant["proposal"], "partition_basis": warrant["basis"]}
    brief = translation["original"]["prose"]
    checked = project_partition.constraint([prior], brief=brief, form=proposal_form(read_interface(brief), source_scope(brief)),
                                           declarations=_declarations)
    if "basis" not in (checked or {}):
        return None
    author = checked["basis"]["author"]
    if premises.independence(author, proposal["identity"]) != "known":
        return None
    if scoped:
        public_check = {key: value for key, value in warrant.items() if key != "basis"}
        if record != {"choice": raw, "check": public_check, "prior_author": author, "author": proposal["identity"]}:
            return None
    else:
        if raw.get("basis") != checked["proposal"]:
            return None
        raw = {key: value for key, value in raw.items() if key != "basis"}
    return proposal, project_partition.resolve(raw, checked), [author]


def behavior_basis(translation, *, recorded_calls=None):
    """Extract a measured semantic refusal eligible for a scoped revision."""
    if translation.get("stage") != "draft" or translation.get("code") != "project:semantic_residual":
        return None
    calls = translation.get("calls", [])
    proposal = next((call for call in calls if call.get("operation") == "project_translation" and call.get("outcome") == "admitted"), None)
    review = next((call for call in calls if call.get("operation") == "project_translation_review"
                   and call.get("outcome") == "admitted" and (call.get("value") or {}).get("decision") == "confirm"), None)
    saved = translation.get("partition_revision") or {}
    raw_move = saved.get("choice", saved) if isinstance(saved, dict) else None
    if not isinstance(raw_move, dict):
        return None
    move = raw_move.get("outcome") == "move_owners"
    inherited = {}
    if move:
        try:
            predecessor = _moved_predecessor(translation)
        except (KeyError, TypeError, ValueError):
            return None
        if predecessor is None:
            return None
        proposal, choice, authors = predecessor
        inherited = {"prior_authors": authors}
    elif proposal is not None:
        raw = proposal["value"]
        choice = project_partition.resolve(raw) if translation.get("partition_constraint") else raw
    else:
        return None
    if choice.get("outcome") == "composed":
        if any(call.get("operation") == "project_translation_review" for call in calls):
            if recorded_calls is not None and review is not None:
                try:
                    if repair.candidate_key(recorded_calls) == repair.candidate_key(calls):
                        return _reviewed_composition(translation, choice, proposal, inherited)
                except (AttributeError, IndexError, KeyError, TypeError, ValueError):
                    return None
            return None
        return {"choice": choice, "proposer": proposal["identity"], "reviewer": None, **inherited}
    if review is None or choice.get("outcome") != "proposed" or premises.independence(proposal["identity"], review["identity"]) != "known":
        return None
    try:
        prompt = json.loads(review["request"]["payload"]["messages"][0]["content"])
        if prompt["proposal"] != choice or prompt["original"] != translation["original"]["prose"]:
            return None
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if any(premises.independence(author, review["identity"]) != "known" for author in inherited.get("prior_authors", [])):
        return None
    return {"choice": choice, "proposer": proposal["identity"], "reviewer": review["identity"], **inherited}


def _revision_basis(brief, previous, form):
    current = previous[-1].get("behavior_basis") if previous else None
    if not isinstance(current, dict) or "prior_authors" not in current:
        return project_behavior_repair.prepare(brief, previous, form, _declarations, _render_behaviors)
    inherited = current["prior_authors"]
    if not isinstance(inherited, list) or len(inherited) != 1:
        return None
    standard = {key: value for key, value in current.items() if key != "prior_authors"}
    last = {**previous[-1], "behavior_basis": standard}
    prepared = project_behavior_repair.prepare(brief, [*previous[:-1], last], form, _declarations, _render_behaviors)
    if prepared is None or any(premises.independence(inherited[0], other) != "known" for other in prepared["prior_identities"]):
        return None
    return {**prepared, "prior_identities": [*prepared["prior_identities"], *inherited]}


def _checked_stop(result, code, detail=None, residuals=None):
    result.update(stage="checked_revision", code=code,
                  residuals=residuals or [{"code": code, "detail": detail}])
    return {"outcome": "stopped"}

def _joint_revision(directory, result, model_key, brief, transition, chat, guide):
    """Ask for a keep or replacement per jointly changed helper; the evidence has not attributed cause."""
    choice, targets, question = copy.deepcopy(transition["proposal"]), list(transition["targets"]), transition["question"]
    bindings, functions, _, _ = _declarations(choice)
    declared = {row["name"]: row for row in functions}
    slots = {row["name"]: row for row in choice["helpers"] if row["name"] in targets}
    if (bindings["outcome"] != "ready" or not 2 <= len(targets) <= 3 or sorted(slots) != sorted(targets)
            or any("behavior" not in slots[name] or "returns" not in declared.get(name, {}) for name in targets)):
        return _checked_stop(result, "project:checked_revision_unavailable", ", ".join(targets))
    fixed = copy.deepcopy(choice)
    for row in fixed["helpers"]:
        if row["name"] in slots:
            row.pop("behavior")
    request = {
        "task": "A checked comparison with the confirmed parent measured a public contradiction at the stated input. Several helpers changed together and the evidence has not attributed the cause to any of them. For each listed helper reply keep or replace; helpers you keep stay unchanged. Every other declaration is fixed. Reply redesign when the fixed declarations cannot express the obligation, or abstain.",
        "brief": brief, "declaration": fixed, "targets": targets,
        "checked_point": {key: value for key, value in question.items()
                          if key not in {"parent", "candidate", "proposal", "author"}},
        "behavior": guide, "typed_behavior": project_formula.typed_prose(),
    }
    forms = {name: project_behavior_repair._form(declared[name], declared, unconfirmed=False) for name in targets}
    keep = _object({"outcome": {"enum": ["keep"]}})
    form = {"anyOf": [
        _object({"outcome": {"enum": ["replace"]},
                 "replacements": _object({name: {"anyOf": [keep, forms[name]["anyOf"][0]]} for name in targets})}),
        forms[targets[0]]["anyOf"][1]]}
    if "public_authority" in result:
        request["public_authority"] = project_public.scoped(result["public_authority"], request.get("target", request.get("targets")))
    call = build._ask(directory, result, model_key, "project_checked_design_revision", request, form, chat)
    if call is None:
        return _checked_stop(result, result["residuals"][-1]["code"], residuals=result["residuals"])
    reply = call["value"]
    result["checked_design_revision"] = {"question": question, "selection": reply, "source": question["proposal"]}
    if reply["outcome"] == "abstain":
        return _checked_stop(result, "project:checked_revision_abstained", reply["reason"])
    if reply["outcome"] == "redesign":
        return {"outcome": "redesign", "reason": reply["reason"], "identity": call["identity"]}
    chosen = {name: row for name, row in reply["replacements"].items() if row["outcome"] == "replace"}
    if not chosen:
        return _checked_stop(result, "project:checked_revision_all_keep", ", ".join(targets))
    for name, row in chosen.items():
        _, prose, _, findings = project_behavior_repair._render_replacement(name, row, declared)
        if prose is None or findings:
            return _checked_stop(result, "project:checked_revision_unrenderable", name, findings)
    for name, row in chosen.items():
        slots[name]["behavior"] = copy.deepcopy(row["behavior"])
    return {"outcome": "replaced", "choice": choice, "identity": call["identity"]}

def _checked_revision(directory, result, model_key, brief, transition, chat, guide):
    """Ask for one replacement body for the checked helper; every other declaration stays as proposed."""
    if "targets" in transition:
        return _joint_revision(directory, result, model_key, brief, transition, chat, guide)
    choice, target, question = copy.deepcopy(transition["proposal"]), transition["target"], transition["question"]
    bindings, functions, _, _ = _declarations(choice)
    declared = {row["name"]: row for row in functions}
    slot = next((row for row in choice["helpers"] if row["name"] == target), None)
    if (bindings["outcome"] != "ready" or slot is None or "behavior" not in slot
            or "returns" not in declared[target]):
        return _checked_stop(result, "project:checked_revision_unavailable", target)
    fixed = copy.deepcopy(choice)
    next(row for row in fixed["helpers"] if row["name"] == target).pop("behavior")
    request = {
        "task": "A checked comparison with the confirmed parent ruled out the current construction of one helper at the stated input. Replace only that helper's body so the checked point agrees with the parent. Every other declaration is fixed. Reply replace, redesign when the fixed declaration cannot express the obligation, or abstain.",
        "brief": brief, "declaration": fixed, "target": target,
        "prior_behavior": slot["behavior"],
        "checked_point": {key: value for key, value in question.items()
                          if key not in {"parent", "candidate", "proposal", "author"}},
        "behavior": guide, "typed_behavior": project_formula.typed_prose(),
    }
    form = project_behavior_repair._form(declared[target], declared, unconfirmed=False)
    if "public_authority" in result:
        request["public_authority"] = project_public.scoped(result["public_authority"], request.get("target", request.get("targets")))
    call = build._ask(directory, result, model_key, "project_checked_design_revision", request, form, chat)
    if call is None:
        return _checked_stop(result, result["residuals"][-1]["code"], residuals=result["residuals"])
    reply = call["value"]
    result["checked_design_revision"] = {"question": question, "selection": reply, "source": question["proposal"]}
    if reply["outcome"] == "abstain":
        return _checked_stop(result, "project:checked_revision_abstained", reply["reason"])
    if reply["outcome"] == "redesign":
        return {"outcome": "redesign", "reason": reply["reason"], "identity": call["identity"]}
    _, prose, _, findings = project_behavior_repair._render_replacement(target, reply, declared)
    if prose is None or findings:
        return _checked_stop(result, "project:checked_revision_unrenderable", target, findings)
    slot["behavior"] = copy.deepcopy(reply["behavior"])
    return {"outcome": "replaced", "choice": choice, "identity": call["identity"]}

def translate(brief: str, directory: Path, model_key: str, previous: list, chat=None, *, taste=False,
              learning_feedback=None, design_inquiry_budget=0, reconsider_objection=False,
              checked_transition=None, organization=None, semantic_frame=None) -> dict:
    reading = read_interface(brief)
    source = source_scope(brief, reading)
    result = {"stage": "proposal", "original": {"prose": brief}, "interface_reading": reading, "calls": [], "artifacts": {},
              "source_reading": source, "confirmations": [], "residuals": [], "code": "project:proposal_unavailable"}
    if organization is not None:
        result["organization"] = organization
    if source["conflicts"]:
        code = "project:source_conflict"
        result.update(stage="interface", code=code, residuals=[{"code": code, "facts": source["conflicts"]}])
        return result
    intent = semantic_continuation.project_intent(source)
    if intent is not None:
        result.update(stage="interface", code=intent["code"], residuals=[intent], semantic_intent=intent)
        build._write(directory, "source_intent", intent, result)
        return result
    try:
        form = proposal_form(reading, source)
    except ValueError as error:
        result.update(stage="interface", code=str(error), residuals=[{"code": str(error), "detail": reading}])
        return result
    if semantic_frame is not None:
        prepared = project_public.declared(semantic_frame, reading)
        result["public_authority"] = project_public.projection(semantic_frame, prepared)
    revision_basis = _revision_basis(brief, previous, form)
    partition = project_partition.constraint(previous, brief=brief, form=form, declarations=_declarations)
    if partition:
        result["partition_constraint"] = partition
        form = project_partition.wire_form(form)
    request = {
        "task": "Design the project from the original brief. Choose composed behavior when the available typed operations express its exact obligations. Specify each function's result, refusals, boundaries and calls. Use prose where the typed operations cannot state an obligation. Do not write Python bodies.",
        "brief": brief, "interface_reading": reading, "source_reading": source,
        "interface": "Declare the exported callable once in public, with its one string parameter and the module that implements it. command.module is the public import and the python -m name. Use the module named by the original brief for that interface. The command exports the same callable, invokes it with one string, and handles printing and process exits. Make the two or three flat modules reachable from the command. A separate public implementation module works with no helpers. If a function lives in a separate helper module, its caller must actually call it with declared arguments. Invalid arity or ValueError writes error_text and a newline to stderr with error_exit. Abstain if the brief is incompatible.",
        "reader": "Use simple sentences, for example 'Return x plus 7.' or 'Return scale(x) times n.' Parameter names must match the declarations. Preserve every obligation even where the semantic reader may have to abstain.",
        "typed_behavior": project_formula.typed_prose(),
        "behavior": {
            "form": "Choose outcome composed and give each function behavior. Each helper declares ordered inputs with exact names and types and a return_type of int or str. For a result use tree or expression. Use guarded for a refused region and a result, delegate to propagate a unary helper's ValueError and result unchanged, or prose with text for other behavior. The proposed outcome accepts prose fields directly.",
            "tree": "For a helper call choose tree with root kind call. Give its name and an arguments array in its declared order. Each argument names an input using kind parameter or supplies a literal using kind integer. For multiplication or subtraction the root holds left and right operands. A length operand supplies its input in parameter.",
            "steps": "List postfix operations. Push operands before their operation, with the left operand first. parameter uses the declared input name, integer uses a literal value, length consumes a string or collection, and multiply and subtract consume integers. A call names a declared helper, consumes its positional arguments in declaration order and pushes its result. Ordinary helper calls can appear in an expression; guarded parsing requires operations on the declared inputs. Leave exactly one result.",
            "guarded": "condition is a separate postfix program that leaves one boolean. True raises ValueError. False evaluates steps. compare takes two integers and an operator (==, !=, <, <=, >, >=). and and or test their left operand first and short-circuit. not takes one boolean.",
            "parsing": "split_count consumes text with a literal delimiter and a positive limit. Its count saturates at limit plus one. Comparing it to that limit tests exact arity. component takes text with a literal delimiter and zero-based index. Establish enough components before extracting one. ascii_decimal takes text and max_digits and tests for one through that many ASCII digits, including leading zeroes. Establish that predicate on the same text before to_integer. Delimiters are 1 to 8 characters, limits 1 to 16, indices 0 to 15, and max_digits 1 to 128.",
            "delegate": "Name the helper and the caller parameter and set exception to ValueError. The helper must have the same input type and a declared ValueError refusal. Delegation returns the helper's result and propagates the same exception for the same input.",
        },
        "previous_attempts": [{key: value for key, value in attempt.items()
                               if key not in {"behavior_basis", "partition_basis", "partition_memory", "partition_resolution"}}
                              for attempt in previous],
    }
    if semantic_frame is not None:
        request["public_authority"] = result["public_authority"]
    revision = project_public.revision(previous)
    if revision is not None:
        request["checked_public_revision"] = revision
    if partition:
        request["required_layout_revision"] = _layout_revision(partition)
    if organization is not None:
        request["organization"] = organization
        if organization.get("guidance"):
            request["organization_note"] = "Module count, owners, and dependency edges are binding. Only the guidance field is advisory."
    if learning_feedback:
        request["retained_project_distinctions"] = learning_feedback
    if taste:
        request["design_guidance"] = (
            "Keep printing and process exit at the command boundary. Give each helper a responsibility "
            "that can be checked through its inputs and result. Inspect shared state and the number "
            "of interfaces a change would affect. These are design preferences."
        )
    partition_author = None
    revision = None
    if revision_basis is not None:
        revision = project_behavior_repair.revise(brief, revision_basis, directory, result, model_key, chat,
                                                  request["behavior"], learning_feedback=learning_feedback,
                                                  design_inquiry_budget=design_inquiry_budget,
                                                  reconsider_objection=reconsider_objection)
        if revision["outcome"] not in ("redesign", "replaced"):
            code = revision.get("code", "project:behavior_revision_abstained")
            result.update(stage="behavior_revision", code=code)
            if "reason" in revision:
                result["residuals"].append({"code": code, "detail": revision["reason"]})
            return result
        if revision["outcome"] == "redesign":
            request["task"] = (
                "Propose a complete project design that resolves the outstanding function behavior. "
                "The scoped author requested a redesign. Its reason is a model judgment; the findings "
                "come from checking the prior proposal. A checked module count settles only placement. "
                "Use the original brief to decide the behavior. A helper can return a declared type on "
                "success and raise a declared exception on failure. Abstain if the behavior remains unresolved."
            )
            request["behavior_redesign"] = {
                "design": revision_basis["identity"], "function": revision["function"],
                "standing": "model_design_proposal",
                "requested_by": revision["author"], "reason": revision["reason"],
                **({"requested_signature": revision["requested_signature"]} if "requested_signature" in revision else {}),
                "findings": [finding for finding in revision_basis["residuals"]
                             if finding["function"] == revision["function"]],
                **({"earlier_hypotheses": revision["earlier_hypotheses"]} if "earlier_hypotheses" in revision else {}),
            }
    checked, prior_authors = None, []
    if checked_transition and revision is None and not partition:
        checked = _checked_revision(directory, result, model_key, brief, checked_transition, chat, request["behavior"])
        if checked["outcome"] == "stopped":
            return result
        prior_authors = [checked_transition["question"]["author"]]
        if checked["outcome"] == "redesign":
            prior_authors.append(checked["identity"])
            request["checked_design_revision"] = {"question": checked_transition["question"], "reason": checked["reason"]}
    if revision is not None and revision["outcome"] == "replaced":
        choice = raw = revision["choice"]
        authors = revision["identities"]
        result["behavior_traces"] = revision["traces"]
    elif checked is not None and checked["outcome"] == "replaced":
        choice = raw = checked["choice"]
        authors = [checked["identity"]]
    else:
        scoped = project_partition.select(
            directory, result, model_key, brief, partition, chat, learning_feedback=learning_feedback,
            **({"organization": organization} if organization is not None else {}),
        ) if partition and "basis" in partition else None
        if scoped is not None and scoped["outcome"] in {"refused", "abstain"}:
            code = scoped.get("code", "project:partition_abstained")
            result.update(stage="layout_revision", code=code)
            if scoped["outcome"] == "abstain":
                result["residuals"].append(build._residual(code, scoped["raw"]["reason"]))
            return result
        if scoped is not None:
            partition_author = partition["basis"]["author"]
        if scoped is not None and scoped["outcome"] == "move_owners":
            raw = scoped["raw"]
            authors = [scoped["identity"]]
        else:
            if scoped is not None:
                request["layout_selection"] = result["partition_revision"]
            call = build._ask(directory, result, model_key, "project_translation", request, form, chat)
            if call is None:
                return result
            raw = call["value"]
            authors = [call["identity"], scoped["identity"]] if scoped is not None else [call["identity"]]
        if raw["outcome"] == "abstain":
            result.update(code="project:translation_abstained", residuals=[{"code": "project:translation_abstained", "detail": raw["reason"]}])
            return result
        try:
            choice = project_partition.resolve(raw, partition)
        except ValueError as error:
            code = str(error)
            result.update(stage="layout", code=code, proposal=raw, residuals=[{"code": code}])
            return result
    bindings, functions, layout, cli = _declarations(choice)
    spec = {"path": "project_unit.py", "doc": brief, "functions": functions}
    encoded = repair.candidate_key(choice)
    identity = hashlib.sha256(encoded.encode()).hexdigest()
    result.update(spec=spec, layout=layout, cli=cli, identity=identity, stage="translation_review", proposal=raw)
    if any(item.get("identity") == identity for item in previous):
        result["code"] = "project:repeated_translation"
        return result
    if bindings["outcome"] != "ready":
        result.update(stage="layout", code=bindings["code"], residuals=[bindings])
        return result
    problem = check_source_scope(source, layout, cli)
    if problem is not None:
        result.update(stage="layout", code=problem["code"], residuals=[problem])
        return result
    if organization is not None:
        org_layout = project_organization.check_layout(organization, layout, cli)
        if org_layout is not None:
            result.update(stage="layout", code=org_layout["code"], residuals=[org_layout])
            return result
    if choice["outcome"] == "composed":
        traces, findings = _render_behaviors(choice, functions)
        result["behavior_traces"] = traces
        build._write(directory, "behavior", {"proposal": choice, "traces": traces, "residuals": findings}, result)
        if findings:
            result.update(stage="draft", code="project:semantic_residual", residuals=findings)
            return result
        rendered = _rendered_frame(functions, traces)
    elif choice["outcome"] == "behavior_revision" and revision_basis is not None:
        rendered = {"rendered_functions": functions, "revision_basis": revision_basis["identity"],
                    "revision_standing": revision_basis["standing"],
                    "revision_prior_authors": revision_basis["prior_identities"]}
    else:
        rendered = {}
    public_interface = _public_interface(choice["public"], cli)
    if semantic_frame is not None:
        prepared = project_public.proposed(semantic_frame, choice["public"])
        result["review_public_authority"] = project_public.projection(semantic_frame, prepared)
    review_prompt = _review_prompt(brief, reading, choice, public_interface,
                                   result["partition_revision"] if partition_author is not None else None, rendered,
                                   organization, result.get("review_public_authority"))
    review = project_review.review(directory, result, model_key, review_prompt, authors[0], chat)
    if review is None:
        result["code"] = result["residuals"][-1]["code"]
        return result
    identities = [*authors, *revision_basis["prior_identities"]] if choice["outcome"] == "behavior_revision" and revision_basis is not None else [*authors, *prior_authors]
    if partition_author is not None and premises.independence(partition_author, review["identity"]) != "known":
        code = "project:partition_review_reused_identity"
        result.update(code=code, residuals=[{"code": code, "detail": "A layout move requires fresh whole-project review."}])
        return result
    if any(premises.independence(author, review["identity"]) != "known" for author in identities):
        code = "project:behavior_revision_review_reused_identity"
        result.update(code=code, residuals=[{"code": code, "detail": "A changed translation requires fresh whole-project review."}])
        return result
    draft = authoring.draft(spec, authors[0])
    build._write(directory, "draft", draft, result)
    if draft["outcome"] != "drafted":
        result.update(stage="draft", code="project:semantic_residual", residuals=draft["residuals"])
        return result
    graph = module_layout.check_edges(draft["contract"], layout, cli)
    if graph["outcome"] != "ready":
        result.update(stage="layout", code=graph["code"], residuals=[graph])
        return result
    problem = check_source_scope(source, layout, cli, graph["edges"])
    if problem is not None:
        result.update(stage="layout", code=problem["code"], residuals=[problem])
        return result
    if organization is not None:
        org_graph = project_organization.check_edges(organization, graph["edges"])
        if org_graph is not None:
            result.update(stage="layout", code=org_graph["code"], residuals=[org_graph])
            return result
    project = {"reviewer": review["identity"], "authors": [*identities, *([partition_author] if partition_author else [])],
               "layout": layout, "cli": cli, "graph": contract.callees(draft["contract"]), "public_interface": public_interface}
    if semantic_frame is not None:
        project["public_authority"] = result["review_public_authority"]
    result["confirmation_basis"] = {
        "whole_review": review["identity"], "translation": identity,
        "source": source["source_sha256"],
    }
    unit = build._confirm(directory, result, draft["contract"], model_key, chat, project=project)
    if unit is None:
        result.update(stage="confirmation", code=result["residuals"][-1]["code"])
        return result
    finalized = authoring.finalize(unit)
    build._write(directory, "finalized", finalized, result)
    if finalized["outcome"] != "written":
        result.update(stage="finalization", code="project:authoring_residual", residuals=finalized["residuals"])
        return result
    checked = module_layout.check_layout(finalized["contract"], layout, cli)
    if checked["outcome"] != "ready":
        result.update(stage="layout", code=checked["code"], residuals=[checked])
        return result
    problem = check_source_scope(source, layout, cli, checked["edges"])
    if problem is not None:
        result.update(stage="layout", code=problem["code"], residuals=[problem])
        return result
    if organization is not None:
        org_final = project_organization.check_edges(organization, checked["edges"])
        if org_final is not None:
            result.update(stage="layout", code=org_final["code"], residuals=[org_final])
            return result
    build._write(directory, "contract", finalized["contract"], result)
    result.update(stage="construction", code="project:ready", layout_check=checked)
    return result


def _layout_revision(partition):
    transition = partition.get("resolved_layout")
    prefix = ("The shown design already satisfied the two or three module requirement. Keep its layout or choose a new one."
              if transition is not None else "The previous design put every function in the command module.")
    return {
        "evidence": {key: value for key, value in partition.items()
                     if key not in {"basis", "previous_selections", "resolved_layout"}},
        **({"resolved_layout": transition} if transition is not None else {}),
        "task": f"{prefix} In a full redesign, give public a separate_module or set separate_first_helper to true "
                "and put the helper to separate first in helpers. Its implementation_module suggests the distinct "
                "module name. Declare each helper once in helpers. You may abstain.",
    }

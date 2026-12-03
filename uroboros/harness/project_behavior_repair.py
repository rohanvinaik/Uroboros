"""Revise functions with replayed compiler or reader refusals.

``prepare`` verifies the sealed summary against the old proposal, the fresh
interface form and fresh authoring residuals. ``revise`` reserves one decision
per refused function. A separate design inquiry budget permits a scoped author
to test its own Python hypothesis before deciding. Each experiment costs one
additional call. An enabled objection review may use one further call after
an explicit redesign or abstention. The author can uphold the objection,
reconsider from the declared roles, or run the still-available experiment. This policy
opens one declaration for inquiry across the scoped revision. With at least
two experiment selections available, one static refusal can be revised within
that same declaration. After an experiment, the public policy permits one
further construction if the scoped decision requests redesign. It uses the same
design form and preserves the author's original reason and experiment evidence.
If that construction selects prose that the semantic reader refuses, one
checked re-encoding can supply ordered refusal conditions and a result in
the existing typed register. Its form constrains the vocabulary of each
expression. A freshly reproduced operand-type or call-signature failure can
open one further expression with type-constrained operands. The ordinary
compiler, review and confirmation still apply. A redesign at that operand
seat can be scoped to a specific signature change. Keeping the declaration
opens one construction under its original typed expression form. An exact
signature repeat can instead prompt one alternative between an executable
formula, a concrete binding edit, and abstention. A retained formula refused
only for missing partial-operation warrants can keep its result and revise
its guards once before ordinary review. Repeating that exact formula and
the same compiler findings can open one structural construction for a
supported split and conversion. The author selects the field count and
remaining comparisons.
The original design alternatives remain available throughout. A zero design
inquiry budget preserves the decision-only wire. The driver returns a
candidate, a request for a new design, or a named stop. The caller
must review any changed project independently and author it again.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from uroboros.semantics import read
from uroboros.semantics.claims import _calls
from uroboros.semantics.read import trace_hash

from . import (
    authoring,
    build,
    contract,
    local_calls,
    premises,
    project_behavior,
    project_behavior_inquiry,
    project_branch_experiment,
    project_expression,
    project_formula,
    project_fragment,
    project_guard_construction,
    project_operand_form,
    project_public,
    project_signature_repair,
    repair,
)

MAX_REVISION_CALLS = 8
MAX_PREFIX_HYPOTHESES = 3
MAX_PREFIX_BYTES = 3072
_OPERATION = "project_behavior_revision"
_REASON = {"type": "string", "minLength": 1, "maxLength": 600}
_RESULT = {"enum": ["int", "str"]}


def _identity(choice: dict) -> str:
    return hashlib.sha256(repair.candidate_key(choice).encode()).hexdigest()


def composition_key(brief: str, basis: dict) -> str:
    """Bind an already checked composition review to the brief, choice and its two origins."""
    return _identity({"brief": brief, **{key: basis[key] for key in ("choice", "proposer", "reviewer")}})


def _readings(functions: list, excluded: set) -> list:
    names = [row["name"] for row in functions]
    findings = []
    for row in functions:
        if row["name"] in excluded:
            continue
        reading = read(row["prose"], {"inputs": row["inputs"], "functions": names})
        findings.extend({"code": "semantics:" + span["why"], "detail": span, "function": row["name"]} for span in reading.refused)
    return findings


def prepare(brief: str, previous: list, form: dict, declarations, render) -> dict | None:
    """Recompute the failed semantic read before selecting scoped questions."""
    if not previous:
        return None
    summary = previous[-1]
    basis = summary.get("behavior_basis")
    if summary.get("code") != "project:semantic_residual" or not isinstance(basis, dict):
        return None
    keys = {"choice", "proposer", "reviewer"}
    checked_composition = set(basis) == keys | {"reviewed_composition"}
    if set(basis) != keys and not checked_composition:
        return None
    choice = basis["choice"]
    if not isinstance(choice, dict) or choice.get("outcome") not in ("proposed", "composed") or not local_calls.matches(choice, form):
        return None
    if (_identity(choice) != summary.get("identity") or not contract._identity_ok(basis["proposer"])
            or basis["proposer"]["kind"] != "model"):
        return None
    binds, functions, layout, cli = declarations(choice)
    if binds["outcome"] != "ready" or layout != summary.get("layout") or cli != summary.get("cli"):
        return None
    if checked_composition and (choice["outcome"] != "composed" or basis["reviewed_composition"] != composition_key(brief, basis)):
        return None
    reviewed = (choice["outcome"] == "proposed" or checked_composition) and premises.independence(basis["proposer"], basis["reviewer"]) == "known"
    unconfirmed = choice["outcome"] == "composed" and basis["reviewer"] is None and not checked_composition
    if reviewed:
        if checked_composition:
            _, failures = render(choice, functions)
            if failures:
                return None
        spec = {"path": "project_unit.py", "doc": brief, "functions": functions}
        draft = authoring.draft(spec, basis["proposer"])
        findings = draft["residuals"]
        if draft["outcome"] != "refused" or any(not finding["code"].startswith("semantics:") for finding in findings):
            return None
    elif unconfirmed:
        _, findings = render(choice, functions)
        if any(not finding["code"].startswith("project:behavior_") for finding in findings):
            return None
    else:
        return None
    if functions != summary.get("functions") or not findings or findings != summary.get("residuals"):
        return None
    if any("function" not in finding for finding in findings):
        return None
    if unconfirmed:
        findings = [*findings, *_readings(functions, {finding["function"] for finding in findings})]
    open_names = {finding["function"] for finding in findings}
    # Helpers precede callers in this question order so their new declared
    # result types are available in later questions.
    targets = [row["name"] for row in [*functions[1:], functions[0]] if row["name"] in open_names]
    if not 1 <= len(targets) <= MAX_REVISION_CALLS:
        return None
    identities = [basis["proposer"], basis["reviewer"]] if reviewed else [basis["proposer"]]
    return {"identity": summary["identity"], "choice": choice, "functions": functions, "standing": "reviewed" if reviewed else "unconfirmed",
            "targets": targets, "residuals": findings, "prior_identities": identities}


def _object(fields: dict) -> dict:
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _replace_domain(field: dict, parameters: list, helpers: list) -> dict:
    variant = copy.deepcopy(field)
    items = variant["items"]["anyOf"]
    scoped = []
    for item in items:
        operation = item["properties"]["kind"]["enum"][0]
        if operation == "parameter":
            item["properties"]["name"] = {"enum": parameters}
        if operation == "call":
            if not helpers:
                continue
            item["properties"]["name"] = {"enum": helpers}
        scoped.append(item)
    variant["items"]["anyOf"] = scoped
    return variant


def _form(current: dict, functions: dict, *, unconfirmed: bool) -> dict:
    parameters = list(current["inputs"])
    helpers = [name for name in functions if name != current["name"]]
    alternatives = []
    tree = project_expression.form(current, functions)
    if tree is not None:
        alternatives.append(tree)
    for item in project_behavior.schema()["anyOf"]:
        properties = item["properties"]
        if unconfirmed and properties["kind"]["enum"] == ["expression"]:
            continue
        for field in ("steps", "condition"):
            if field in properties:
                properties[field] = _replace_domain(properties[field], parameters, helpers)
        if properties["kind"]["enum"] == ["delegate"]:
            if not helpers:
                continue
            properties["helper"], properties["parameter"] = {"enum": helpers}, {"enum": parameters}
        alternatives.append(item)
    fields = {"outcome": {"enum": ["replace"]}, "behavior": {"anyOf": alternatives}}
    if "returns" not in current:
        fields["return_type"] = _RESULT
    return {"anyOf": [_object(fields), _object({"outcome": {"enum": ["redesign", "abstain"]}, "reason": _REASON})]}


def _tree_guide(form: dict) -> str:
    root = form["properties"]["root"]
    operations = {
        "parameter": "parameter names an input.",
        "integer": "integer supplies a literal value.",
        "length": "length supplies its input in parameter.",
        "call": "call names the callee and fills arguments with every required parameter.",
        "multiply": "multiply needs a left and right operand.",
        "subtract": "subtract needs a left and right operand.",
    }
    offered = [item["properties"]["kind"]["enum"][0] for item in root.get("anyOf", [root])]
    details = " ".join(operations[kind] for kind in offered)
    return "For a result without a refusal condition, choose kind tree and put its expression in root. " + details


def _unconfirmed_guide(form: dict, returns=None) -> dict:
    """Describe only the alternatives in this scoped reply form."""
    replacement = next(item["properties"] for item in form["anyOf"] if item["properties"]["outcome"]["enum"] == ["replace"])
    alternatives = replacement["behavior"]["anyOf"]
    guide = {}
    for item in alternatives:
        kind = item["properties"]["kind"]["enum"][0]
        if kind == "tree":
            guide[kind] = _tree_guide(item)
        elif kind == "prose":
            guide[kind] = "Use text to state any behavior the other choices cannot express."
        elif kind == "guarded":
            guide[kind] = (
                "Optional. Use guarded only if this function must raise ValueError on some inputs. "
                "Write separate postfix condition and result steps, with operands before operators. A true condition raises ValueError. "
                "A false condition evaluates the result. compare takes two integers and an operator. and and or test left first and short-circuit."
            )
            guide["guarded_parsing"] = (
                "Only for guarded behavior that parses text. split_count uses delimiter and limit. The count saturates at limit plus one. Compare it to limit to test exact arity. "
                "Establish the arity before component with delimiter and zero-based index. "
                "Establish ascii_decimal, one through max_digits ASCII digits, on the same text before to_integer."
            )
        elif kind == "delegate":
            guide[kind] = "Use only to propagate a unary helper's result and declared ValueError unchanged. Supply helper, parameter and exception."
    if returns in _RESULT["enum"]:
        exceptional = {item["properties"]["kind"]["enum"][0] for item in alternatives
                       if item["properties"].get("exception", {}).get("enum") == ["ValueError"]}
        exits = []
        if "guarded" in exceptional:
            exits.append("guarded can raise ValueError on its condition")
        if "delegate" in exceptional:
            exits.append("delegate can propagate a unary helper's declared ValueError")
        if exits:
            guide["return_on_success"] = (f"The {returns} annotation describes a successful return. "
                                          f"With that same signature, {' and '.join(exits)}. "
                                          "Choose an exceptional exit only if the function's obligations require it.")
    return guide


def _question(brief: str, basis: dict, current: dict, functions: dict, guide: dict, form: dict, fragment: dict | None = None) -> dict:
    name = current["name"]
    declarations = [{"name": row["name"], "inputs": row["inputs"], "return_type": row.get("returns")} for row in functions.values()]
    unconfirmed = basis["standing"] == "unconfirmed"
    task = (
        "Replace only this function's behavior. Keep its signature, module ownership and command interface. "
        "Use the original brief for this function's obligations. The command's argv handling, printing and exits are outside this question. "
        "The findings identify representation problems and supply no intended result. "
        "Choose one offered behavior. Choose redesign if a different project design is required, or abstain to stop."
        if unconfirmed else
        "Revise only this function's executable behavior. Keep the prior names, ordered parameters, input types, module owners and command interface. Add the result type if this helper had none. Use the whole original brief for intended behavior. Compiler and reader refusals report limits of expression and supply no correct result. Choose redesign if these declarations cannot express the brief or abstain to stop."
    )
    grammar = _unconfirmed_guide(form, current.get("returns")) if unconfirmed else {
        **guide,
        "tree": "For a total result use kind tree with a root. Every operation has named operands. A call supplies each declared parameter in arguments. For multiply or subtract fill both left and right. A length supplies its declared parameter. The unconfirmed repair form uses tree for total expressions and postfix only inside guarded behavior.",
    }
    if fragment is not None:
        grammar = {"fragment": "Choose complete_fragment to keep the selected operations and supply just the missing operands. "
                               "An operand is a declared parameter name or an integer where the slot offers it. "
                               "If an ordering slot is present, place the retained operand on the chosen side. "
                               "Choose replace if the partial operations do not express this function.", **grammar}
    return {
        "task": task,
        "standing": basis["standing"],
        "original": brief, "function": current, "declarations": declarations,
        "scope": {"parameter_names": list(current["inputs"]),
                  "call_arities": {row["name"]: len(row["inputs"]) for row in declarations if row["name"] != name}},
        "residuals": [finding for finding in basis["residuals"] if finding["function"] == name],
        "grammar": grammar,
        "typed_behavior": project_formula.typed_prose(),
        **({"fragment": fragment["record"]} if fragment is not None else {}),
    }


def _render_replacement(name, selected, functions):
    declaration = functions[name]
    behavior = selected["behavior"]
    if behavior["kind"] == "tree":
        behavior = {"kind": "expression", "steps": project_expression.steps(behavior["root"], functions)}
    compiled = project_behavior.compile_behavior(behavior, function=name, functions=functions)
    if compiled["outcome"] != "rendered":
        return compiled["trace"], None, None, compiled["residuals"]
    prose = compiled["prose"]
    reading = read(prose, {"inputs": declaration["inputs"], "functions": list(functions)})
    findings = [{"code": "semantics:" + span["why"], "detail": span, "function": name} for span in reading.refused]
    return compiled["trace"], prose, reading, findings


def _compile(basis: dict, replacements: dict, functions: dict) -> tuple:
    choice = copy.deepcopy(basis["choice"])
    choice["outcome"] = "behavior_revision"
    traces, residuals = {}, []
    for row in [choice["public"], *choice["helpers"]]:
        name = row["name"]
        if name not in replacements:
            if basis["choice"]["outcome"] == "composed":
                row["prose"] = functions[name]["prose"]
                row.pop("behavior")
            continue
        traces[name], prose, reading, findings = _render_replacement(name, replacements[name], functions)
        if reading is None or reading.premises is None:
            residuals.extend(findings)
            continue
        row.update(prose=prose, return_type=functions[name]["returns"])
        row.pop("behavior", None)
    return choice, traces, residuals


def _frame(name, declarations, owners):
    declaration = declarations[name]
    return {"name": name, "inputs": [[key, kind] for key, kind in declaration["inputs"].items()],
            "return_type": declaration.get("returns"), "module": owners[name]}


def _checked_prefix(basis, attempts, functions, directory, result):
    if not attempts:
        return None
    owners = {row["name"]: row["implementation_module"] for row in [basis["choice"]["public"], *basis["choice"]["helpers"]]}
    checked = []
    projection = {"standing": "compiler_readable_hypotheses", "basis": basis["identity"], "hypotheses": [],
                  "task": "These earlier proposals could be read in their recorded declarations and dependencies. "
                          "They are hypotheses about behavior. Reconsider any use under the new design and original brief."}
    for name, origin, selected, prior in attempts:
        trace, prose, reading, findings = _render_replacement(name, selected, prior)
        row = {"function": name, "origin": origin, "proposal": selected, "trace": trace, "residuals": findings,
               "outcome": "refused", "frame": _frame(name, prior, owners)}
        checked.append(row)
        if reading is None or reading.premises is None:
            continue
        calls = [call for claim in reading.claims for call in _calls(claim.predicate) if call.callee in prior]
        deps = sorted({call.callee for call in calls})
        frames = [_frame(dependency, prior, owners) for dependency in deps]
        row.update(dependencies=frames, rendered=prose, reading=trace_hash(reading))
        if any(call.callee == name or len(call.args) != len(prior[call.callee]["inputs"]) for call in calls):
            row["residuals"].append({"code": "project:behavior_prefix_dependency", "function": name})
            continue
        if frames != [_frame(dependency, functions, owners) for dependency in deps]:
            row["residuals"].append({"code": "project:behavior_prefix_scope_changed", "function": name})
            continue
        row["outcome"] = "readable"
        hypothesis = {key: row[key] for key in ("function", "origin", "frame", "dependencies", "rendered", "reading")}
        offered = {**projection, "hypotheses": [*projection["hypotheses"], hypothesis]}
        if len(offered["hypotheses"]) <= MAX_PREFIX_HYPOTHESES and len(json.dumps(offered, ensure_ascii=False).encode()) <= MAX_PREFIX_BYTES:
            projection = offered
    build._write(directory, "behavior-prefix", {"basis": basis["identity"], "checks": checked}, result)
    return projection if projection["hypotheses"] else None


def _ask_scoped(directory, result, model_key, chat, name, request, form, prior, *, operation=_OPERATION):
    """Check the identity before a selection can execute Python or change a design."""
    if "public_scopes" in result["behavior_revision"]:
        request = {**request, "public_authority": result["behavior_revision"]["public_scopes"][name]}
    call = build._ask(directory, result, model_key, operation, request, form, chat, name)
    if call and any(premises.independence(other, call["identity"]) != "known" for other in prior):
        result["residuals"].append({"code": "project:behavior_revision_reused_identity", "detail": call["identity"], "function": name})
        return None
    return call


def _observe(experiment, trial, basis, directory, result, contributors, *, revision_of=None, branch=None):
    origin = trial["identity"]
    choice = trial["value"]
    rendered = project_branch_experiment.materialize(branch, choice) if branch else choice
    observed = project_behavior_inquiry.observe(experiment, rendered, basis["identity"], origin)
    if branch:
        observed["branch_selection"] = choice
        observed["branch_renderer_sha256"] = hashlib.sha256(Path(project_branch_experiment.__file__).read_bytes()).hexdigest()
    if revision_of is not None:
        observed["revision_of"] = revision_of
    experiments = result["behavior_revision"].setdefault("inquiries", [])
    experiments.append(observed)
    build._write(directory, "behavior-inquiries", experiments, result)
    contributors.append(origin)
    return observed


def formula_revision(question, decision, functions):
    """Reproduce a prose refusal in its original declaration before asking for a formula."""
    value = decision["value"]
    if value["outcome"] != "replace" or value["behavior"]["kind"] != "prose":
        return None
    current = question["function"]
    _, _, reading, findings = _render_replacement(current["name"], value, functions)
    if not findings or reading is None or reading.premises is not None:
        return None
    prompt = {key: item for key, item in question.items() if key not in ("typed_behavior", "grammar")}
    refusal = {**project_behavior_inquiry._design_selection(decision), "findings": findings}
    prompt.update(
        task="Express the behavior for this declaration. The reader could not compile your previous wording. "
             "For express, write the conditions on which this function raises ValueError in refuse_when, "
             "in the order they must be checked. Write the successful expression in result. Use the brief "
             "for bounds and obligations. You may instead request a redesign or abstain.",
        prose_refusal=refusal, formula=project_formula.SYNTAX,
    )
    stop = _object({"outcome": {"enum": ["redesign", "abstain"]}, "reason": _REASON})
    return prompt, {"anyOf": [project_formula.form(current), stop]}


def operand_revision(question, decision, construction, functions):
    """Recheck this exact formula in its declaration before opening a typed decode."""
    if decision["value"]["outcome"] != "express":
        return None
    current = question["function"]
    _, check = _check_formula(current["name"], decision["value"], construction, functions)
    codes = {"semantics:typed_literal", "semantics:typed_operand", "semantics:typed_call", "semantics:typed_condition", "semantics:typed_result"}
    if not any(finding["code"] in codes for finding in check["residuals"]):
        return None
    result_type = current.get("returns") or construction["selection"].get("return_type")
    form = project_operand_form.form(current, result_type)
    if form is None:
        return None
    refusal = {**project_behavior_inquiry._design_selection(decision), "findings": check["residuals"]}
    prompt = {key: value for key, value in question.items() if key != "formula"}
    prompt.update(task="Revise your formula for this declaration using the operand types below. Use the brief to decide "
                       "which inputs to refuse and what successful computation to return. You may redesign or abstain.",
                  formula_refusal=refusal, typed_operands=project_operand_form.GUIDANCE)
    stop = _object({"outcome": {"enum": ["redesign", "abstain"]}, "reason": _REASON})
    return prompt, {"anyOf": [form, stop]}


def guard_revision(question, decision, construction, functions, operand_form):
    """Freeze a selected result only when the ordinary reader reproduces missing warrants."""
    value = decision["value"]
    if value["outcome"] != "express":
        return None
    _, check = _check_formula(question["function"]["name"], value, construction, functions)
    codes = {finding["code"] for finding in check["residuals"]}
    if not codes or not codes <= {"semantics:typed_unchecked_component", "semantics:typed_unchecked_integer"}:
        return None
    express, = [arm for arm in operand_form["anyOf"] if arm["properties"]["outcome"]["enum"] == ["express"]]
    if not local_calls.matches(value, express):
        return None
    findings = {**project_behavior_inquiry._design_selection(decision), "findings": check["residuals"],
                "complementary_guards": project_formula.complementary_guards(value["refuse_when"])}
    guidance = []
    if "semantics:typed_unchecked_component" in codes:
        guidance.append("Before component(s, delimiter, index) can be evaluated, a preceding guard must establish "
                        "on the continuing path that split_count(s, delimiter, limit) equals that same limit "
                        "and index is smaller than limit. Choose the permitted field count from the brief.")
    if "semantics:typed_unchecked_integer" in codes:
        guidance.append("Every path reaching integer(s) must first establish that ascii_decimal(s, digits) is true "
                        "for the same string. Choose the permitted digit bound from the brief.")
    if findings["complementary_guards"]:
        guidance.append("The listed zero-based guard pairs test a condition and its negation. No successful path "
                        "can pass both refusal tests. Decide which checks your specification needs.")
    request = {**question, "guard_findings": findings, "guard_warrants": guidance,
               "task": "Keep your selected result and function signature. Rewrite the ordered refusal guards to "
                       "establish the compiler's preconditions before each partial operation. You may add, remove, "
                       "reorder or replace guards. Check the original brief for the required behavior. "
                       "Choose abstain if the fixed result or available predicates cannot express it."}
    fixed = {**express, "properties": {**express["properties"], "result": {"enum": [value["result"]]}}}
    return request, {"anyOf": [fixed, _object({"outcome": {"enum": ["abstain"]}, "reason": _REASON})]}


def warrant_construction(question, decision, construction, functions):
    """Offer a structural choice only for a repeated selected formula and reproduced findings."""
    value = decision["value"]
    earlier = question.get("guard_findings")
    if value["outcome"] != "express" or not earlier or repair.candidate_key(value) != repair.candidate_key(earlier["selection"]):
        return None
    name = question["function"]["name"]
    _, check = _check_formula(name, value, construction, functions)
    findings = check["residuals"]
    codes = {r["code"] for r in findings}
    if (not codes or not codes <= {"semantics:typed_unchecked_component", "semantics:typed_unchecked_integer"}
            or repair.candidate_key(findings) != repair.candidate_key(earlier["findings"])):
        return None
    current = functions[name]
    offer = project_guard_construction.offer({**current, "returns": current.get("returns") or construction["selection"].get("return_type")}, value)
    if offer is None:
        return None
    evidence = {**project_behavior_inquiry._design_selection(decision), "findings": findings}
    prompt = {**question, "repeated_guards": evidence, "construction": offer["guidance"],
              "task": "Your last selection repeated the rejected guards. You may construct a candidate from your "
                      "existing numeric fields and digit checks. Choose the exact field count admitted by the brief. "
                      "Choose any remaining integer comparisons that must raise ValueError, using the available "
                      "operands. The result is your original arithmetic. Choose abstain if this construction cannot "
                      "express your intention."}
    return prompt, {"anyOf": [offer["form"], _object({"outcome": {"enum": ["abstain"]}, "reason": _REASON})]}, offer


def _after_experiment(decision, question, form, functions, reconsider, directory, result, model_key, chat, prior, contributors):
    """Let a redesign author attempt one executable construction before redrawing the project."""
    if not reconsider or decision is None or decision["value"]["outcome"] != "redesign":
        return decision, contributors
    name = question["function"]["name"]
    request = project_behavior_inquiry.construction_question(question, decision)
    contributors.append(decision["identity"])
    record = {"function": name, "prior_design_decision": request["prior_design_decision"]}
    result["behavior_revision"]["construction"] = record
    call = _ask_scoped(directory, result, model_key, chat, name, request, form,
                       [*prior, *contributors], operation="project_behavior_construction")
    if call is None:
        return None, contributors
    record.update(origin=call["identity"], selection=call["value"])
    revision = formula_revision(request, call, functions)
    if revision is None:
        return call, contributors
    prompt, formula_form = revision
    record["prose_refusal"] = prompt["prose_refusal"]
    contributors.append(call["identity"])
    revised = _ask_scoped(directory, result, model_key, chat, name, prompt, formula_form,
                          [*prior, *contributors], operation="project_behavior_formula")
    if revised is None:
        return None, contributors
    record["formula"] = {"origin": revised["identity"], "selection": revised["value"]}
    operands = operand_revision(prompt, revised, record, functions)
    if operands is None:
        return revised, contributors
    operand_prompt, operand_form = operands
    record["formula_refusal"] = operand_prompt["formula_refusal"]
    contributors.append(revised["identity"])
    selected = _ask_scoped(directory, result, model_key, chat, name, operand_prompt, operand_form,
                           [*prior, *contributors], operation="project_behavior_operands")
    if selected is None:
        return None, contributors
    record["operands"] = {"origin": selected["identity"], "selection": selected["value"]}
    if selected["value"]["outcome"] != "redesign":
        return selected, contributors
    return _scope_redesign(operand_prompt, operand_form, selected, functions, name, directory, result, model_key, chat, prior, contributors)


def _scope_redesign(prompt, form, decision, functions, name, directory, result, model_key, chat, prior, contributors):
    record = result["behavior_revision"]["construction"]
    result_type = functions[name].get("returns") or record["selection"].get("return_type")
    scope_request, scope_form = project_signature_repair.scope_question(prompt, decision, result_type)
    record["current_signature"] = scope_request["current_signature"]
    record["operand_redesign"] = scope_request["operand_redesign"]
    contributors.append(decision["identity"])
    scope = _ask_scoped(directory, result, model_key, chat, name, scope_request, scope_form,
                        [*prior, *contributors], operation="project_behavior_scope")
    if scope is None:
        return None, contributors
    record["scope_decision"] = project_behavior_inquiry._design_selection(scope)
    if scope["value"]["outcome"] == "change_interface":
        change, code = project_signature_repair.changed_signature(record["current_signature"], scope["value"])
        if code == "project:unchanged_signature":
            return _repair_signature_discrepancy(scope_request, form, scope, functions, name, directory, result, model_key, chat, prior, contributors)
        if code:
            result["residuals"].append({"code": code, "function": name})
            return None, contributors
        record["requested_signature"] = change
    if scope["value"]["outcome"] != "keep_signature":
        return scope, contributors
    retained_request, retained_form = project_signature_repair.retained_question(scope_request, scope, form)
    contributors.append(scope["identity"])
    choice = _ask_scoped(directory, result, model_key, chat, name, retained_request, retained_form,
                         [*prior, *contributors], operation="project_behavior_retained")
    if choice is not None:
        record["retained_selection"] = project_behavior_inquiry._design_selection(choice)
    return _revise_guards(retained_request, retained_form, choice, functions, name, directory, result, model_key, chat, prior, contributors)


def _repair_signature_discrepancy(prompt, operand_form, scope, functions, name, directory, result, model_key, chat, prior, contributors):
    record = result["behavior_revision"]["construction"]
    question, form = project_signature_repair.discrepancy_question(prompt, scope, operand_form)
    record["signature_discrepancy"] = question["signature_discrepancy"]
    contributors.append(scope["identity"])
    choice = _ask_scoped(directory, result, model_key, chat, name, question, form, [*prior, *contributors],
                         operation="project_behavior_signature_repair")
    if choice is None:
        return None, contributors
    record["discrepancy_selection"] = project_behavior_inquiry._design_selection(choice)
    if choice["value"]["outcome"] == "change_interface":
        signature, code = project_signature_repair.interface_after_edit(record["current_signature"], choice["value"])
        if code:
            result["residuals"].append({"code": code, "function": name})
            return None, contributors
        record["requested_signature"] = signature
    return _revise_guards(question, form, choice, functions, name, directory, result, model_key, chat, prior, contributors)


def _revise_guards(question, form, decision, functions, name, directory, result, model_key, chat, prior, contributors):
    record = result["behavior_revision"]["construction"]
    revision = guard_revision(question, decision, record, functions, form) if decision is not None else None
    if revision is None:
        return decision, contributors
    prompt, reply_form = revision
    record["guard_findings"] = prompt["guard_findings"]
    contributors.append(decision["identity"])
    selected = _ask_scoped(directory, result, model_key, chat, name, prompt, reply_form, [*prior, *contributors],
                           operation="project_behavior_guards")
    if selected is None:
        return None, contributors
    record["guard_selection"] = project_behavior_inquiry._design_selection(selected)
    planned = warrant_construction(prompt, selected, record, functions)
    if planned is None:
        return selected, contributors
    request, construction_form, offer = planned
    record["repeated_guards"] = request["repeated_guards"]
    contributors.append(selected["identity"])
    choice = _ask_scoped(directory, result, model_key, chat, name, request, construction_form, [*prior, *contributors],
                         operation="project_behavior_guard_construction")
    if choice is not None:
        record["warrant_selection"] = project_behavior_inquiry._design_selection(choice)
        if choice["value"]["outcome"] == "construct":
            record["lowered_warrant_selection"] = project_guard_construction.lower(offer, choice["value"])
    return choice, contributors


def _branch_after_refusal(revision, current, frame):
    """An unsupported whole-body AST node cannot recur in the fixed if/return/raise scaffold."""
    refusal = revision["context"].get("definition_refusal") or {}
    if not revision["forms"] or not refusal.get("code", "").startswith("inquiry:syntax_not_allowed:"):
        return None
    return project_branch_experiment.offer(current, frame)


def _decision(basis, functions, request, form, experiment, reconsider, allow_retry, directory, result, model_key, chat, prior):
    """Return the design decision and all distinct calls which contributed to it."""
    current = request["function"]
    name = current["name"]
    choices = {"anyOf": [experiment["form"], *form["anyOf"]]} if experiment else form
    initial = {**request, "python_experiment": experiment["guidance"]} if experiment else request
    first = _ask_scoped(directory, result, model_key, chat, name, initial, choices, prior)
    if first is None or experiment is None:
        return first, []
    trial, contributors = first, []
    followup = request
    if reconsider and first["value"]["outcome"] in ("redesign", "abstain"):
        objection = project_behavior_inquiry.objection_question(basis, current, request, first, experiment)
        records = result["behavior_revision"].setdefault("objections", [])
        record = {"basis": basis["identity"], "function": name, "roles": objection["roles"], "objection": objection["objection"]}
        records.append(record)
        build._write(directory, "behavior-objections", records, result)
        disposition = _object({"outcome": {"enum": ["uphold", "reconsider"]}, "reason": _REASON})
        trial = _ask_scoped(directory, result, model_key, chat, name, objection, {"anyOf": [experiment["form"], disposition]},
                            [*prior, first["identity"]], operation="project_behavior_objection")
        if trial is None:
            return None, []
        record["review"] = {"origin": trial["identity"], "selection": trial["value"]}
        build._write(directory, "behavior-objections", records, result)
        if trial["value"]["outcome"] == "uphold":
            return first, [trial["identity"]]
        contributors.append(first["identity"])
        followup = {**request, "objection": objection["objection"], "roles": objection["roles"], "objection_review": record["review"]}
        if trial["value"]["outcome"] == "reconsider":
            contributors.append(trial["identity"])
            return _ask_scoped(directory, result, model_key, chat, name, followup, form, [*prior, *contributors]), contributors
    if trial["value"]["outcome"] != "experiment":
        return first, []
    observed = _observe(experiment, trial, basis, directory, result, contributors)
    evidence = project_behavior_inquiry.feedback(observed)
    revision = project_behavior_inquiry.retry(experiment, observed, {
        "transcript": str(directory / "behavior-inquiries.json"), "episode": len(result["behavior_revision"]["inquiries"]) - 1,
    }) if allow_retry else None
    if revision:
        result["behavior_revision"]["refusal_revision"] = revision["context"]
        followup = {**followup, "experiment_revision": revision["context"]}
        branch = _branch_after_refusal(revision, current, experiment["frame"])
        choices = {"anyOf": [*([branch["form"]] if branch else []), *revision["forms"], *form["anyOf"]]}
        evidence["scope"] = "These refusals concern the tool's ability to execute the selected definition and calls. No behavior was observed."
        request_with_evidence: dict = {**followup, "python_observations": evidence}
        if revision["forms"]:
            request_with_evidence["python_experiment"] = experiment["guidance"]
            request_with_evidence["task"] = (
                "Choose the next step for this declaration. If one claim in your objection or one uncertainty about Python "
                "still matters, choose experiment. Write a minimal executable example that tests just that claim under "
                "this function's signature. You may simplify the application and choose your own literal inputs. "
                "If the current evidence suffices, make an ordinary scoped design choice. Use the original brief for intended behavior."
            )
        if branch:
            request_with_evidence["branch_experiment"] = branch["guidance"]
            request_with_evidence["task"] += " For a question about two possible exits, choose branch_experiment to test a single comparison."
        retried = _ask_scoped(directory, result, model_key, chat, name, request_with_evidence, choices, [*prior, *contributors])
        if retried is None or retried["value"]["outcome"] not in ("experiment", "branch_experiment"):
            return _after_experiment(retried, request_with_evidence, form, functions, reconsider, directory, result, model_key, chat, prior, contributors)
        chosen_branch = branch if retried["value"]["outcome"] == "branch_experiment" else None
        observed = _observe(experiment, retried, basis, directory, result, contributors, revision_of=observed["origin"], branch=chosen_branch)
        followup = {**followup, "prior_python_observations": evidence}
        evidence = project_behavior_inquiry.feedback(observed)
    followup = {**followup, "python_observations": evidence}
    decision = _ask_scoped(directory, result, model_key, chat, name, followup, form, [*prior, *contributors])
    return _after_experiment(decision, followup, form, functions, reconsider, directory, result, model_key, chat, prior, contributors)


def _check_formula(name, selection, construction, functions):
    """Check the selected formula now, even if a later declaration stops the project."""
    try:
        replacement = project_formula.lower(selection)
    except project_formula.FormulaSyntaxError as error:
        finding = {"code": error.code, "function": name, "field": error.field}
        return None, {"outcome": "refused", "code": error.code, "residuals": [finding]}
    if "return_type" in construction["selection"]:
        replacement["return_type"] = construction["selection"]["return_type"]
    trace, prose, reading, findings = _render_replacement(name, replacement, functions)
    readable = reading is not None and reading.premises is not None
    check = {"outcome": "readable" if readable else "refused", "behavior": replacement["behavior"],
             "trace": trace, "prose": prose, "residuals": findings,
             "reading": trace_hash(reading) if reading is not None else None}
    if not readable:
        return None, {**check, "code": "project:semantic_residual"}
    return replacement, check


def revise(brief, basis, directory, result, model_key, chat, guide, *, learning_feedback=None, design_inquiry_budget=1,
           reconsider_objection=False):
    """Acquire a final decision per target and preserve any earlier Python experiments."""
    replacements, identities = {}, []
    functions = {row["name"]: dict(row) for row in basis["functions"]}
    unconfirmed = basis["standing"] == "unconfirmed"
    original = {row["name"]: row.get("behavior") for row in [basis["choice"]["public"], *basis["choice"]["helpers"]]}
    fragments = {}
    prefix = []
    result["behavior_revision"] = {"basis": basis["identity"], "standing": basis["standing"], "targets": basis["targets"], "call_budget": MAX_REVISION_CALLS}
    if "public_authority" in result:
        authority = result["public_authority"]
        result["behavior_revision"]["public_scopes"] = {name: project_public.scoped(authority, name, basis)
                                                         for name in basis["targets"]}
    if type(design_inquiry_budget) is not int or not 0 <= design_inquiry_budget <= MAX_REVISION_CALLS:
        code = "project:design_inquiry_budget_invalid"
        result["residuals"].append({"code": code})
        return {"outcome": "refused", "code": code}
    if type(reconsider_objection) is not bool:
        code = "project:design_objection_policy_invalid"
        result["residuals"].append({"code": code})
        return {"outcome": "refused", "code": code}
    # The additional experiment can revise a static refusal on the same target.
    retry_remaining = design_inquiry_budget >= 2
    remaining = min(design_inquiry_budget, len(basis["targets"]) + int(retry_remaining))
    if reconsider_objection:
        remaining = min(1, remaining)
        result["behavior_revision"]["objection_budget"] = remaining
        result["behavior_revision"]["construction_budget"] = remaining
        result["behavior_revision"]["formula_budget"] = remaining
        result["behavior_revision"]["operand_budget"] = remaining
        result["behavior_revision"]["signature_scope_budget"] = remaining
        result["behavior_revision"]["retained_construction_budget"] = remaining
        result["behavior_revision"]["guard_revision_budget"] = remaining
        result["behavior_revision"]["guard_construction_budget"] = remaining
    budget = remaining + int(retry_remaining and reconsider_objection)
    result["behavior_revision"].update(decision_budget=len(basis["targets"]), inquiry_budget=budget,
                                       call_budget=len(basis["targets"]) + budget + (8 * remaining if reconsider_objection else 0))
    if retry_remaining:
        result["behavior_revision"]["refusal_retry_budget"] = 1
    experiment_authors = []
    for name in basis["targets"]:
        current = functions[name]
        form = _form(current, functions, unconfirmed=unconfirmed)
        failure = next((finding for finding in basis["residuals"] if finding["function"] == name), None)
        fragment = project_fragment.plan(original[name], failure, current, functions) if unconfirmed and original[name] and failure else None
        if fragment is not None:
            form = {"anyOf": [fragment["form"], *form["anyOf"]]}
        request = _question(brief, basis, current, functions, guide, form, fragment)
        if learning_feedback:
            request["retained_project_distinctions"] = learning_feedback
        # The fixed-prefix strings use the same native wire grammar as implementation inquiry.
        experiment = project_behavior_inquiry.offer(current) if remaining and contract.MODELS[model_key]["api"] == "ollama" else None
        prior = [*basis["prior_identities"], *identities, *experiment_authors]
        allow_retry = retry_remaining and "refusal_revision" not in result["behavior_revision"] and (reconsider_objection or remaining >= 2)
        call, contributors = _decision(basis, functions, request, form, experiment, reconsider_objection, allow_retry,
                                       directory, result, model_key, chat, prior)
        if contributors:
            experiment_authors.extend(contributors)
            remaining -= 1 if reconsider_objection else len(contributors)
        if call is None:
            return {"outcome": "refused", "code": result["residuals"][-1]["code"]}
        identity = call["identity"]
        identities.append(identity)
        value = call["value"]
        if value["outcome"] == "construct":
            value = result["behavior_revision"]["construction"]["lowered_warrant_selection"]
        if value["outcome"] == "express":
            construction = result["behavior_revision"]["construction"]
            value, check = _check_formula(name, value, construction, functions)
            check_field = next(field for key, field in (("warrant_selection", "warrant_check"), ("guard_selection", "guard_check"),
                                                        ("discrepancy_selection", "discrepancy_check"),
                                                        ("retained_selection", "retained_check"), ("operands", "operand_check"),
                                                        ("formula", "formula_check")) if key in construction)
            construction[check_field] = check
            if value is None:
                result["residuals"].extend(check["residuals"])
                return {"outcome": "refused", "code": check["code"]}
        if value["outcome"] == "complete_fragment" and fragment is not None:
            completed = project_fragment.complete(fragment, value)
            fragments[name] = {"record": fragment["record"], "selection": value, "behavior": completed}
            value = {"outcome": "replace", "behavior": completed}
        if value["outcome"] != "replace":
            result["behavior_revision"].update(decision=value["outcome"], reason=value["reason"])
            if value["outcome"] in ("redesign", "change_interface"):
                carry = _checked_prefix(basis, prefix, functions, directory, result)
                return {"outcome": "redesign", "reason": value["reason"], "function": name, "author": identity,
                        **({"requested_signature": result["behavior_revision"]["construction"]["requested_signature"]}
                           if value["outcome"] == "change_interface" else {}),
                        **({"earlier_hypotheses": carry} if carry else {})}
            return {"outcome": value["outcome"], "reason": value["reason"]}
        if "return_type" in value:
            current["returns"] = value["return_type"]
        replacements[name] = value
        prefix.append((name, identity, value, copy.deepcopy(functions)))
    choice, traces, findings = _compile(basis, replacements, functions)
    build._write(directory, "behavior-revision", {
        "basis": basis["identity"], "replacements": replacements, "traces": traces, "residuals": findings,
        **({"fragments": fragments} if fragments else {}),
    }, result)
    if findings:
        result["residuals"].extend(findings)
        return {"outcome": "refused", "code": "project:semantic_residual"}
    # The first identity authors the revised draft. Experiment authors also need
    # independence from its review and confirmation, but did not select a replacement.
    return {"outcome": "replaced", "choice": choice, "traces": traces, "identities": [*identities, *experiment_authors]}

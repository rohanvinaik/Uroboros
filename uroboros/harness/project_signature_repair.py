"""Ask which declaration must change after the operand author requests redesign.

scope_question binds that author's exact reply to a copy of the current ordered
signature. A different signature is a request for whole-project redesign. It
never amends the declaration. Keeping the signature opens retained_question
once with the identical typed expression arm, plus the option to abstain.
An exactly unchanged proposed signature can instead open discrepancy_question
once. The author may submit an expression, identify a concrete binding edit,
or abstain. The checked equality itself grants no choice to the harness.
"""

from __future__ import annotations

import string

from . import local_calls, module_layout, project_behavior_inquiry

_REASON = {"type": "string", "minLength": 1, "maxLength": 600}


def _object(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _signature_form():
    # Use the same legal declarations as the whole-project proposal.
    from . import project_translation

    return _object(name=project_translation.NAME, parameters=project_translation.HELPER["properties"]["inputs"],
                   return_type=project_translation.RESULT)


def scope_question(operand_question, redesign_call, result_type):
    """Query a redesign author about the actual signature it just reviewed."""
    if redesign_call["value"]["outcome"] != "redesign":
        raise ValueError("project:scope_requires_redesign")
    current = operand_question["function"]
    signature = {"name": current["name"], "parameters": [{"name": n, "type": t} for n, t in current["inputs"].items()],
                 "return_type": result_type}
    request = {**operand_question, "operand_redesign": project_behavior_inquiry._design_selection(redesign_call),
               "current_signature": signature,
               "task": "You proposed a redesign. Decide what must change for this function to implement the brief. "
                       "If the algorithm you described can use current_signature, choose keep_signature and describe "
                       "the implementation you intend. If its name, ordered inputs or successful return type must change, "
                       "choose change_interface, supply the proposed signature and explain why. "
                       "Choose abstain if you cannot decide."}
    form = {"anyOf": [_object(outcome={"enum": ["keep_signature", "abstain"]}, reason=_REASON),
                      _object(outcome={"enum": ["change_interface"]}, signature=_signature_form(), reason=_REASON)]}
    return request, form


def changed_signature(current_signature, selected):
    """Validate a proposed interface difference before requesting a project redesign."""
    if not isinstance(selected, dict) or selected.get("outcome") != "change_interface":
        return None, "project:invalid_signature_change"
    proposed = selected.get("signature")
    if not local_calls.matches(proposed, _signature_form()):
        return None, "project:invalid_signature_change"
    names = [p["name"] for p in proposed["parameters"]]
    if (not all(module_layout._name(n) for n in [proposed["name"], *names])
            or len(set(names)) != len(names) or proposed["name"] in names):
        return None, "project:invalid_signature_change"
    if proposed == current_signature:
        return None, "project:unchanged_signature"
    return proposed, None


def retained_question(scope_prompt, keep_call, operand_form):
    """Construct under the author's retained signature using the original typed grammar."""
    if keep_call["value"]["outcome"] != "keep_signature":
        raise ValueError("project:construction_requires_retained_signature")
    express, = [arm for arm in operand_form["anyOf"] if arm["properties"]["outcome"]["enum"] == ["express"]]
    request = {**scope_prompt, "scope_decision": project_behavior_inquiry._design_selection(keep_call),
               "task": "Construct the implementation you just proposed for current_signature. In refuse_when write the "
                       "ordered guard expressions that raise ValueError. In result write the value returned when every "
                       "refusal condition is false. Use the original brief and the typed operands. Choose abstain if you cannot "
                       "supply a construction, and identify the part you cannot express."}
    return request, {"anyOf": [express, _object(outcome={"enum": ["abstain"]}, reason=_REASON)]}


def _different_name(old):
    """Bounded identifier grammar excluding exactly the previous spelling."""
    alphabet = string.ascii_letters + string.digits + "_"
    rest = "[A-Za-z0-9_]"
    shorter = [f"[A-Za-z]{rest}{{0,{len(old) - 2}}}"] if len(old) > 1 else []
    longer = [f"[A-Za-z]{rest}{{{len(old)},63}}"] if len(old) < 64 else []
    # The first differing character partitions the remaining equal-length names.
    changed = []
    for i, char in enumerate(old):
        letters = alphabet if i else string.ascii_letters
        suffix = len(old) - i - 1
        changed.append(old[:i] + "[" + letters.replace(char, "") + "]" + (f"{rest}{{{suffix}}}" if suffix else ""))
    return {"type": "string", "pattern": "^(" + "|".join([*shorter, *longer, *changed]) + ")$"}


def _edit_form(current):
    declaration = _signature_form()["properties"]
    parameters = current["parameters"]
    count = len(parameters)
    types = declaration["parameters"]["items"]["properties"]["type"]["enum"]
    edits = [
        _object(field={"enum": ["name"]}, value=_different_name(current["name"])),
        _object(field={"enum": ["return_type"]}, value={"enum": [t for t in declaration["return_type"]["enum"] if t != current["return_type"]]}),
    ]
    for i, parameter in enumerate(parameters):
        slot = {"enum": [parameter["name"]]}
        edits.append(_object(field={"enum": ["parameter_name"]}, parameter=slot, value=_different_name(parameter["name"])))
        edits.append(_object(field={"enum": ["parameter_type"]}, parameter=slot, value={"enum": [t for t in types if t != parameter["type"]]}))
        later = [p["name"] for p in parameters[i + 1:]]
        if later:
            edits.append(_object(field={"enum": ["swap"]}, parameter=slot, other={"enum": later}))
    # A full replacement list can change the arity in either direction.
    array = declaration["parameters"]
    for low, high in ((array["minItems"], count - 1), (count + 1, array["maxItems"])):
        if low <= high:
            edits.append(_object(field={"enum": ["parameters"]}, value={**array, "minItems": low, "maxItems": high}))
    return {"anyOf": edits}


def discrepancy_question(scope_prompt, scope_call, operand_form):
    """Ask for a construction or one specific difference after an exact signature repeat."""
    current, choice = scope_prompt["current_signature"], scope_call["value"]
    if changed_signature(current, choice)[1] != "project:unchanged_signature":
        raise ValueError("project:signature_discrepancy_unobserved")
    evidence = {"current": current, "proposed": choice["signature"], "code": "project:unchanged_signature",
                "proposal": project_behavior_inquiry._design_selection(scope_call)}
    request = {**scope_prompt, "signature_discrepancy": evidence,
               "task": "The signature you proposed has exactly the same name, ordered inputs and successful return type "
                       "as the current one. Choose express to keep that signature and try the guard checks you described. "
                       "Supply the ordered refusal conditions and successful result under the typed operand form. "
                       "If an interface change is necessary, identify one specific change with change_interface. "
                       "You can also abstain and explain what remains open."}
    express, = [arm for arm in operand_form["anyOf"] if arm["properties"]["outcome"]["enum"] == ["express"]]
    return request, {"anyOf": [express, _object(outcome={"enum": ["change_interface"]}, edit=_edit_form(current), reason=_REASON),
                               _object(outcome={"enum": ["abstain"]}, reason=_REASON)]}


def interface_after_edit(current, choice):
    """Apply one named edit to a copy, then check the entire proposed signature."""
    if not isinstance(choice, dict) or choice.get("outcome") != "change_interface" or not local_calls.matches(choice.get("edit"), _edit_form(current)):
        return None, "project:invalid_signature_edit"
    edit = choice["edit"]
    parameters = [dict(p) for p in current["parameters"]]
    proposal = {**current, "parameters": parameters}
    field = edit["field"]
    if field in ("name", "return_type", "parameters"):
        proposal[field] = edit["value"]
    else:
        slots = {p["name"]: i for i, p in enumerate(parameters)}
        i = slots[edit["parameter"]]
        if field == "swap":
            j = slots[edit["other"]]
            parameters[i], parameters[j] = parameters[j], parameters[i]
        else:
            parameters[i][{"parameter_name": "name", "parameter_type": "type"}[field]] = edit["value"]
    return changed_signature(current, {"outcome": "change_interface", "signature": proposal})

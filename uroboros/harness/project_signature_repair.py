"""Ask which declaration must change after the operand author requests redesign.

scope_question binds that author's exact reply to a copy of the current ordered
signature. A different signature is a request for whole-project redesign. It
never amends the declaration. Keeping the signature opens retained_question
once with the identical typed expression arm, plus the option to abstain.
"""

from __future__ import annotations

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

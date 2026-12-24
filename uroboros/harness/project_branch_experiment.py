"""Decode one model-authored branch in a scoped Python retry.

offer(current, frame) checks the declared header, provides the correlated test
and exit choices, and reuses the ordinary design experiment's call form. The
model supplies the test literal, each exit and the literal calls. materialize
only renders that selection into the existing experiment representation.
The caller retains the native selection and uses the normal execution observer.
"""

from __future__ import annotations

from . import authoring, inquiry, inquiry_schema, local_calls, project_behavior_inquiry

_MAX_TEXT = 64
_LITERALS = {
    "str": {"type": "string", "maxLength": _MAX_TEXT},
    "int": {"type": "integer", "minimum": -(2**31), "maximum": 2**31 - 1},
    "bool": {"type": "boolean"},
}


def _object(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _exit(chosen):
    if chosen["kind"] == "raise":
        return f"raise ValueError({chosen['message']!a})"
    return f"return {chosen['value']!a}"


def _definition(header, test, when_true, when_false):
    return (f"{header}\n    if {test['parameter']} {test['operator']} {test['literal']!a}:\n"
            f"        {_exit(when_true)}\n    else:\n        {_exit(when_false)}")


def offer(current, frame):
    """Return None for an unavailable declaration or an unsupported observer frame."""
    if not isinstance(current, dict) or not isinstance(frame, dict) or frame.get("status") != "ready":
        return None
    name, inputs, returns = current.get("name"), current.get("inputs"), current.get("returns")
    if not isinstance(name, str) or not isinstance(inputs, dict) or not isinstance(returns, str) or returns not in _LITERALS:
        return None
    signature = authoring._signature(inputs, returns)
    checked = inquiry_schema.frame({"body": [{"function": name, "signature": signature}]}, name)
    if checked != frame or len(name) + 2 > inquiry_schema.MAX_CALL:
        return None
    groups = {kind: [param for param, typ in inputs.items() if typ == kind] for kind in _LITERALS}
    eligible = [param for params in groups.values() for param in params]
    if not eligible:
        return None

    # A non-BMP character costs at most ten source characters under ascii().
    # This synthetic upper bound stays private and is never called or proposed.
    bound = chr(0x10FFFF) * _MAX_TEXT
    test = {"parameter": max(eligible, key=len), "operator": "!=", "literal": bound}
    exit_bound = {"kind": "raise", "message": bound}
    largest = _definition(frame["header"], test, exit_bound, exit_bound)
    rendered = inquiry_schema.render(checked, {"operation": "execute", "definition": largest, "call": name + "()"})
    if (len(largest) > inquiry_schema.MAX_DEFINITION or rendered["status"] != "rendered"
            or inquiry._compile(rendered["source"])["status"] != "compiled"
            or inquiry.execution_policy(rendered["source"]) != "admitted"):
        return None

    tests = [_object(parameter={"enum": parameters}, operator={"enum": ["==", "!="]}, literal=_LITERALS[kind].copy())
             for kind, parameters in groups.items() if parameters]
    exits = {"anyOf": [_object(kind={"enum": ["return"]}, value=_LITERALS[returns].copy()),
                       _object(kind={"enum": ["raise"]}, message=_LITERALS["str"].copy())]}
    form = _object(outcome={"enum": ["branch_experiment"]}, test={"anyOf": tests},
                   when_true=exits, when_false=exits, calls=project_behavior_inquiry._form(frame)["properties"]["calls"])
    return {"frame": checked, "form": form,
            "guidance": "For a smaller Python experiment, choose a declared parameter, comparison and literal. "
                        "Choose what each branch returns or raises, and one or two calls to run. "
                        "These choices describe a test of your idea."}


def materialize(offered, selection):
    """Render exactly the decoded branch and preserve the selected calls verbatim."""
    if not local_calls.matches(selection, offered["form"]):
        raise ValueError("project:branch_experiment_selection")
    definition = _definition(offered["frame"]["header"], selection["test"], selection["when_true"], selection["when_false"])
    return {"outcome": "experiment", "definition": definition, "calls": list(selection["calls"])}

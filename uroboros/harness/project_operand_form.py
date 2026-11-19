"""Decode a bounded subset of GSE formulas by operand type.

The wire value is the ordinary express selection. The input declaration
determines which names can occur in each position. Each refusal is one
Boolean test. A numeric result can also combine two integer terms. The
model supplies operation, arguments, delimiters, bounds and guard order.
The same production reader checks partial operations and admits premises.
"""

from __future__ import annotations

from uroboros.semantics import formal

from . import inquiry_schema, module_layout, project_formula

GUIDANCE = (
    "The express fields construct executable control flow under the current signature. "
    "A true refuse_when guard raises ValueError immediately, and result runs only after every guard is false. "
    "Write one typed expression per field. Each refuse_when entry is a Boolean test, checked in order. "
    "An integer comparison takes two integers. split_count(text, delimiter, limit) is the number of fields, "
    "saturated at limit plus one. When the count equals that limit, component(text, delimiter, index) "
    "can read one zero-based field. A field and a string input both have type str. "
    "ascii_decimal(string, max_digits) tests for one through max_digits ASCII digits; it returns a Boolean. "
    "Use not to negate a test. integer(string) gives its numeric value once a preceding check establishes "
    "ascii_decimal for that same string. size gives a length. The successful result has its declared type; "
    "use - or * between integer terms for arithmetic. Use single quotes around a delimiter."
)


def _alternatives(items):
    return "(" + "|".join(items) + ")"


def _call(name, *arguments):
    return name + r"\(" + " ?, ?".join(arguments) + r"\)"


def _expression(pattern):
    return {"type": "string", "pattern": "^" + pattern + "$", "x-uroboros-string-encoding": inquiry_schema.ENCODING}


def form(current: dict, result_type: str) -> dict | None:
    """Build the corrective native form when the selected result type is expressible."""
    inputs = current["inputs"]
    if not all(module_layout._name(name) for name in inputs):
        raise ValueError("project_formula:invalid_parameter")
    def names(*kinds):
        return [name for name, kind in inputs.items() if kind in kinds]

    integers = [r"-?(0|[1-9][0-9]{0,8})", *names("int")]
    booleans = names("bool")
    sequences = names("list", "tuple", "dict")
    strings = names("str")
    if strings:
        string_input = _alternatives(strings)
        delimiter = project_formula._delimiter("'")
        index = _alternatives(map(str, range(formal.MAX_PARTS)))
        limit = _alternatives(map(str, range(1, formal.MAX_PARTS + 1)))
        digits = _alternatives(map(str, range(1, formal.MAX_DIGITS + 1)))
        string_term = _alternatives([*strings, _call("component", string_input, delimiter, index)])
        integers.extend([_call("integer", string_term), _call("split_count", string_input, delimiter, limit)])
        sequences.append(string_term)
        booleans.append(_call("ascii_decimal", string_term, digits))
    if sequences:
        integers.append(_call("size", _alternatives(sequences)))
    integer = _alternatives(integers)
    comparison = integer + " ?(==|!=|<=|>=|<|>) ?" + integer
    guard = "(not )?" + _alternatives([*booleans, comparison])
    if result_type == "int":
        result = integer + r"( ?[\-*] ?" + integer + ")?"
    elif result_type == "str" and strings:
        result = string_term
    else:
        return None
    fields = {"outcome": {"enum": ["express"]},
              "refuse_when": {"type": "array", "items": _expression(guard), "minItems": 0, "maxItems": project_formula.MAX_GUARDS},
              "result": _expression(result)}
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}

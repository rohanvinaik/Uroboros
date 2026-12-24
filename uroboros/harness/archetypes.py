"""uroboros.harness.archetypes — control flow the model never writes (docs/ARCHITECTURE.md, The build, item 9).

ShortcutForge's lesson, measured there and confirmed here: a small model fills typed holes in a catalogued structure,
and never writes the structure. An archetype is a named Python body with expression holes; the contract author names
one and its parameters, and seating expands it into the function's ``ast_template``.

Frozen shapes (change only with the integrator):

form      A function entry may carry ``"archetype": {"name": <catalogue name>, "params": {<name>: <value>}}`` in place
          of an ``ast_template``. Seating expands it (``expand``) into an ``ast_template`` whose holes are ``expr``,
          whose ``results`` are the archetype's typed holes' kinds (a ``value`` hole is left out, untyped) and whose
          ``syntax`` is the archetype's; the original ``archetype`` entry is kept beside it for the record.
catalogue ``CATALOG[name] = {"doc": str, "params": {<name>: <kind>}, "source": "<Python with HOLE_<slot> names and
          {param} placeholders>", "holes": {<slot>: "<what the hole computes>"}, "results": {<slot>: <result kind>},
          "syntax": {...}}``.

A parameter's kind says what its value is and how it is written into the source (``PARAM_KINDS``). One parameter every
archetype takes besides its own: ``args``, the function's parameters in order. Without it they are the premises'
declared inputs, else the archetype's ``arg`` parameters in catalogue order. Every ``arg`` parameter names one of them,
and no name the archetype binds may be one of them. A hole's description is written with the parameters substituted
(``notes``), for the call to show beside the template.

Each hole states its result kind (``contract.RESULT_KINDS``): ``condition`` where the scaffold tests it (an ``if``),
``value`` where the scaffold returns, stores or iterates it. The kind holds the hole's root while the reply is generated
and again at fill (``contract._hole_scopes``, ``bad_reply:result_type:<hole>``), so a condition cannot be written as
arithmetic, a tuple or a text, nor as a call of a builtin or a method known to return no truth value.
"""

from __future__ import annotations

import ast
import copy
import json
import keyword
import math
import re

from . import contract

# What a parameter's value is, and how it is written where its placeholder stands.
PARAM_KINDS = {
    "arg": "one of the function's parameters, by name",
    "name": "a local the archetype binds, by name",
    "names": "the locals a loop binds, a non-empty list of names, written as a target: a, b",
    "literal": "a Python literal given as JSON (a string, number, boolean, null, or a list or object of them)",
    "rows": "a non-empty list of [key, value] pairs of JSON scalars, written as a list of tuples",
    "pattern": "a regular expression the author fixes, a string; or an object of label to expression, a finite choice",
}
_PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

_COMPARE = ["Eq", "NotEq", "Lt", "LtE", "Gt", "GtE"]
_ARITHMETIC = {
    "expr": ["Name", "Constant", "Tuple", "Subscript", "Call", "Compare", "BoolOp", "UnaryOp", "BinOp", "IfExp"],
    "operator": ["Add", "Sub", "Mult", "FloorDiv", "Mod"],
    "cmpop": _COMPARE,
    "boolop": ["And", "Or"],
    "unaryop": ["Not", "USub"],
    "expr_context": ["Load"],
}
_TEXT = {
    **_ARITHMETIC,
    "expr": [*_ARITHMETIC["expr"], "Attribute", "Slice"],
    "cmpop": [*_COMPARE, "In", "NotIn", "Is", "IsNot"],
}

CATALOG: dict = {
    "scan_merge": {
        "doc": "Validate every pair, then walk the pairs in sorted order, skipping empty ones and either widening the last "
        "merged pair or starting a new one. For merging intervals or runs into their exact cover.",
        "params": {"items": "arg", "fields": "names"},
        "source": (
            "for {fields} in {items}:\n"
            "    if HOLE_invalid:\n"
            "        raise ValueError(({fields},))\n"
            "merged = []\n"
            "for {fields} in sorted({items}):\n"
            "    if HOLE_empty:\n"
            "        continue\n"
            "    if merged and HOLE_joins:\n"
            "        merged[-1] = HOLE_extended\n"
            "    else:\n"
            "        merged.append(HOLE_fresh)\n"
            "return merged\n"
        ),
        "holes": {
            "invalid": "True when the pair ({fields}) must be refused; the guard loop raises ValueError with it",
            "empty": "True when the pair ({fields}) covers nothing and is skipped",
            "joins": "True when the pair ({fields}) overlaps or touches the last merged pair, merged[-1]",
            "extended": "the last merged pair, merged[-1], widened to cover the pair ({fields}) as well",
            "fresh": "the pair ({fields}) as a new entry of merged",
        },
        "results": {"invalid": "condition", "empty": "condition", "joins": "condition", "extended": "value", "fresh": "value"},
        "syntax": {**_ARITHMETIC, "operator": ["Add", "Sub"]},
    },
    "fold": {
        "doc": "Accumulate over the items: the accumulator starts at a fixed value, each item gives its next value, and "
        "the result is read from the last one. For sums, products, counts and running totals.",
        "params": {"items": "arg", "item": "names", "acc": "name", "initial": "literal"},
        "source": "{acc} = {initial}\nfor {item} in {items}:\n    {acc} = HOLE_step\nreturn HOLE_result\n",
        "holes": {
            "step": "the next value of {acc}, from {acc} so far and the current {item}",
            "result": "the value returned, read from the final {acc}",
        },
        "results": {"step": "value", "result": "value"},
        "syntax": _TEXT,
    },
    "filter_map": {
        "doc": "Keep the items a test admits, each written as a computed value, in the items' order.",
        "params": {"items": "arg", "item": "names"},
        "source": "kept = []\nfor {item} in {items}:\n    if HOLE_keep:\n        kept.append(HOLE_value)\nreturn kept\n",
        "holes": {
            "keep": "True when the current {item} is kept",
            "value": "what is kept for the current {item}",
        },
        "results": {"keep": "condition", "value": "value"},
        "syntax": _TEXT,
    },
    "guard_then_compute": {
        "doc": "Refuse the inputs a test names with ValueError, then return one computed value.",
        "params": {"subject": "arg"},
        "source": "if HOLE_refused:\n    raise ValueError({subject})\nreturn HOLE_result\n",
        "holes": {
            "refused": "True when the inputs must be refused; the function raises ValueError({subject})",
            "result": "the value returned for inputs that are not refused",
        },
        "results": {"refused": "condition", "result": "value"},
        "syntax": _TEXT,
    },
    "decision_table": {
        "doc": "Refuse the inputs a test names, then return the outcome of the first row of a fixed table whose edge the "
        "subject falls within, or a fixed outcome past the last row. The author fixes the rows and outcomes; the model "
        "writes only the two tests.",
        "params": {"subject": "arg", "table": "rows", "otherwise": "literal"},
        "source": (
            "if HOLE_refused:\n"
            "    raise ValueError({subject})\n"
            "for edge, outcome in {table}:\n"
            "    if HOLE_within:\n"
            "        return outcome\n"
            "return {otherwise}\n"
        ),
        "holes": {
            "refused": "True when {subject} must be refused; the function raises ValueError({subject})",
            "within": "True when {subject} falls within the row whose edge is edge, so its outcome is returned",
        },
        "results": {"refused": "condition", "within": "condition"},
        "syntax": {**_ARITHMETIC, "operator": ["Add", "Sub"]},
    },
    "search_first": {
        "doc": "Return a value computed from the first item a test admits, or a fixed value when none does.",
        "params": {"items": "arg", "item": "names", "missing": "literal"},
        "source": "for {item} in {items}:\n    if HOLE_found:\n        return HOLE_result\nreturn {missing}\n",
        "holes": {
            "found": "True when the current {item} is the one sought",
            "result": "the value returned for the first {item} found",
        },
        "results": {"found": "condition", "result": "value"},
        "syntax": _TEXT,
    },
    "regex_parse": {
        "doc": "Match the whole text against a regular expression the author fixes (or offers as a finite choice), "
        "refuse a text it does not match, and compute the result from its groups. The module must import re.",
        "params": {"text": "arg", "pattern": "pattern"},
        "source": (
            "match = re.fullmatch({pattern}, {text})\n"
            "if match is None:\n"
            "    raise ValueError({text})\n"
            "groups = match.groups()\n"
            "if HOLE_refused:\n"
            "    raise ValueError({text})\n"
            "return HOLE_result\n"
        ),
        "holes": {
            "refused": "True when a text the pattern matched must still be refused, read from groups (a tuple of str or None)",
            "result": "the value returned, computed from groups (a tuple of str or None, one for each group of the pattern)",
        },
        "results": {"refused": "condition", "result": "value"},
        "syntax": _TEXT,
    },
    "collect_mapping": {
        "doc": "Read entries into a new mapping, skipping the items a test names and refusing a key given twice with "
        "ValueError. For settings, headers and other key-value text.",
        "params": {"item": "names", "key": "name", "value": "name"},
        "source": (
            "mapping = {}\n"
            "for {item} in HOLE_lines:\n"
            "    if HOLE_skip:\n"
            "        continue\n"
            "    {key}, {value} = HOLE_entry\n"
            "    if {key} in mapping:\n"
            "        raise ValueError({key})\n"
            "    mapping[{key}] = {value}\n"
            "return mapping\n"
        ),
        "holes": {
            "lines": "the sequence of items to read, computed from the parameters",
            "skip": "True when the current {item} holds no entry and is skipped",
            "entry": "the pair ({key}, {value}) read from the current {item}",
        },
        "results": {"lines": "value", "skip": "condition", "entry": "value"},
        "syntax": _TEXT,
    },
}


def _identifier(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(contract._IDENT, value) is not None and not keyword.iskeyword(value)


def _literal(value: object) -> bool:
    if value is None or isinstance(value, str | bool | int | float):
        return not isinstance(value, float) or math.isfinite(value)
    if isinstance(value, list):
        return all(_literal(v) for v in value)
    if isinstance(value, dict):
        return all(_literal(v) for v in value.values())
    return False


def _row(row: object) -> bool:
    return isinstance(row, list) and len(row) == 2 and all(_literal(v) and not isinstance(v, list | dict) for v in row)


def _regex(value: object) -> bool:
    try:
        re.compile(value)
    except (re.error, TypeError):
        return False
    return True


def _written(kind: str, name: str, value: object) -> str | None:
    """A parameter's value as the text its placeholder becomes, or None when the value is not its kind's."""
    if kind in ("arg", "name"):
        return value if _identifier(value) else None
    if kind == "names":
        ok = isinstance(value, list) and value and all(_identifier(v) for v in value) and len(set(value)) == len(value)
        return ", ".join(value) if ok else None
    if kind == "literal":
        return repr(value) if _literal(value) else None
    if kind == "rows":
        return repr([tuple(row) for row in value]) if isinstance(value, list) and value and all(_row(r) for r in value) else None
    if kind == "pattern":
        if isinstance(value, str):
            return repr(value) if _regex(value) else None
        ok = isinstance(value, dict) and value and all(isinstance(k, str) and k and _regex(v) for k, v in value.items())
        return f"CHOICE_{name}" if ok else None
    return None


def _arguments(archetype: dict, function: dict) -> tuple:
    """The function's parameters: ``("ok", [name, ...])`` or ``(code, [])``."""
    params = archetype["params"]
    if "args" in params:
        args = params["args"]
        ok = isinstance(args, list) and all(_identifier(a) for a in args) and len(set(args)) == len(args)
        return ("ok", list(args)) if ok else ("params:bad:args", [])
    inputs = (function.get("premises") or {}).get("inputs") if isinstance(function.get("premises"), dict) else None
    if isinstance(inputs, dict) and inputs:
        return "ok", list(inputs)
    spec = CATALOG[archetype["name"]]["params"]
    args = [params[p] for p, kind in spec.items() if kind == "arg"]
    return ("ok", args) if args else ("params:missing:args", [])


def _substituted(name: str, params: dict) -> tuple:
    """The archetype's source and hole descriptions with its parameters written in: ``("ok", source, holes)`` or
    ``(code, "", {})``."""
    entry = CATALOG[name]
    spec = entry["params"]
    for param in params:
        if param not in spec and param != "args":
            return f"params:unknown:{param}", "", {}
    text: dict = {}
    for param, kind in spec.items():
        if param not in params:
            return f"params:missing:{param}", "", {}
        written = _written(kind, param, params[param])
        if written is None:
            return f"params:bad:{param}", "", {}
        text[param] = written
    for found in _PLACEHOLDER.findall(entry["source"]):
        if found not in text:
            return f"bad_source:placeholder:{found}", "", {}

    def put(source: str) -> str:
        return _PLACEHOLDER.sub(lambda m: text.get(m.group(1), m.group(0)), source)

    return "ok", put(entry["source"]), {slot: put(what) for slot, what in entry["holes"].items()}


def _slotted(value: object, marks: dict) -> object:
    """The source's JSON with each hole's and each choice's name made its slot."""
    if isinstance(value, list):
        return [_slotted(v, marks) for v in value]
    if not isinstance(value, dict):
        return value
    if value.get("_type") == "Name" and value.get("id") in marks:
        return {"$slot": marks[value["id"]]}
    return {k: _slotted(v, marks) for k, v in value.items()}


def notes(archetype: dict) -> dict:
    """Each hole's description with the archetype's parameters written in, by hole, or ``{}`` for an archetype that
    does not expand (pure): what a call shows beside the template, so the model reads what each hole computes."""
    if not isinstance(archetype, dict) or archetype.get("name") not in CATALOG or not isinstance(archetype.get("params"), dict):
        return {}
    status, _source, holes = _substituted(archetype["name"], archetype["params"])
    return holes if status == "ok" else {}


def _results_hold(results: object, holes: set, syntax: dict) -> bool:
    """Whether a catalogue entry's ``results`` give every hole one kind of ``contract.RESULT_KINDS``, each a kind some
    root can be under the entry's ``syntax`` (``contract._rootable``) (pure)."""
    if not isinstance(results, dict) or set(results) != holes:
        return False
    return all(kind in contract.RESULT_KINDS and contract._rootable(kind, syntax) for kind in results.values())


def expand(archetype: dict, function: dict) -> tuple:
    """``("expanded", ast_template)`` for a function entry's archetype, or ``(code, None)``: ``unknown:<name>`` ·
    ``params:<what>`` · ``bad_source:<why>``.

    ``params:<what>``: ``form`` (not ``{"name", "params"}``) · ``unknown:<param>`` · ``missing:<param>`` ·
    ``bad:<param>`` (not its kind's value) · ``missing:args`` (no parameter list can be found) · ``not_an_argument:<param>``
    (an ``arg`` naming no parameter) · ``clash:<name>`` (a name the archetype binds is a parameter's).
    ``bad_source:<why>``: ``placeholder:<name>`` · ``syntax`` · ``holes`` (the source's holes are not the catalogue's) ·
    ``results`` (a hole's result kind is missing, unknown, or one no root under the archetype's syntax can be:
    ``_results_hold``) · ``template`` (the expansion is not a template the contract accepts)."""
    if not isinstance(archetype, dict) or set(archetype) != {"name", "params"} or not isinstance(archetype.get("params"), dict):
        return "params:form", None
    name = archetype["name"]
    if not isinstance(name, str) or name not in CATALOG:
        return f"unknown:{name}", None
    entry, params = CATALOG[name], archetype["params"]
    status, source, _holes = _substituted(name, params)
    if status != "ok":
        return status, None
    status, args = _arguments(archetype, function if isinstance(function, dict) else {})
    if status != "ok":
        return status, None
    for param, kind in entry["params"].items():
        if kind == "arg" and params[param] not in args:
            return f"params:not_an_argument:{param}", None
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return "bad_source:syntax", None
    stored = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load)}
    clash = sorted(stored & set(args))
    if clash:
        return f"params:clash:{clash[0]}", None
    marks = {n.id: n.id.partition("_")[2] for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id.startswith(("HOLE_", "CHOICE_"))}
    holes = {mark.partition("_")[2] for mark in marks if mark.startswith("HOLE_")}
    if holes != set(entry["holes"]) or any(n.id in marks and not isinstance(n.ctx, ast.Load) for n in ast.walk(tree) if isinstance(n, ast.Name)):
        return "bad_source:holes", None
    if not _results_hold(entry.get("results"), set(entry["holes"]), entry["syntax"]):
        return "bad_source:results", None
    status, code = contract.json_from_ast(tree.body)
    if status != "ok":
        return "bad_source:syntax", None
    choices = {
        param: {label: {"_type": "Constant", "value": regex} for label, regex in params[param].items()}
        for param, kind in entry["params"].items()
        if kind == "pattern" and isinstance(params[param], dict)
    }
    template = {
        "signature": {"args": {"args": [{"arg": a} for a in args]}, "returns": None, "decorator_list": []},
        "code": _slotted(code, marks),
        "choices": choices,
        "holes": {slot: "expr" for slot in entry["holes"]},
        "results": {slot: kind for slot, kind in entry["results"].items() if kind in contract.TYPED_RESULTS},
        "syntax": copy.deepcopy(entry["syntax"]),
    }
    status, _holes, _excluded, _results = contract._template_rules(template)
    if status != "ok" or contract._expand_template(template, None)[0] != "expanded":
        return "bad_source:template", None
    return "expanded", json.loads(json.dumps(template))

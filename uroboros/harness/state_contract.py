"""Compile source-supplied receiver histories to finite, executable obligations.

derive(prose, signatures, histories=None) never observes an implementation. Each
example starts with a fresh receiver. Each step retains its public call and its
source. An absent expect leaves the return open. An exact return (including
None) or named exception belongs to the whole preceding history. Two histories
that settle the same observation differently can distinguish receiver states;
only conflicting expectations after identical prefixes contradict the contract.

The prose register accepts adjacent literal call/return rows and two-column
worked examples. A heading that is an annotated Python signature with a return
annotation and closing colon, such as ``- put(key: str) -> None:``, declares the
interface rather than a call: it must agree with the supplied signature, adds no
step and is refused (code ``declaration``) if it disagrees. A refusal caused by a
prose line carries ``source`` {"line", "text"} and names the line in its detail. Explicit histories use {"steps": [{"method", "args", optional
"kwargs", optional "expect": {"return": value} or {"raises": name}}]}.
Public calls may name a returned handle with ``capture``. A later raw step
``{action: "set_item", handle, path, value}`` compiles to ``@set_item`` and
is scoped to a preceding unique capture in that history. Actions are not
candidate methods or expectation points. A history may provide
construct={"args": [...], "kwargs": {...}} to choose initial arguments.

A call may name its event and declare a projection for its post-call boundary.
Targets are {"root": "return", "path": [...]} or
{"root": "handle", "handle": <prior capture>, "path": [...]}, with optional
paths. The relation is state, member (with item), order, precedes (with first
and second), same_identity (with other), or aliases (with targets in place
of target). A projected judgment uses {"projected": value}.

Compiler-enrolled semantic points may carry {"any_of": [OUTCOME, ...]}.
An optional "domain" lists the typed outcomes whose membership was decided.
Outside a partial domain the observer records an unavailable judgment.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import io
import json
import math
import re
import tokenize
from keyword import iskeyword

HANDLE_ACTION = "@set_item"
MAX_HANDLE_DEPTH = 16
PUBLIC_CALL_FIELDS = ("capture", "event", "projection")
_PROJECTION_FIELDS = {
    "state": {"target"}, "member": {"target", "item"}, "order": {"target"},
    "precedes": {"target", "first", "second"}, "same_identity": {"target", "other"},
    "aliases": {"targets"},
}


class _Refused(ValueError):
    def __init__(self, code, detail, origin=None):
        super().__init__(detail)
        self.code = "state_contract:" + code
        self.origin = origin  # {"line": 1-based, "text": original source line} when a prose line caused it.


def _json(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _value(value, depth=None):
    if depth is not None and depth < 0:
        raise _Refused("value", "Handle action literal exceeds the depth bound")
    nested = None if depth is None else depth - 1
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is float and math.isfinite(value):
        return value
    if type(value) is list:
        return [_value(item, nested) for item in value]
    if type(value) is dict and all(type(k) is str for k in value):
        return {key: _value(item, nested) for key, item in value.items()}
    raise _Refused("value", "Expected a finite JSON-compatible Python literal")


def step_identity(step, *, include_event=True):
    """Identify a normalized step, preserving the exact legacy three-item form."""
    identity = [step["method"], step["args"], step["kwargs"]]
    if "capture" in step:
        identity.append(step["capture"])
    fields = ("event", "projection") if include_event else ("projection",)
    annotation = {field: step[field] for field in fields if field in step}
    if annotation:
        identity.append(annotation)
    return identity


def _handle_identifier(value):
    return type(value) is str and value.isidentifier() and not iskeyword(value)


def outcome_channel(step):
    return "projected" if "projection" in step else "return"


def unencoded_return(row):
    """Recognize a returned object whose value was unavailable, including old receipts."""
    observed = row.get("observed")
    return (type(observed) is dict and set(observed) == {"unsupported_type"}
            and type(observed["unsupported_type"]) is str)


RETURN_KINDS = ("NoneType", "bool", "int", "float", "str", "list", "dict", "other")


def return_kind_refutes(kind, expected):
    """Check whether an exact return kind excludes a complete expected outcome."""
    if type(kind) is not str or kind not in RETURN_KINDS or not isinstance(expected, dict):
        return False
    if "all_of" in expected:
        return any(return_kind_refutes(kind, member) for member in expected["all_of"])
    if "any_of" in expected:
        if "domain" not in expected:
            return all(return_kind_refutes(kind, member) for member in expected["any_of"])
        return False
    return set(expected) == {"raises"} or (
        set(expected) == {"return"} and kind != type(expected["return"]).__name__
    )


def return_kind_mismatch(row, expected):
    """Prove a mismatch independently of value encoding and nominal class spelling."""
    return unencoded_return(row) and return_kind_refutes(row.get("return_kind"), expected)


def observed_verdict(row):
    """Normalize old codec failures without changing their stored wire."""
    status = row["status"]
    if unencoded_return(row) and status != "unjudged":
        expected = row.get("step", {}).get("expect")
        return "contradicted" if status == "contradicted" and return_kind_mismatch(row, expected) else "unavailable"
    return status


def capture_attested(row, step):
    """A held result can be available when its value cannot be serialized."""
    return "capture" in step and row.get("capture_event") == {
        "name": step.get("event", row["id"]), "row": row["id"], "phase": "after",
    }


def outcome_verdict(outcome, expectation):
    """Judge the exact observed channel and value on a closed or partial target."""
    if "all_of" in expectation:
        standings = {outcome_verdict(outcome, item) for item in expectation["all_of"]}
        if "contradicted" in standings:
            return "contradicted"
        return "unavailable" if "unavailable" in standings else "passed"
    key = _json(outcome)
    if "any_of" not in expectation:
        return "passed" if key == _json(expectation) else "contradicted"
    if any(key == _json(member) for member in expectation["any_of"]):
        return "passed"
    if "domain" in expectation and not any(key == _json(member) for member in expectation["domain"]):
        return "unavailable"
    return "contradicted"


def closed_outcomes(expectation):
    """The finite admissible outcomes when the expectation excludes everything else."""
    if "domain" in expectation:
        return None
    if "all_of" in expectation:
        return next((values for item in expectation["all_of"] if (values := closed_outcomes(item)) is not None), None)
    return expectation.get("any_of", [expectation])


def compatible_expectations(expectations):
    """Check joint feasibility without assigning a verdict outside a sampled domain."""
    closed = next((outcomes for item in expectations if (outcomes := closed_outcomes(item)) is not None), None)
    return closed is None or any(
        all(outcome_verdict(member, item) != "contradicted" for item in expectations) for member in closed
    )


def combine_expectations(expectations):
    """Project a conjunction without erasing the unknown sign of a partial judgment."""
    expectations = sorted(
        {_json(member): member for item in expectations for member in item.get("all_of", [item])}.items(),
    )
    expectations = [item for _, item in expectations]
    if len(expectations) == 1:
        return expectations[0]
    options = closed_outcomes(expectations[0])
    if options is not None and all(closed_outcomes(item) is not None for item in expectations):
        allowed = [member for member in options if all(outcome_verdict(member, item) == "passed" for item in expectations)]
        return allowed[0] if len(allowed) == 1 else {"any_of": allowed}
    return {"all_of": expectations}


def check_projection_outcome(value, projection):
    """Check the authored outcome sort where the operation fixes it."""
    relation = projection["relation"]
    if (
        relation in {"member", "precedes", "same_identity"} and type(value) is not bool
        or relation in {"order", "aliases"} and type(value) is not list
    ):
        raise _Refused("projection_outcome", f"Invalid outcome sort for {relation}")
    if relation == "aliases":
        next_label = 0
        if len(value) != len(projection["targets"]):
            raise _Refused("projection_outcome", "Alias partition must cover every endpoint")
        for label in value:
            if type(label) is not int or not 0 <= label <= next_label:
                raise _Refused("projection_outcome", "Alias labels follow first occurrence order")
            if label == next_label:
                next_label += 1


def _target(raw, captures):
    if type(raw) is not dict or type(raw.get("root")) is not str:
        raise _Refused("projection_target", "Expected a return or captured-handle target")
    root, path = raw["root"], raw.get("path", [])
    if (
        root not in {"return", "handle"}
        or not raw.keys() <= {"root", "path", "handle"}
        or ("handle" in raw) != (root == "handle")
        or type(path) is not list
        or len(path) > MAX_HANDLE_DEPTH
        or not all(type(key) in (int, str) for key in path)
    ):
        raise _Refused("projection_target", "Invalid bounded return or handle path")
    target = {"root": root}
    if root == "handle":
        handle = raw["handle"]
        if not _handle_identifier(handle) or handle not in captures:
            raise _Refused("projection_handle", "Projection requires a preceding capture")
        target["handle"] = handle
    if path:
        target["path"] = list(path)
    return target


def projection_targets(projection):
    if projection["relation"] == "aliases":
        return projection["targets"]
    return [projection["target"], *([projection["other"]] if "other" in projection else [])]


def check_projection(step, captures):
    """Return the canonical typed projection for this after-call boundary."""
    if "event" in step:
        event = step["event"]
        if type(event) is not str or not event.strip() or len(event) > 128:
            raise _Refused("projection_event", "Expected a bounded nonblank event name")
    if "projection" not in step:
        return None
    raw = step["projection"]
    relation = raw.get("relation") if type(raw) is dict else None
    if type(relation) is not str or relation not in _PROJECTION_FIELDS or raw.keys() != (
        {"relation"} | _PROJECTION_FIELDS[relation]
    ):
        raise _Refused("projection_relation", "Expected a supported public relation and its operands")
    projection = {"relation": relation}
    if relation == "aliases":
        targets = raw["targets"]
        if type(targets) is not list or not 2 <= len(targets) <= MAX_HANDLE_DEPTH:
            raise _Refused("projection_targets", "Expected a bounded list of alias endpoints")
        projection["targets"] = [_target(target, captures) for target in targets]
    else:
        projection["target"] = _target(raw["target"], captures)
    if relation == "same_identity":
        projection["other"] = _target(raw["other"], captures)
    for field in ("item", "first", "second"):
        if field in raw:
            projection[field] = _value(raw[field], MAX_HANDLE_DEPTH)
    return projection


def check_handle_step(step, captures, *, normalized=False):
    """Check per-history handle scope and return normalized action fields, or None for a call.

    The caller traverses in execution order and validates public calls separately.
    ``normalized=True`` also accepts the internal action wire for replay.
    """
    if not isinstance(step, dict):
        return None
    if "action" in step:
        if (
            step.keys() != {"action", "handle", "path", "value"}
            or type(step["action"]) is not str
            or step["action"] != "set_item"
        ):
            raise _Refused("handle_action", "Expected a set_item action without a call or expectation")
        handle, path, value = step["handle"], step["path"], step["value"]
    elif step.get("method") == HANDLE_ACTION:
        if (
            not normalized
            or not {"method", "args", "kwargs"} <= step.keys() <= {"method", "args", "kwargs", "source"}
            or type(step["args"]) is not list
            or len(step["args"]) != 3
            or type(step["kwargs"]) is not dict
            or step["kwargs"]
        ):
            raise _Refused("handle_action", "Invalid normalized set_item action")
        handle, path, value = step["args"]
    else:
        check_projection(step, captures)
        if "capture" in step:
            capture = step["capture"]
            if not _handle_identifier(capture) or capture in captures:
                raise _Refused("capture", "Expected a unique capture identifier in this history")
            captures.add(capture)
        return None
    if not _handle_identifier(handle) or handle not in captures:
        raise _Refused("handle_scope", "Handle action requires a preceding capture in this history")
    if (
        type(path) is not list
        or not 0 < len(path) <= MAX_HANDLE_DEPTH
        or not all(type(key) is int or type(key) is str for key in path)
    ):
        raise _Refused("handle_path", "Expected a nonempty bounded path of exact integer or string keys")
    return {"method": HANDLE_ACTION, "args": [handle, list(path), _value(value, MAX_HANDLE_DEPTH)], "kwargs": {}}


def _function(name, header):
    if not (isinstance(name, str) and name.isidentifier() and isinstance(header, str)):
        raise _Refused("signature", str(name))
    header = header.strip()
    if header.startswith("("):
        header = f"def {name}{header}"
    tree = ast.parse(header.removesuffix(":") + ":\n    pass")
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef) or tree.body[0].name != name:
        raise _Refused("signature", name)
    return tree.body[0]


def _signature(name, header):
    args = _function(name, header).args
    positional = args.posonlyargs + args.args
    if not positional:
        raise _Refused("receiver", name)
    # Bind the actual receiver separately so keyword calls cannot masquerade as
    # its implicit argument. No supplied annotation or default is executed.
    params = []
    param = inspect.Parameter
    for i, item in enumerate(positional):
        kind = param.POSITIONAL_ONLY if i < len(args.posonlyargs) else param.POSITIONAL_OR_KEYWORD
        default = param.empty if i < len(positional) - len(args.defaults) else None
        params.append(param(item.arg, kind, default=default))
    if args.vararg:
        params.append(param(args.vararg.arg, param.VAR_POSITIONAL))
    for item, default in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        params.append(param(item.arg, param.KEYWORD_ONLY, default=param.empty if default is None else None))
    if args.kwarg:
        params.append(param(args.kwarg.arg, param.VAR_KEYWORD))
    return inspect.Signature(params)


def bind_public_arguments(method, header, args, kwargs):
    """Bind a public call and read only immutable literal omitted defaults."""
    declaration = _signature(method, header)
    bound = declaration.bind(None, *args, **kwargs)
    supplied = set(bound.arguments)
    bound.apply_defaults()
    parameters = _function(method, header).args
    positional = [item.arg for item in [*parameters.posonlyargs, *parameters.args]]
    defaults = dict(zip(positional[len(positional) - len(parameters.defaults):], parameters.defaults, strict=True))
    defaults.update({item.arg: value for item, value in zip(parameters.kwonlyargs, parameters.kw_defaults, strict=True)
                     if value is not None})
    values, ungrounded = {}, set()
    for role, value in list(bound.arguments.items())[1:]:
        if role not in supplied and role in defaults:
            try:
                literal = ast.literal_eval(defaults[role])
                if type(literal) not in (type(None), str, int, float, bool):
                    raise ValueError("default_not_immutable_scalar")
                value = _value(literal)
            except (TypeError, ValueError, SyntaxError, _Refused):
                ungrounded.add(role)
                continue
        values[role] = list(value) if type(value) is tuple else value
    return values, ungrounded


def _end(text, closing):
    """Locate a top-level token without splitting strings or nested literals."""
    depth = 0
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.OP:
            continue
        depth += token.string in ("(", "[", "{")
        depth -= token.string in (")", "]", "}")
        if depth == 0 and token.string == closing:
            return token.end[1] if closing == ")" else token.start[1]
    return len(text)


def _expectation(kind, tail):
    literal = tail[: _end(tail, ";")].strip()
    if kind.lower().startswith("raise"):
        return {"raises": literal.removesuffix(".").strip("`")}
    # Python reads "2." as float but a period after a complete quoted string
    # may be sentence punctuation. Parse the actual text first.
    try:
        value = ast.literal_eval(literal.strip("`"))
    except (SyntaxError, ValueError):
        value = ast.literal_eval(literal.removesuffix(".").strip("`"))
    return {"return": value}


def _parts(args, skip):
    """Structure of a parameter list: kinds, names, default expressions (None when absent), annotation trees."""

    def note(node):
        return None if node is None else ast.dump(node)

    positional = args.posonlyargs + args.args
    parts = []
    for i, item in enumerate(positional):
        if i >= skip:
            kind = "posonly" if i < len(args.posonlyargs) else "pos"
            first = len(positional) - len(args.defaults)
            default = note(args.defaults[i - first]) if i >= first else None
            parts.append((kind, item.arg, default, note(item.annotation)))
    if args.vararg:
        parts.append(("var", args.vararg.arg, False, note(args.vararg.annotation)))
    for item, default in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        parts.append(("kw", item.arg, note(default), note(item.annotation)))
    if args.kwarg:
        parts.append(("kwvar", args.kwarg.arg, False, note(args.kwarg.annotation)))
    return parts


def _declaration(text, signatures):
    """Recognize an annotated Python signature shown as a heading, e.g. ``put(key: str) -> None:``.

    The heading must parse as a function header whose name is followed by a return annotation and a
    closing colon. A call with literal arguments never parses that way, so worked calls keep their
    meaning. Returns None when the line is not such a heading. Returns True when it agrees with the
    supplied signature (a redundant display; no history is taken from it) and refuses otherwise,
    because a declaration may neither add a method nor change the supplied interface."""
    row = text.strip()
    if row.startswith("`"):
        row = row[1:]
        row = row[:-2] + ":" if row.endswith("`:") else row.removesuffix("`") if row.endswith(":`") else row
    if not row.endswith(":") or "->" not in row or not re.match(r"[^\W\d]\w*\s*\(", row):
        return None
    try:
        tree = ast.parse("def " + row + "\n    pass")
    except SyntaxError:
        return None
    function = tree.body[0] if len(tree.body) == 1 else None
    if not isinstance(function, ast.FunctionDef) or function.returns is None:
        return None
    name = function.name
    if name not in signatures:
        raise _Refused("declaration", f"{name} is not among the supplied method signatures")
    supplied = _function(name, signatures[name])
    positional = supplied.args.posonlyargs + supplied.args.args
    receiver = positional[0].arg if positional else None
    declared = function.args.posonlyargs + function.args.args
    skip = 1 if declared and declared[0].arg == receiver else 0
    if not _compatible(_parts(function.args, skip), _parts(supplied.args, 1)):
        raise _Refused("declaration", f"{name} parameters disagree with the supplied signature")
    shown, settled = function.returns, supplied.returns
    if settled is not None and ast.dump(shown) != ast.dump(settled):
        raise _Refused("declaration", f"{name} return annotation disagrees with the supplied signature")
    return True


def _compatible(shown, settled):
    """Same parameters in the same kinds with the same default expressions; an annotation may be absent on either side."""
    return len(shown) == len(settled) and all(
        a[:3] == b[:3] and (a[3] is None or b[3] is None or a[3] == b[3]) for a, b in zip(shown, settled, strict=True)
    )


def _step(text, table, signatures=None):
    row = text.strip()
    if row.startswith("|"):
        row = row[1:].strip()
        if row.endswith("|"):
            row = row[:-1].strip()
    elif signatures and not table and _declaration(row.removeprefix("- "), signatures):
        return None  # An interface declaration, not evidence of a call.
    row = row.removeprefix("- ")
    if (
        not table
        and row.startswith("`")
        and "`" in row[1:]
        and row.partition("`")[2].partition("`")[2].lstrip().startswith(("—", "–"))
    ):
        return None  # A declaration with its prose description.
    row = row.removeprefix("`")
    if not re.match(r"^[^\W\d]\w*(?:\.[^\W\d]\w*)?\s*\(", row):
        return None
    stop = _end(row, ")")
    call, rest = row[:stop], row[stop:].removeprefix("`").strip()
    if rest.startswith("|"):
        rest = rest[1:].strip()
    elif rest.startswith(("->", "→")):
        rest = "returns " + rest.removeprefix("->").removeprefix("→").strip()
    elif not re.match(r"(?:returns?|raises?)\s", rest, re.IGNORECASE):
        if table:
            raise _Refused("example_row", text)
        return None
    node = ast.parse(call, mode="eval").body
    if not isinstance(node, ast.Call):
        raise _Refused("call", call)
    receiver = None
    if isinstance(node.func, ast.Name):
        method = node.func.id
    elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
        receiver, method = node.func.value.id, node.func.attr
    else:
        raise _Refused("call", call)
    kwargs = {}
    for kw in node.keywords:
        if kw.arg is None or kw.arg in kwargs:
            raise _Refused("arguments", call)
        kwargs[kw.arg] = ast.literal_eval(kw.value)
    step = {"method": method, "args": [ast.literal_eval(v) for v in node.args], "kwargs": kwargs}
    match = re.match(r"^(returns?|raises?)\b\s*(.*)", rest, re.IGNORECASE)
    if match:
        kind, tail = match.groups()
        step["expect"] = _expectation(kind, tail)
    return receiver, step


_HEADERS = (
    ("queries", "explanations"),
    ("call", "outcome"),
    ("call", "result"),
    ("call", "expected"),
    ("call", "returns"),
)


def _prose_step(line, lineno, table, signatures):
    """Parse one prose line; any refusal keeps its code and names the original line and text."""
    origin = {"line": lineno, "text": line}
    try:
        return _step(line, table, signatures)
    except _Refused as error:
        code, detail = error.code.removeprefix("state_contract:"), str(error)
    except (ValueError, TypeError, SyntaxError, tokenize.TokenError, RecursionError, UnicodeError) as error:
        code, detail = "syntax", str(error)
    raise _Refused(code, f"line {lineno}: {line!r}: {detail}", origin)


def _prose_histories(prose, signatures=None, *, norm_lines=()):
    result, steps = [], []
    table = False
    receiver = None
    for lineno, line in enumerate(prose.splitlines(), 1):
        parts = tuple(p.strip().lower() for p in line.strip().strip("|").split("|"))
        header = parts in _HEADERS
        if table and len(parts) == 2 and all(re.fullmatch(r":?-+:?", p) for p in parts):
            continue
        row = None if header or lineno in norm_lines else _prose_step(line, lineno, table, signatures)
        if row is None:
            if steps:
                result.append({"steps": steps})
            elif table:
                raise _Refused("example_row", f"Missing first call at line {lineno}", {"line": lineno, "text": line})
            if table and line.strip() and parts and len(parts) > 1 and not header:
                raise _Refused("example_row", f"Malformed row at line {lineno}", {"line": lineno, "text": line})
            steps, receiver, table = [], None, header
            continue
        named_receiver, step = row
        if named_receiver and receiver and named_receiver != receiver:
            raise _Refused(
                "multiple_receivers", f"Line {lineno} in a single-receiver history", {"line": lineno, "text": line}
            )
        receiver = named_receiver or receiver
        steps.append((step, {"line": lineno, "text": line}))
    if steps:
        result.append({"steps": steps})
    elif table:
        raise _Refused("example_row", "Table has no calls")
    return result


def _structured(histories):
    if not isinstance(histories, list):
        raise _Refused("histories", "Expected a list of histories")
    result = []
    for i, history in enumerate(histories):
        if (
            not isinstance(history, dict)
            or not {"steps"} <= history.keys() <= {"steps", "construct"}
            or not isinstance(history["steps"], list)
            or not history["steps"]
        ):
            raise _Refused("history", f"histories[{i}] must supply a nonempty steps list")
        entry = {"steps": [(step, {"path": f"histories[{i}].steps[{j}]"}) for j, step in enumerate(history["steps"])]}
        if "construct" in history:
            entry.update(construct=history["construct"], construct_source={"path": f"histories[{i}].construct"})
        result.append(entry)
    return result


def check_expectation(expected, step):
    """Validate a complete typed outcome or an internal finite membership judgment."""
    channel = outcome_channel(step)
    if isinstance(expected, dict) and set(expected) == {channel}:
        value = _value(expected[channel])
        if channel == "projected":
            check_projection_outcome(value, step["projection"])
        return {channel: value}
    if (isinstance(expected, dict) and set(expected) == {"raises"}
            and isinstance(expected["raises"], str) and expected["raises"].isidentifier()):
        return {"raises": expected["raises"]}
    if type(expected) is dict and expected.keys() == {"all_of"}:
        values = expected["all_of"]
        if (type(values) is not list or not 1 < len(values) <= 128
                or not all(type(member) is dict and "all_of" not in member for member in values)):
            raise _Refused("expectation", "Expected a bounded conjunction of outcome judgments")
        members = [check_expectation(member, step) for member in values]
        if not compatible_expectations(members):
            raise _Refused("conflicting_history", "Outcome judgments have no common permitted value")
        return {"all_of": members}
    if type(expected) is dict and expected.keys() in ({"any_of"}, {"any_of", "domain"}):
        members = {}
        for key, values in expected.items():
            if (type(values) is not list or not 0 < len(values) <= 128
                    or not all(type(member) is dict and set(member) in ({channel}, {"raises"}) for member in values)):
                raise _Refused("expectation", "Expected a bounded, nonempty set of typed outcomes")
            members[key] = [check_expectation(member, step) for member in values]
            if len({_json(member) for member in members[key]}) != len(values):
                raise _Refused("expectation", "Repeated typed outcome")
        if "domain" in members and not {_json(m) for m in members["any_of"]} <= {_json(m) for m in members["domain"]}:
            raise _Refused("expectation", "The judged domain must include every allowed outcome")
        return members
    raise _Refused("expectation", "Expected a complete typed outcome")


def _checked(step, origin, methods):
    if (
        not isinstance(step, dict)
        or not {"method", "args"} <= step.keys() <= {"method", "args", "kwargs", "expect", *PUBLIC_CALL_FIELDS}
    ):
        raise _Refused("step", str(origin))
    method = step["method"]
    if not isinstance(method, str) or method not in methods or method.startswith("_"):
        raise _Refused("method", f"{method} at {origin}")
    args, kwargs = _value(step["args"]), _value(step.get("kwargs", {}))
    if not isinstance(args, list) or not isinstance(kwargs, dict):
        raise _Refused("arguments", str(origin))
    try:
        methods[method].bind(object(), *args, **kwargs)
    except TypeError as error:
        raise _Refused("arguments", f"{method}: {error} at {origin}") from error
    kept = {"method": method, "args": args, "kwargs": kwargs, "source": origin}
    kept.update({field: step[field] for field in PUBLIC_CALL_FIELDS if field in step})
    if "expect" in step:
        try:
            kept["expect"] = check_expectation(step["expect"], step)
        except _Refused as error:
            raise _Refused(error.code.removeprefix("state_contract:"), str(error), origin) from error
    return kept


def _construct(history, methods):
    raw = history.get("construct", {})
    if not isinstance(raw, dict) or not raw.keys() <= {"args", "kwargs"}:
        raise _Refused("construct", "Constructor invocation must contain only args and kwargs")
    args, kwargs = _value(raw.get("args", [])), _value(raw.get("kwargs", {}))
    if not isinstance(args, list) or not isinstance(kwargs, dict):
        raise _Refused("construct", "Invalid constructor arguments")
    init = methods.get("__init__")
    if init is None:
        if args or kwargs:
            raise _Refused("constructor_undeclared", "No __init__ signature was supplied for the constructor arguments")
    else:
        try:
            init.bind(object(), *args, **kwargs)
        except TypeError as error:
            raise _Refused("constructor_arguments", str(error)) from error
    return {"args": args, "kwargs": kwargs}


_MAX_EFFECT_PREFIX = 128
_MAX_EFFECT_COMPARISONS = 16384
_MAX_EFFECT_PAIRS = 128


def _one_insert(short, long):
    """Find a single inserted call without assuming that probes are read-only."""
    for i, (left, right) in enumerate(zip(short, long, strict=False)):
        if left != right:
            return i if short[i:] == long[i + 1 :] else None
    return len(short)


def _effect_index(histories):
    """Compare exact controls differing by one call, with any common continuation."""
    probes = {}
    points = []
    omitted_long = 0
    for h, history in enumerate(histories):
        constructor = _digest(json.dumps(history.get("construct", {"args": [], "kwargs": {}})))
        prefix = ()
        for j, step in enumerate(history["steps"]):
            if j > _MAX_EFFECT_PREFIX:
                omitted_long += "expect" in step
                continue
            call = _digest(json.dumps(step_identity(step), allow_nan=False))
            if "expect" in step:
                record = (prefix, step["expect"], {"history": h, "step": j})
                probes.setdefault((constructor, call, j), []).append(record)
                points.append((constructor, call, record))
            prefix += (call,)

    effects = []
    comparisons = 0
    for constructor, call, (prefix, outcome, observed) in points:
        for shorter, other, control in probes.get((constructor, call, len(prefix) - 1), ()):
            if comparisons >= _MAX_EFFECT_COMPARISONS or len(effects) >= _MAX_EFFECT_PAIRS:
                return effects, {
                    "standing": "bounded",
                    "comparisons": comparisons,
                    "long_prefixes_omitted": omitted_long,
                }
            comparisons += 1
            if compatible_expectations((other, outcome)):
                continue
            position = _one_insert(shorter, prefix)
            if position is None:
                continue
            full = histories[observed["history"]]["steps"]
            effects.append(
                {
                    "method": full[position]["method"],
                    "observer": full[observed["step"]]["method"],
                    "action": {"history": observed["history"], "step": position},
                    "control": control,
                    "with_action": observed,
                }
            )
    return effects, {
        "standing": "bounded" if omitted_long else "examined",
        "comparisons": comparisons,
        "long_prefixes_omitted": omitted_long,
    }


def _evidence(histories, methods, signatures, *, allow_single=False, allow_unjudged=False):
    seen = {}
    first_observation = {}
    contrasts = []
    summaries = {name: {"signature": sig, "outcomes": [], "later_observations": []} for name, sig in signatures.items()}
    result = []
    for i, history in enumerate(histories):
        construct = _construct(history, methods)
        prefix = _digest(json.dumps(construct, allow_nan=False))
        steps, captures, events = [], set(), set()
        last_method = None
        for j, (proposed, origin) in enumerate(history["steps"]):
            try:
                projection = check_projection(proposed, captures) if isinstance(proposed, dict) else None
                action = check_handle_step(proposed, captures, normalized=True)
            except _Refused as error:
                raise _Refused(error.code.removeprefix("state_contract:"), f"{error} at {origin}", origin) from error
            if projection is not None:
                proposed = {**proposed, "projection": projection}
            step = _checked(proposed, origin, methods) if action is None else {**action, "source": origin}
            if "event" in step:
                if step["event"] in events:
                    raise _Refused("projection_event", "Repeated event name in this history", origin)
                events.add(step["event"])
            method = step["method"]
            # A method can observe argument dictionary order and **kwargs order.
            # Event names label evidence and do not alter the candidate's call.
            call = json.dumps(step_identity(step, include_event=False), allow_nan=False)
            prefix = _digest(prefix + call)
            if "expect" in step:
                expectation = step["expect"]
                requirements = seen.setdefault(prefix, [])
                requirements.append(expectation)
                if not compatible_expectations(requirements):
                    raise _Refused(
                        "conflicting_history", f"Different outcomes for the identical call history at {origin}", origin
                    )
                point = {"history": i, "step": j}
                summaries[method]["outcomes"].append(point)
                if last_method is not None:
                    summaries[last_method]["later_observations"].append(point)
                elif "construct" in history and "__init__" in methods:
                    summaries["__init__"]["later_observations"].append(point)
                prior = first_observation.setdefault(call, (expectation, point))
                if not compatible_expectations((prior[0], expectation)):
                    contrasts.append({"observer": method, "first": prior[1], "second": point})
            if action is None:
                last_method = method
            steps.append(step)
        entry = {"steps": steps}
        if "construct" in history:
            entry.update(construct=construct, construct_source=history["construct_source"])
        result.append(entry)
    if not seen and not allow_unjudged:
        raise _Refused("no_evidence", "No call had an explicit expected return or exception")
    if not allow_single and not any(m["later_observations"] for m in summaries.values()):
        raise _Refused("no_cross_call_observation", "No specified outcome follows an earlier call on the same receiver")
    effects, search = _effect_index(result)
    return {
        "histories": result,
        "methods": summaries,
        "distinguishable_histories": contrasts,
        "observable_effects": effects,
        "effect_search": search,
    }


def derive(prose: str, signatures: dict[str, str], histories: list | None = None, *, norm_lines=(),
           allow_single=False) -> dict:
    """Return ready evidence with source identity, or a named refusal with no runnable histories."""
    try:
        if not isinstance(prose, str) or not isinstance(signatures, dict) or not signatures:
            raise _Refused("inputs", "Expected prose and declared method signatures")
        methods = {name: _signature(name, sig) for name, sig in signatures.items()}
        examples = _prose_histories(prose, signatures, norm_lines=norm_lines)
        if histories is not None:
            examples.extend(_structured(histories))
        evidence = _evidence(examples, methods, signatures, allow_single=allow_single)
        return {
            "outcome": "ready",
            "code": "state_contract:ready",
            "scope": "specified_receiver_histories",
            "basis": _digest(json.dumps([prose, signatures, histories], ensure_ascii=True, allow_nan=False)),
            **evidence,
        }
    except _Refused as error:
        code, detail, origin = error.code, str(error), error.origin
    except (ValueError, TypeError, SyntaxError, tokenize.TokenError, RecursionError, UnicodeError) as error:
        code, detail, origin = "state_contract:syntax", str(error), None
    refusal = {"outcome": "refused", "code": code, "detail": detail, "histories": []}
    if origin:
        refusal["source"] = origin
    return refusal

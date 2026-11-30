"""Typed wire for supplied-class construction (receiver AST v2).

plan projects a routing decision onto source/basis-bound slots. decode accepts
only the contract JSON AST grammar, never writer source. The incumbent owns
method headers, site paths, and all subtrees outside the filled slots. The
ordinary interface compiler still admits imports, signatures and the whole patch.
Schema identity preserves member order in v2 because the native grammar uses it.
The archived v1 schema and digest are used only to verify recorded requests.
call_slot and node_at locate one exact Call occurrence by span and path. A
checked_call_obstruction warrant opens its owning method's bodies as routing
evidence only; decode adds no syntax refusal, so every changed body is measured.
For checked_receiver_reasoning, the selected alternative sets required_bodies.
Decode enforces AST changes in those bodies. Exact checked rejections apply to
the assembled AST on their current source and basis across all wire forms.
"""

import ast
import hashlib
import json
import math
import re

from . import contract, interface_shape

EXCLUDE = (*contract.BODY_EXCLUDES, "ClassDef", "Global")
SITE_EXCLUDE = (*EXCLUDE, "NamedExpr")
EXCLUSION_WIRE_PREFIX = "Exclude these assembled module AST SHA-256 digests "


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)


def source_ast_sha256(source):
    return _sha(ast.dump(ast.parse(source, type_comments=True)))


def schema_sha256(schema):
    return _sha(json.dumps(schema, ensure_ascii=True, allow_nan=False))


def archived_v1_schema(plan):
    """Reconstruct the original schema for verification of a v1 receipt."""
    schema = plan["schema"]
    properties = schema["properties"]
    if "helpers" not in properties:
        return schema
    body = properties["bodies"]
    legacy_bodies = {"type": body["type"], "minProperties": 1, **body}
    legacy = {**schema, "properties": {**properties, "bodies": legacy_bodies}}
    del legacy["required"]
    legacy["anyOf"] = [{"required": ["bodies"]}, {"required": ["helpers"]}]
    return legacy


def archived_v1_schema_sha256(schema):
    return _sha(_json(schema))


def _paths(value, path=()):
    yield path, value
    if isinstance(value, ast.AST):
        for field, child in ast.iter_fields(value):
            yield from _paths(child, (*path, field))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _paths(child, (*path, index))


def _path(parts):
    return "$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in parts)


def _location(node):
    return node.lineno, node.col_offset, node.end_lineno, node.end_col_offset


def binding_slot(body, site):
    """Identify precisely one load, not a group of loads sharing its spelling."""
    location = tuple(site.get(k) for k in ("line", "column", "end_line", "end_column"))
    matches = [
        {"path": list(path), "incumbent": contract.json_from_ast(node)[1]}
        for path, node in _paths(body)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
        and node.id == site.get("name") and _location(node) == location
    ]
    return matches[0] if len(matches) == 1 else None


def call_slot(body, site):
    """Identify precisely one Call by its exact PEP 657 span, never by callee spelling."""
    location = tuple(site.get(k) for k in ("line", "column", "end_line", "end_column"))
    matches = [
        {"path": list(path), "incumbent": contract.json_from_ast(node)[1]}
        for path, node in _paths(body)
        if isinstance(node, ast.Call) and _location(node) == location
    ]
    return matches[0] if len(matches) == 1 else None


def member_slot(method, site):
    """Match a direct receiver member load at an authenticated bytecode span."""
    args = method.args.posonlyargs + method.args.args
    if not args:
        return None
    location = tuple(site.get(k) for k in ("line", "column", "end_line", "end_column"))
    matches = [
        {"path": list(path), "incumbent": contract.json_from_ast(node)[1]}
        for path, node in _paths(method.body)
        if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load)
        and isinstance(node.value, ast.Name) and node.value.id == args[0].arg
        and node.attr == site.get("name") and _location(node) == location
    ]
    return matches[0] if len(matches) == 1 else None


def node_at(body, path):
    """Return the node at a structural path, or None when the path is absent."""
    wanted = tuple(path)
    return next((node for found, node in _paths(body) if found == wanted), None)


def _reachable(defs, properties):
    """Send one reachable grammar, not a copy per method or unreachable constructors."""
    found = {}

    def visit(value):
        if isinstance(value, dict):
            if ref := value.get("$ref"):
                name = ref.removeprefix("#/$defs/")
                if name not in found:
                    found[name] = defs[name]
                    visit(found[name])
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(properties)
    return found


def plan(frame, source, routing, basis, *, exclusions=None):
    """Open all known bodies coherently, or project the given scope/site; no text fallback."""
    shape = interface_shape._shape(frame["source"], source, frame["module"], frame.get("methods"))
    fixed = interface_shape._fixed_methods(shape)
    digest = _sha(source)
    warrant = routing.get("warrant", {}) if routing else {}
    if routing is not None:
        contrast = warrant.get("state_contrast", {})
        if (routing.get("source_sha256") != digest or routing.get("behavior_basis") != basis
                or warrant.get("source_sha256", digest) != digest
                or warrant.get("behavior_basis", basis) != basis
                or contrast.get("behavior_basis", basis) != basis
                or contrast.get("incumbent", {}).get("source_sha256", digest) != digest):
            raise _Refused("stale_scope", "The routing scope is from a different source or observation basis.")
    scope = (list(routing.get("scope") or [routing.get("method")]) if routing else
             [*(["__init__"] if "__init__" in fixed else []), *(name for name in fixed if name != "__init__")])
    if not scope or len(set(scope)) != len(scope) or not set(scope) <= fixed.keys():
        raise _Refused("stale_scope", "The routing scope does not name current editable method headers.")
    headers = {name: interface_shape._signature(fixed[name]) for name in scope}
    if routing and (routing.get("fixed_headers", headers) != headers
                    or routing.get("signature", next(iter(headers.values()))) != next(iter(headers.values()))):
        raise _Refused("stale_scope", "The routing declarations do not match the compiler headers.")
    site = None
    if warrant.get("type") == "checked_binding_prerequisite":
        site = warrant.get("slot")
        incumbent = shape.current.get(scope[0])
        if (len(scope) != 1 or warrant.get("method") != scope[0] or incumbent is None
                or not site or binding_slot(incumbent.body, warrant.get("site", {})) != site
                or not warrant.get("observation_sha256") or not warrant.get("observer_sha256")):
            raise _Refused("site", "The route does not attest a current exact Name load and observation.")
    if warrant.get("type") == "checked_call_obstruction":
        blocked = warrant.get("blocked_call", {})
        incumbent = shape.current.get(scope[0])
        call = node_at(incumbent.body, blocked.get("path", ())) if incumbent else None
        if (len(scope) != 1 or warrant.get("method") != scope[0] or not isinstance(call, ast.Call)
                or contract.json_from_ast(call)[1] != warrant.get("incumbent_call")
                or warrant.get("proof", {}).get("support_sha256") != _sha(frame["source"])
                or not warrant.get("observer_sha256")):
            raise _Refused("scope", "The checked call obstruction does not match the current method and support.")
    required_bodies = _reasoning_bodies(warrant, scope, digest, basis)
    if warrant.get("type") == "checked_receiver_reasoning":
        site = _reasoning_site(warrant, scope, shape.current)
    if exclusions is None:
        known = warrant.get("propagation", {}).get("exclusions", {})
        exclusions = [{"id": key, **item} for key, item in known.items()
                      if item["source_sha256"] == digest
                      and item["context"]["behavior_basis"] == basis
                      and item["baseline_observation"] == warrant.get("observation_sha256")]
    excluded = _checked_exclusions(exclusions, digest, basis)
    helpers = routing is None
    body = {"type": "array", "items": {"$ref": "#/$defs/stmt"}, "minItems": 1}
    if site is not None:
        required = "replacement"
        properties = {required: {"$ref": "#/$defs/expr"}}
        direction = (f"Replace only {scope[0]}.body{_path(site['path'])[1:]} with one expression node. "
                     "The failed lookup does not determine its intended value. All other statements stay fixed.")
        example = {"replacement": {"_type": "Constant", "value": 0}}
    else:
        required = "bodies"
        properties = {
            required: {"type": "object", "minProperties": 1, "additionalProperties": False,
                       "properties": dict.fromkeys(scope, body)},
            "imports": {"type": "array", "items": contract._fill_import_schema()},
        }
        direction = ("Include bodies and fill it by method name with nonempty statement arrays. "
                     "Use the fixed-header order for any methods you fill. Omitted methods stay unchanged. "
                     "Coordinate edits in one candidate. Put new imports in the module imports array only. "
                     "Do not put public or existing method declarations inside a body.")
        example = {"bodies": {scope[0]: [{"_type": "Pass"}]}}
        if required_bodies:
            properties["bodies"]["required"] = required_bodies
            direction += (" Change each required method body: " + ", ".join(required_bodies) + ".")
            example = None
        if helpers:
            properties["helpers"] = {"type": "array", "items": {"$ref": "#/$defs/FunctionDef"}, "minItems": 1}
            del properties["bodies"]["minProperties"]
            direction += (" New class helpers, if needed, go in helpers as FunctionDef nodes."
                          " For a helper-only edit include an empty bodies object.")
    schema = {"type": "object", "required": [required], "properties": properties, "additionalProperties": False,
              "$defs": _reachable(contract.grammar_defs(SITE_EXCLUDE if site is not None else EXCLUDE), properties)}
    if excluded:
        direction += (" The assembled class must differ from each checked rejected module AST. "
                      "A different AST serialization has the same construction standing.")
    exclusion_line = (EXCLUSION_WIRE_PREFIX + ", ".join(sorted({item["ast_sha256"] for item in excluded})) + "\n"
                      if excluded else "")
    return {
        "source_sha256": digest, "behavior_basis": basis, "scope": scope, "headers": headers,
        "site": site, "warrant": warrant, "schema": schema, "required_bodies": required_bodies,
        "exclusions": excluded,
        "instruction": (
            "Return only JSON AST slots conforming to the schema, not Python source. " + direction
            + (" Reply shape example only: " + json.dumps(example, ensure_ascii=True) + "." if example else "")
            + " The compiler owns headers and layout. Preserve prior behavior.\n" + exclusion_line + "Fixed headers:\n"
            + "\n".join(headers.values())
        ),
    }


def exclusion_wire_digests(instruction):
    """Read the exact AST exclusions printed in a typed writer's system message."""
    return tuple(digest for line in instruction.splitlines() if line.startswith(EXCLUSION_WIRE_PREFIX)
                 for digest in line.removeprefix(EXCLUSION_WIRE_PREFIX).split(", "))


def _checked_exclusions(exclusions, source, basis):
    held = []
    for item in exclusions:
        content = {k: v for k, v in item.items() if k != "id"}
        expected = _sha(json.dumps(content, sort_keys=True, ensure_ascii=False))
        if (item.get("id") != expected or item.get("source_sha256") != source
                or item.get("context", {}).get("behavior_basis") != basis
                or not re.fullmatch(r"[0-9a-f]{64}", item.get("ast_sha256", ""))):
            raise _Refused("stale_exclusion", "The exact rejection is from a different source or observation basis.")
        held.append(item)
    return held


def _reasoning_bodies(warrant, scope, source, basis):
    if warrant.get("type") != "checked_receiver_reasoning":
        return []
    selected = warrant.get("selected") or {}
    required = selected.get("required_bodies", [])
    decision = {key: value for key, value in warrant.items() if key != "decision_sha256"}
    expected_digest = _sha(json.dumps(decision, sort_keys=True, ensure_ascii=False))
    if (warrant.get("decision_sha256") != expected_digest or not (required or selected.get("replacement"))
            or selected.get("standing") != "eligible" or selected.get("scope") != scope
            or not set(required) <= set(scope) or len(required) != len(set(required))
            or warrant.get("source_sha256") != source or warrant.get("behavior_basis") != basis):
        raise _Refused("scope", "The checked reasoning receipt does not attest these current body requirements.")
    return list(required)


def _reasoning_site(warrant, scope, current):
    replacement = (warrant.get("selected") or {}).get("replacement")
    if replacement is None:
        return None
    slot, site = replacement["slot"], replacement["site"]
    method = current.get(scope[0])
    if len(scope) != 1 or method is None or member_slot(method, site) != slot:
        raise _Refused("site", "The checked member load does not match the current exact AST slot.")
    return slot


class _Refused(ValueError):
    def __init__(self, code, detail, **evidence):
        super().__init__(detail)
        self.receipt = {"outcome": "refused", "code": "construction:" + code, "detail": detail, **evidence}


def _fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON fields.")
    return result


def _number(text):
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("Non-finite JSON number.")
    return number


def _at(value, path):
    for part in path:
        value = value[int(part[1:-1])] if part.startswith("[") else value[part[1:]]
    return value


def _node(value, kind, count, cell, method=None, *, exclude=EXCLUDE):
    verdict, node = contract.ast_from_json(value, kind, count, exclude)
    if verdict != "ok":
        suffix = verdict.removeprefix("bad:$")
        try:
            invalid = _at(value, re.findall(r"\[\d+\]|\.\w+", suffix))
        except (IndexError, KeyError, TypeError):
            invalid = None
        category = invalid.get("_type") if isinstance(invalid, dict) else None
        site = {"method": method, "cell": cell, "path": cell + suffix, "category": category}
        if category in exclude:
            raise _Refused("declaration", "Remove the forbidden node; imports belong in the module imports slot.", site=site)
        if count == "+" and value == []:
            raise _Refused("missing_body", "Fill the body with at least one typed statement, or omit the method.", site=site)
        if isinstance(category, str):
            raise _Refused("illegal_node", "Use an admitted constructor for the node kind at this path.", site=site)
        raise _Refused("payload", "Fill the indicated path with the schema's typed node, not source text.", site=site)
    return node


def _declarations(method, statements, reserved, cell):
    for path, node in _paths(statements):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or node.name not in reserved:
            continue
        # A lexical zero-arg/helper signature is not a class header, even
        # if it happens to share the public name.
        fn = reserved[node.name]
        args, known = node.args.posonlyargs + node.args.args, fn.args.posonlyargs + fn.args.args
        if args and args[0].arg in {known[0].arg, "self", "cls"}:
            raise _Refused("declaration", "Fill that method's own body slot; do not nest a class method header.",
                           site={"method": method, "cell": cell, "path": cell + _path(path)[1:],
                                 "category": type(node).__name__, "name": node.name})


def _site_fill(source, plan, value):
    method, = plan["scope"]
    _, cls = interface_shape._module(source)
    fn = interface_shape._members(cls, interface=False)[method]
    warrant = plan["warrant"]
    slot = plan["site"]
    if warrant.get("type") == "checked_receiver_reasoning":
        matched = _reasoning_site(warrant, plan["scope"], {method: fn})
    else:
        matched = (binding_slot(fn.body, warrant["site"])
                   if warrant.get("slot") == slot and warrant.get("method") == method else None)
    if (slot != matched or warrant.get("source_sha256") != plan["source_sha256"]
            or warrant.get("behavior_basis") != plan["behavior_basis"]):
        raise _Refused("site", "The path or incumbent expression no longer matches the checked lookup.")
    replacement = _node(value, "expr", "", "$.replacement", method, exclude=SITE_EXCLUDE)
    if contract.json_from_ast(replacement)[1] == slot["incumbent"]:
        raise _Refused("no_op", "The replacement is unchanged. Supply a different expression.")
    _graft(fn.body, slot["path"], replacement)
    return {method: fn.body}


def _graft(parent, path, replacement):
    *parts, last = path
    for part in parts:
        parent = parent[part] if isinstance(part, int) else getattr(parent, part)
    if isinstance(last, int):
        parent[last] = replacement
    else:
        setattr(parent, last, replacement)


def same_outside_slot(before, after, method, slot):
    """Attest a trial has changed exactly inside the old expression path."""
    try:
        left, cls_a = interface_shape._module(before)
        right, cls_b = interface_shape._module(after)
        a, b = (interface_shape._members(cls, interface=False)[method].body for cls in (cls_a, cls_b))
        path = tuple(slot["path"])
        old = next(node for p, node in _paths(a) if p == path)
        new = next(node for p, node in _paths(b) if p == path)
        if (not isinstance(new, ast.expr) or ast.dump(old) == ast.dump(new)
                or contract.json_from_ast(old)[1] != slot["incumbent"]):
            return False
        _graft(b, path, old)
        return ast.dump(left) == ast.dump(right)
    except (KeyError, StopIteration, ValueError, SyntaxError, interface_shape._Refusal):
        return False


def _cells(data, source, plan):
    properties = plan["schema"]["properties"]
    if not isinstance(data, dict):
        raise _Refused("payload", "Supply one JSON object of typed slots.")
    if extra := data.keys() - properties.keys():
        raise _Refused("scope", "Slots outside the construction: " + ", ".join(sorted(extra)))
    if plan["site"] is not None:
        if "replacement" not in data:
            raise _Refused("missing_site", "Supply the typed replacement expression.")
        return _site_fill(source, plan, data["replacement"]), [], []
    cells = data.get("bodies", {})
    if "bodies" not in data or (cells == {} and "helpers" not in data):
        raise _Refused("missing_body", "Include bodies and supply at least one method body or class helper.")
    if not isinstance(cells, dict):
        raise _Refused("payload", "Bodies must be an object keyed by method name.", site={"path": "$.bodies"})
    if extra := cells.keys() - set(plan["scope"]):
        raise _Refused("scope", "Methods outside the construction: " + ", ".join(sorted(extra)))
    required = plan["schema"]["properties"]["bodies"].get("required", ())
    if missing := set(required) - cells.keys():
        raise _Refused("missing_body", "Fill the required method bodies: " + ", ".join(sorted(missing)))
    bodies = {name: _node(cells[name], "stmt", "+", f"$.bodies.{name}", name) for name in plan["scope"] if name in cells}
    helpers = _node(data["helpers"], "stmt", "+", "$.helpers") if "helpers" in data else []
    return bodies, _imports(data.get("imports", [])), helpers


def _check_required_changes(shape, bodies, required):
    for name in required:
        member = shape.current.get(name)
        if member is not None and [ast.dump(node) for node in bodies[name]] == [ast.dump(node) for node in member.body]:
            raise _Refused("unchanged_required_body", "Change the AST of the required method body.", method=name)


def _check_declarations(shape, bodies, imports, helpers):
    reserved = {**shape.public, **shape.current}
    for index, helper in enumerate(helpers):
        cell = {"cell": "$.helpers", "path": f"$.helpers[{index}]"}
        if not isinstance(helper, ast.FunctionDef) or helper.name in reserved:
            raise _Refused("declaration", "Helpers must be new class-level instance FunctionDef nodes.",
                           site=cell)
        if not (helper.args.posonlyargs or helper.args.args):
            raise _Refused("declaration", "A class helper needs an instance parameter.", site=cell)
        reserved[helper.name] = helper
    for name, statements in bodies.items():
        _declarations(name, statements, reserved, f"$.bodies.{name}")
    for index, helper in enumerate(helpers):
        _declarations(helper.name, helper.body, reserved, f"$.helpers[{index}].body")
    for index, node in enumerate(imports):
        if (reason := contract._import_verdict(node, "", set())) != "ok":
            raise _Refused("imports", "Choose a module or named member admitted by the imports schema.",
                           site={"cell": "$.imports", "path": f"$.imports[{index}]"}, reason=reason)


def _imports(values):
    imports = _node(values, "stmt", "*", "$.imports", exclude=())
    for index, node in enumerate(imports):
        site = {"cell": "$.imports", "path": f"$.imports[{index}]"}
        if (not isinstance(node, (ast.Import, ast.ImportFrom)) or not node.names
                or isinstance(node, ast.ImportFrom) and (node.module is None or any("." in a.name for a in node.names))):
            raise _Refused("payload", "Use only typed module imports here.", site=site)
        if isinstance(node, ast.ImportFrom) and node.level is None:
            node.level = 0
    return imports


def decode(frame, source, raw, plan, *, basis):
    """Validate the exact slots, graft atomically and distinguish AST no-op from malformed fill."""
    proposal = _sha(raw)
    try:
        if _sha(source) != plan["source_sha256"]:
            raise _Refused("source", "Construction is for a different source.")
        if not basis or basis != plan["behavior_basis"]:
            raise _Refused("basis", "Construction is for a different observation basis.")
        try:
            data = json.loads(raw, object_pairs_hook=_fields, parse_float=_number, parse_constant=_number)
            proposal = _sha(_json(data))
        except ValueError as error:
            raise _Refused("payload", "Supply raw JSON AST, not Python source or a fenced block. " + str(error)) from None
        shape = interface_shape._shape(frame["source"], source, frame["module"], frame.get("methods"))
        fixed = interface_shape._fixed_methods(shape)
        if plan["headers"] != {n: interface_shape._signature(fixed[n]) for n in plan["scope"]}:
            raise _Refused("scope", "The declared scope does not match the compiler headers.")
        required = _reasoning_bodies(plan["warrant"], plan["scope"], plan["source_sha256"], basis)
        if (plan["warrant"].get("type") == "checked_receiver_reasoning"
                and plan["site"] != _reasoning_site(plan["warrant"], plan["scope"], shape.current)):
            raise _Refused("site", "The wire does not attest the current checked member slot.")
        exclusions = _checked_exclusions(plan.get("exclusions", ()), plan["source_sha256"], basis)
        if required != plan.get("required_bodies", []):
            raise _Refused("scope", "The wire does not attest the required method bodies.")
        bodies, imports, helpers = _cells(data, source, plan)
        proposal = _sha(_json({"bodies": {n: contract.json_from_ast(b)[1] for n, b in bodies.items()},
                               "imports": contract.json_from_ast(imports)[1],
                               "helpers": contract.json_from_ast(helpers)[1]}))
        if plan["site"] is None:
            if set(required) - bodies.keys():
                raise _Refused("missing_body", "Fill all required method bodies.")
            _check_required_changes(shape, bodies, required)
            _check_declarations(shape, bodies, imports, helpers)
        patch = interface_shape.apply_bodies(frame["source"], source, frame["module"], bodies, imports,
                                             frame.get("methods"), helpers=helpers, diagnostic_cells=True)
        if patch["outcome"] == "written":
            normalized = source_ast_sha256(patch["source"])
            if normalized == _sha(ast.dump(shape.tree)):
                proposal = normalized
                raise _Refused("no_op", "The filled module has the incumbent AST. Change the implicated subtree.")
            matches = [item["id"] for item in exclusions if normalized == item["ast_sha256"]]
            legacy_rejection = (required and "propagation" not in plan["warrant"]
                                and normalized == plan["warrant"]["rejected_ast_sha256"])
            if matches or legacy_rejection:
                proposal = normalized
                raise _Refused("checked_rejected_ast", "This fill reproduces the exact checked rejected source AST.",
                               exclusion_ids=matches)
        return {**patch, "proposal_sha256": proposal}
    except _Refused as error:
        return {**error.receipt, "proposal_sha256": proposal}
    except (KeyError, TypeError, ValueError, RecursionError, SyntaxError, OverflowError, interface_shape._Refusal) as error:
        return {"outcome": "refused", "code": "construction:payload", "detail": str(error), "proposal_sha256": proposal}

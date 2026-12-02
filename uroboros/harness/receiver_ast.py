"""Scoped AST construction for supplied-class builds.

plan projects a routing decision onto source/basis-bound slots. Compact cells
lower to the same checked AST as the recorded v1/v2/v3 grammar. The incumbent owns
method headers, site paths, and all subtrees outside the filled slots. The
ordinary interface compiler still admits imports, signatures and the whole patch.
Live broad Python replies pass ordered definitions to that compiler. Scoped
body strings and exact expressions retain their compiler-owned boundaries.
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
import difflib
import hashlib
import json
import math
import re
from functools import partial

from . import (
    contract,
    interface_shape,
    method_construction,
    receiver_cells,
    receiver_constituents,
    receiver_python,
    receiver_repair_move,
)

EXCLUDE = (*contract.BODY_EXCLUDES, "ClassDef", "Global")
SITE_EXCLUDE = (*EXCLUDE, "NamedExpr")
EXCLUSION_WIRE_PREFIX = "Exclude these assembled module AST SHA-256 digests "
COMPACT_VERSION = 5
PYTHON_VERSION = 6
CURRENT_VERSION = 7
OPCODE_VERSION = 4
LEAF_VERSION = 3
ARCHIVED_VERSION = 2
ARCHIVED_VERSIONS = (ARCHIVED_VERSION, LEAF_VERSION, OPCODE_VERSION, COMPACT_VERSION)
RECORDED_VERSIONS = (*ARCHIVED_VERSIONS, PYTHON_VERSION)
INLINE_POLICY = "receiver_inline_compound/1"
PUBLIC_LAYOUT = "receiver_python_patch_layout/1"
_CELL_PATH = re.compile(r"\.([^.[\]]+)|\[([0-9]+)\]")


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)


def source_ast_sha256(source):
    return _sha(ast.dump(ast.parse(source, type_comments=True)))


def realization_diff(retained, rejected):
    """Display the exact assembled edit with canonicalized Python spelling."""
    sources = [ast.unparse(ast.parse(source, type_comments=True)).splitlines()
               for source in (retained, rejected)]
    if sources[0] == sources[1]:
        # AST metadata such as type-ignore line numbers can differ after the same display.
        sources = [retained.splitlines(), rejected.splitlines()]
    return "\n".join(difflib.unified_diff(*sources, "retained", "rejected", lineterm=""))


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


def plan(frame, source, routing, basis, *, exclusions=None, version=COMPACT_VERSION, body_text=True,
         public_layout=True):
    """Project current authority into named AST cells or reconstruct an archived wire."""
    if version not in (*RECORDED_VERSIONS, CURRENT_VERSION):
        raise ValueError("Unknown receiver AST version.")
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
    lookup = warrant.get("type") == "checked_binding_prerequisite"
    if lookup:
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
    compact = version >= LEAF_VERSION
    fixed_import = _fixed_import(frame, source, scope, warrant, basis) if compact else None
    if compact and routing and routing.get("fixed_module_import", fixed_import) != fixed_import:
        raise _Refused("imports", "The supplied module binding lacks its exact refusal warrant.")
    if version == CURRENT_VERSION:
        live = {"source_sha256": digest, "behavior_basis": basis, "scope": scope, "headers": headers,
                "site": site, "warrant": warrant, "required_bodies": required_bodies, "exclusions": excluded,
                "version": version, **({"fixed_module_import": fixed_import} if fixed_import else {})}
        return _live_plan(source, shape.target.name, live, helpers=helpers, body_text=body_text,
                          public_layout=public_layout)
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
        if fixed_import:
            del properties["imports"]
    schema = {"type": "object", "required": [required], "properties": properties, "additionalProperties": False}
    if compact:
        options = {"helpers": helpers, "site": site is not None, "binding": lookup}
        schema = (receiver_constituents.schema(schema, **options) if version >= COMPACT_VERSION
                  else receiver_cells.schema(schema, **options, closed=version == OPCODE_VERSION))
        direction, example = _compact_direction(scope, site, warrant, required_bodies, helpers, fixed_import,
                                                min(version, COMPACT_VERSION))
        prefix = "Return raw JSON for these receiver AST cells. "
    else:
        schema["$defs"] = _reachable(contract.grammar_defs(SITE_EXCLUDE if site is not None else EXCLUDE), properties)
        prefix = "Return only JSON AST slots conforming to the schema, not Python source. "
    if version == PYTHON_VERSION and site is None:
        schema = {"wire": "python-methods/1", "methods": scope, "required": required_bodies,
                  "helpers": helpers, "imports": not fixed_import}
        prefix = "Implement Python instance methods for a supplied class. "
        direction = (
            "Return only the complete Python definitions of the new or changed methods, optionally in one Python code block. "
            "Keep the declared parameter names and signatures. "
            "The compiler keeps methods you omit. Choose the representation yourself and implement the general "
            "requirements for arbitrary valid inputs. Omit the class wrapper, outer declarations and tests."
        )
        if helpers:
            direction += " You may define new instance helper methods."
        else:
            direction += " Define only these methods: " + ", ".join(scope) + "."
        if fixed_import:
            direction += " The editor supplies this binding at module scope: " + fixed_import["statement"] + "."
        else:
            direction += " Put any new imports above the methods."
        if required_bodies:
            direction += " Change these required method bodies: " + ", ".join(required_bodies) + "."
    if excluded:
        direction += (" The assembled class must differ from each checked rejected module AST. "
                      "A different AST serialization has the same construction standing.")
    exclusion_line = (EXCLUSION_WIRE_PREFIX + ", ".join(sorted({item["ast_sha256"] for item in excluded})) + "\n"
                      if excluded else "")
    return {
        "source_sha256": digest, "behavior_basis": basis, "scope": scope, "headers": headers,
        "site": site, "warrant": warrant, "schema": schema, "required_bodies": required_bodies,
        "exclusions": excluded,
        "version": version,
        **({"fixed_module_import": fixed_import} if fixed_import else {}),
        "instruction": (
            prefix + direction
            + (" Reply shape example only: " + json.dumps(example, ensure_ascii=True) + "." if example else "")
            + " The compiler owns headers and layout. Preserve prior behavior.\n" + exclusion_line + "Fixed headers:\n"
            + "\n".join(headers.values())
        ),
    }


def _live_plan(source, class_name, plan, *, helpers, body_text, public_layout):
    scope, headers, site = (plan[key] for key in ("scope", "headers", "site"))
    if site is not None:
        expression = "Return one Python expression for the highlighted expression in " + scope[0] + "."
        return {**plan, "schema": {"wire": "python-expression/1"}, "instruction": expression}
    fixed_import = plan.get("fixed_module_import")
    required = plan["required_bodies"]
    schema = {"wire": "python-methods/1", "methods": scope, "required": required,
              "helpers": helpers, "imports": not fixed_import}
    if public_layout:
        plan = {**plan, "layout_policy": PUBLIC_LAYOUT}
        schema["layout_policy"] = PUBLIC_LAYOUT
    warrant = plan["warrant"]
    if body_text and not (helpers or fixed_import or required) and (
        warrant.get("type") in {None, "semantic_epoch", "same_method_checked_mixed"}
        or warrant.get("blocked_question_prerequisite") is not None
    ):
        body = receiver_repair_move.prepare_scope(source, {"class_name": class_name, "signatures": headers},
                                                  scope, warrant=warrant, use_declaration=True)
        if body is not None:
            return {**plan, "schema": {**schema, "body_schema": body["schema"]},
                    "body_plan": body, "instruction": body["instruction"]}
    instruction = ("Return one Python code block containing complete definitions of the new or changed methods. "
                   "Keep declared signatures. Omitted methods stay as they are.")
    if helpers:
        instruction += " Include __init__ or instance helpers when needed. Choose the representation yourself."
    else:
        instruction += " Define only these methods: " + ", ".join(scope) + "."
    if required:
        instruction += " Change these required method bodies: " + ", ".join(required) + "."
    if fixed_import:
        instruction += " The editor supplies " + fixed_import["statement"] + " at module scope."
    return {**plan, "schema": schema, "instruction": instruction}


def python_surface(plan):
    return plan["version"] >= PYTHON_VERSION and plan["site"] is None


def response_schema(plan):
    """Return the actual backend format; the Python wire descriptor remains in the receipt."""
    if plan["version"] == CURRENT_VERSION:
        return plan["schema"].get("body_schema")
    return None if python_surface(plan) else plan["schema"]


def site_incumbent(plan):
    """Recover the compiler-owned expression for display."""
    method, = plan["scope"]
    return _node(plan["site"]["incumbent"], "expr", "", "$.replacement", method, exclude=SITE_EXCLUDE)


def continue_python(plan, repair):
    """Open only unresolved method definitions while retaining checked siblings."""
    if repair is None:
        return plan
    scope = plan["scope"]
    unresolved, retained = repair["unresolved"], repair["retained"]
    if (not python_surface(plan) or plan.get("python_repair") or not retained or not unresolved
            or set(unresolved) & retained.keys()
            or not (set(unresolved) | retained.keys()) <= set(scope)
            or not set(plan["required_bodies"]) <= (set(unresolved) | retained.keys())
            or repair["source_sha256"] != plan["source_sha256"]
            or repair["behavior_basis"] != plan["behavior_basis"]
            or repair["schema_sha256"] != schema_sha256(plan["schema"])):
        raise _Refused("stale_scope", "The retained proposals do not belong to this construction.")
    schema = {"wire": plan["schema"]["wire"], "methods": unresolved, "required": unresolved,
              "helpers": False, "imports": False, "retained_sha256": _sha(_json(retained))}
    instruction = (
        "Return only the complete Python definitions for the unresolved methods. Keep their declared headers. "
        "The editor will assemble them with the retained proposals below. These proposals passed construction "
        "checks. Their public behavior will be checked after assembly.\n"
        "Retained proposals:\n" + "\n\n".join(retained.values())
    )
    if fixed := plan.get("fixed_module_import"):
        instruction += "\nThe editor supplies this binding at module scope: " + fixed["statement"] + "."
    if plan["exclusions"]:
        instruction += "\n" + EXCLUSION_WIRE_PREFIX + ", ".join(sorted({item["ast_sha256"] for item in plan["exclusions"]}))
    instruction += "\nFixed headers:\n" + "\n".join(plan["headers"][name] for name in unresolved)
    return {**plan, "schema": schema, "instruction": instruction, "python_repair": repair}


def _compact_direction(scope, site, warrant, required, helpers, fixed_import, version):
    if site is not None:
        direction = (f"Fill {scope[0]}.body{_path(site['path'])[1:]} with one Python expression string. "
                     "The checked lookup leaves its intended value open.")
        if warrant["type"] == "checked_binding_prerequisite":
            name = warrant["site"]["name"]
            direction += (f' To keep the load, supply {{"replacement":{{"local":"<expression>"}}}} '
                          f'or {{"replacement":{{"import":"<module import>"}}}} binding {name} exactly. '
                          "A local binding needs an unambiguous lexical insertion point; module imports use the ordinary import policy.")
        return direction, None
    syntax = {
        COMPACT_VERSION: receiver_constituents.INSTRUCTION,
        OPCODE_VERSION: receiver_cells.BODY_INSTRUCTION,
        LEAF_VERSION: receiver_cells.ARCHIVED_BODY_INSTRUCTION,
    }[version]
    direction = ("Fill bodies with statement arrays keyed by the method names you change, in fixed-header order. "
                 "Coordinate related edits. Omitted methods stay as supplied. " + syntax)
    if helpers:
        direction += ' Use helpers for new class instance methods. For a helper-only edit use "bodies":{}.'
    if required:
        direction += " Change these required bodies: " + ", ".join(required) + "."
    if fixed_import:
        direction += " The editor supplies this binding at module scope: " + fixed_import["statement"] + "."
    return direction, None


def _fixed_import(frame, source, scope, warrant, basis):
    if warrant.get("type") != "checked_construction_form":
        return None
    refusal, binding = warrant.get("refusal") or {}, warrant.get("binding") or {}
    site = refusal.get("site") or {}
    if (warrant.get("behavior_authority") is not False or refusal.get("basis") != basis
            or refusal.get("source_sha256") != _sha(source) or not site.get("direct")
            or site.get("method") not in scope or site.get("category") not in {"Import", "ImportFrom"}
            or refusal.get("code") not in {"construction:declaration", "interface:body_ast"}
            or binding.get("standing") not in {"existing", "module_only"}):
        raise _Refused("imports", "The compiler binding has no matching checked import refusal.")
    try:
        nodes = receiver_cells.imports([site.get("import")], "$.fixed_module_import")
    except receiver_cells.Refusal as error:
        raise _Refused("imports", str(error)) from None
    line = ast.unparse(nodes[0])
    prior = warrant.get("prior_form")
    previous = _fixed_import(frame, source, scope, prior, basis) if isinstance(prior, dict) else None
    earlier = previous["statement"].splitlines() if previous else []
    if (site.get("import") != line or type(nodes[0]).__name__ != site["category"] or line in earlier
            or binding.get("statement") != "\n".join([*earlier, line])
            or interface_shape.apply_bodies(
                frame["source"], source, frame["module"], {site["method"]: [ast.Pass()]},
                receiver_cells.imports([*earlier, line], "$.fixed_module_import"), frame.get("methods"),
            )["outcome"] != "written"):
        raise _Refused("imports", "The fixed import no longer passes module admission.")
    return binding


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


def _canonical(value, kind, count, cell, method=None, *, exclude=EXCLUDE):
    status, tree = contract.json_from_ast(value)
    if status != "ok":
        raise _Refused("illegal_node", "This Python fragment has no canonical receiver AST.",
                       site={"method": method, "cell": cell, "path": cell + status.removeprefix("bad:$")})
    return _node(tree, kind, count, cell, method, exclude=exclude)


def _compact_cell(lower, value, cell, method=None):
    try:
        return lower(value, cell)
    except receiver_cells.Refusal as error:
        raise _Refused(error.code, str(error), site={"method": method, "cell": cell, **error.site}) from None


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
    compact = plan["version"] >= LEAF_VERSION
    closed = plan["version"] >= OPCODE_VERSION
    expression = (receiver_constituents.expression if plan["version"] >= COMPACT_VERSION
                  else partial(receiver_cells.expression, closed=closed))
    if compact and warrant.get("type") == "checked_binding_prerequisite" and isinstance(value, dict):
        if value.keys() == {"import"}:
            cell = "$.replacement.import"
            nodes = _compact_cell(receiver_cells.imports, [value["import"]], cell, method)
            imports = _canonical(nodes, "stmt", "+", cell, method, exclude=())
            name = warrant["site"]["name"]
            aliases = imports[0].names
            if len(aliases) != 1 or aliases[0].name == "*" or (aliases[0].asname or aliases[0].name.split(".")[0]) != name:
                raise _Refused("binding_edit", "The import must introduce exactly the witnessed name.")
            edit = {"kind": "import", "node": contract.json_from_ast(imports[0])[1]} if closed else None
            return {method: fn.body}, imports, [], edit
        if value.keys() != {"local"}:
            raise _Refused("payload", "Choose one exact replacement, local binding or module import.")
        cell = "$.replacement.local"
        expr = _compact_cell(expression, value["local"], cell, method)
        expr = _canonical(expr, "expr", "", cell, method, exclude=SITE_EXCLUDE)
        added_path, assignment = _local_binding(fn, slot["path"], warrant["site"]["name"], expr)
        edit = {"kind": "local", "path": added_path, "node": contract.json_from_ast(assignment)[1]} if closed else None
        return {method: fn.body}, [], [], edit
    if plan["version"] == CURRENT_VERSION:
        replacement = _canonical(value, "expr", "", "$.replacement", method, exclude=SITE_EXCLUDE)
    elif compact:
        expr = _compact_cell(expression, value, "$.replacement", method)
        replacement = _canonical(expr, "expr", "", "$.replacement", method, exclude=SITE_EXCLUDE)
    else:
        replacement = _node(value, "expr", "", "$.replacement", method, exclude=SITE_EXCLUDE)
    if contract.json_from_ast(replacement)[1] == slot["incumbent"]:
        raise _Refused("no_op", "The replacement is unchanged. Supply a different expression.")
    _graft(fn.body, slot["path"], replacement)
    return {method: fn.body}, [], [], None


def _local_binding(method, path, name, expression):
    """Bind only a unique use in one executable lexical suite."""
    lexical = method
    node = method.body
    suite = index = inserted = None
    unsafe = (ast.Lambda, ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)
    for cursor, part in enumerate(path):
        if isinstance(node, unsafe) or isinstance(node, (ast.ExceptHandler, ast.match_case)) and part != "body":
            raise _Refused("binding_edit", "This load has no unambiguous statement insertion point.")
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if part != "body":
                raise _Refused("binding_edit", "A function header is outside its lexical suite.")
            lexical = node
        if isinstance(part, int):
            if isinstance(node[part], ast.stmt):
                suite, index = node, part
                inserted = path[:cursor + 1]
            node = node[part]
        else:
            node = getattr(node, part)
    if (suite is None or any(value == name and field[-1:] in (("name",), ("arg",), ("asname",))
                             for field, value in _paths(lexical))
            or any(isinstance(n, ast.Name) and n is not node and n.id == name
                   for _, n in _paths([*lexical.body, expression]))
            or any(isinstance(n, (ast.Global, ast.Nonlocal)) and name in n.names for _, n in _paths(lexical.body))):
        raise _Refused("binding_edit", "This name has multiple possible lexical bindings or uses.")
    assignment = ast.Assign(targets=[ast.Name(id=name, ctx=ast.Store())], value=expression, type_comment=None)
    suite.insert(index, assignment)
    return inserted, assignment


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


def disjoint_binding_trial(before, after, warrant, successor, edit):
    """Verify an exact insertion and locate the next load in the old AST coordinates."""
    try:
        original, cls = interface_shape._module(before)
        trial, trial_cls = interface_shape._module(after)
        prior_methods = interface_shape._members(cls, interface=False)
        trial_methods = interface_shape._members(trial_cls, interface=False)
        method, next_method = warrant["method"], successor["method"]
        old, new = warrant["slot"], successor["slot"]
        name = warrant["site"]["name"]
        if (binding_slot(prior_methods[method].body, warrant["site"]) != old
                or binding_slot(trial_methods[next_method].body, successor["site"]) != new):
            return False
        next_path = list(new["path"])
        verdict, node = contract.ast_from_json(edit["node"], "stmt")
        if verdict != "ok":
            return False
        if edit["kind"] == "local" and isinstance(node, ast.Assign):
            inserted, assignment = _local_binding(prior_methods[method], old["path"], name, node.value)
            if inserted != edit.get("path") or ast.dump(node) != ast.dump(assignment):
                return False
            parent, index = inserted[:-1], inserted[-1]
            if next_method == method and next_path[:len(parent)] == parent:
                step = next_path[len(parent)]
                if not isinstance(step, int) or step == index:
                    return False
                if step > index:
                    next_path[len(parent)] -= 1
        elif edit["kind"] == "import" and isinstance(node, (ast.Import, ast.ImportFrom)):
            if (len(node.names) != 1 or node.names[0].name == "*"
                    or (node.names[0].asname or node.names[0].name.split(".")[0]) != name
                    or contract._import_verdict(node, "", set()) != "ok"):
                return False
            original.body.insert(original.body.index(cls), node)
        else:
            return False
        old_path = old["path"]
        common = min(len(old_path), len(next_path))
        return (next_method != method or next_path[:common] != old_path[:common]) and ast.dump(original) == ast.dump(trial)
    except (KeyError, TypeError, ValueError, IndexError, SyntaxError, interface_shape._Refusal):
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
        return _site_fill(source, plan, data["replacement"])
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
    if plan["version"] >= LEAF_VERSION:
        return (*_compact_cells(data, cells, plan), None)
    bodies = {name: _node(cells[name], "stmt", "+", f"$.bodies.{name}", name) for name in plan["scope"] if name in cells}
    helpers = _node(data["helpers"], "stmt", "+", "$.helpers") if "helpers" in data else []
    return bodies, _imports(data.get("imports", [])), helpers, None


def _compact_cells(data, cells, plan):
    if plan["version"] == COMPACT_VERSION:
        suite, helper_cells = receiver_constituents.suite, receiver_constituents.helpers
    else:
        closed = plan["version"] == OPCODE_VERSION
        suite = partial(receiver_cells.suite, closed=closed)
        helper_cells = partial(receiver_cells.helpers, closed=closed)
    bodies = {}
    for name in plan["scope"]:
        if name in cells:
            cell = f"$.bodies.{name}"
            value = _compact_cell(partial(suite, top=True), cells[name], cell, name)
            bodies[name] = _canonical(value, "stmt", "+", cell, name)
    value = _compact_cell(helper_cells, data["helpers"], "$.helpers") if "helpers" in data else []
    helpers = _canonical(value, "stmt", "*", "$.helpers")
    fixed = plan.get("fixed_module_import")
    values = fixed["statement"].splitlines() if fixed else data.get("imports", [])
    imports = _compact_cell(receiver_cells.imports, values, "$.imports")
    return bodies, _canonical(imports, "stmt", "*", "$.imports", exclude=()), helpers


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


def _python_cells(raw, shape, plan):
    offered, imports, helpers = {}, [], []
    seen, echoed = set(), False
    reserved = shape.public.keys() | shape.current.keys()
    for node in interface_shape._patch_nodes(
        raw, shape, strict_layout=True, ignore_docstrings=plan.get("layout_policy") == PUBLIC_LAYOUT,
    ):
        if isinstance(node, ast.FunctionDef):
            if node.name in seen:
                raise _Refused("duplicate_method", f"{node.name} was offered more than once.", method=node.name)
            seen.add(node.name)
        if isinstance(node, (ast.Import, ast.ImportFrom)) and plan["schema"]["imports"]:
            imports.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in plan["schema"]["methods"]:
            offered[node.name] = node
        elif (isinstance(node, ast.FunctionDef) and not plan.get("python_repair")
              and interface_shape._dump(shape.current.get(node.name)) == ast.dump(node)):
            echoed = True
        elif isinstance(node, ast.FunctionDef) and plan["schema"]["helpers"] and node.name not in reserved:
            helpers.append(node)
        else:
            raise _Refused("scope", "The proposal contains a declaration outside the construction.",
                           method=getattr(node, "name", None))
    if missing := set(plan["schema"]["required"]) - offered.keys():
        raise _Refused("missing_body", "Fill the required method bodies: " + ", ".join(sorted(missing)))
    if not offered and not helpers:
        if echoed and not imports:
            raise _Refused("no_op", "The filled module has the incumbent AST. Change the implicated subtree.",
                           proposal_sha256=_sha(ast.dump(shape.tree)))
        raise _Refused("missing_body", "Supply at least one method definition.")
    if repair := plan.get("python_repair"):
        for name, retained in repair["retained"].items():
            node, = interface_shape._patch_nodes(retained, shape, strict_layout=True)
            if not isinstance(node, ast.FunctionDef) or node.name != name:
                raise _Refused("stale_scope", "A retained proposal no longer names its original method.")
            offered[name] = node
    if fixed := plan.get("fixed_module_import"):
        imports = _compact_cell(receiver_cells.imports, fixed["statement"].splitlines(), "$.imports")
    imports = _canonical(imports, "stmt", "*", "$.imports", exclude=())
    bodies = {name: _python_body(offered[name], f"$.bodies.{name}") for name in plan["scope"] if name in offered}
    for index, helper in enumerate(helpers):
        helper.body = _python_body(helper, f"$.helpers[{index}].body")
    return bodies, imports, helpers, offered


def _python_body(method, cell):
    """Keep the direct declaration location needed by compiler-owned import recovery."""
    try:
        return _canonical(method.body, "stmt", "+", cell, method.name)
    except _Refused as error:
        site = interface_shape.body_declaration_site(method.body, method.name)
        if (error.receipt["code"] == "construction:declaration" and site
                and error.receipt["site"]["path"].removeprefix(cell).startswith(f"[{site['statement']}]")):
            error.receipt["site"].update(site)
        raise


def python_repair(frame, source, raw, plan, refusal, attempt):
    """Hold admitted siblings as construction evidence for one narrower request."""
    if (not python_surface(plan) or plan.get("python_repair") or refusal["outcome"] != "refused"
            or _sha(source) != plan["source_sha256"]):
        return None
    shape = interface_shape._shape(frame["source"], source, frame["module"], frame.get("methods"))
    parts = receiver_python.parts(raw, shape, plan["scope"],
                                  ignore_docstrings=plan.get("layout_policy") == PUBLIC_LAYOUT)
    if len(parts) < 2:
        return None
    retained, unresolved = {}, []
    trial_schema = {**plan["schema"], "required": [], "helpers": False, "imports": False}
    trial_plan = {**plan, "schema": trial_schema}
    for name in plan["scope"]:
        if name not in parts:
            if name in plan["required_bodies"]:
                unresolved.append(name)
            continue
        try:
            bodies, imports, helpers, offered = _python_cells(parts[name], shape, trial_plan)
            _check_declarations(shape, bodies, [], helpers)
            patch = interface_shape.apply_bodies(frame["source"], source, frame["module"], bodies, imports,
                                                 frame.get("methods"), offered_headers=offered, diagnostic_cells=True)
            if patch["outcome"] == "written":
                _check_required_changes(shape, bodies, [name] if name in plan["required_bodies"] else ())
                retained[name] = parts[name]
                continue
        except (SyntaxError, ValueError, RecursionError, interface_shape._Refusal):
            pass
        unresolved.append(name)
    if not retained or not unresolved:
        return None
    return {"attempt": attempt, "source_sha256": plan["source_sha256"], "behavior_basis": plan["behavior_basis"],
            "schema_sha256": schema_sha256(plan["schema"]), "reply_sha256": _sha(raw), "unresolved": unresolved,
            "retained": retained, "standing": "checked_construction_only"}


SCOPE_PROJECTION = "receiver_scope_projection/1"
SCOPE_BODY_RETRY = "receiver_scope_body_retry/1"


def scope_body_retry(plan, refusal, attempt):
    """Name the exact failed Python wire that can be reissued as scoped body cells."""
    if (plan["version"] != CURRENT_VERSION or not python_surface(plan)
            or plan["schema"]["helpers"] or plan.get("body_plan") or plan.get("python_repair")
            or plan.get("fixed_module_import") or refusal.get("code") != "construction:scope"
            or not refusal.get("method") or refusal["method"] in plan["scope"]):
        return None
    return {
        "policy": SCOPE_BODY_RETRY, "attempt": attempt, "source_sha256": plan["source_sha256"],
        "behavior_basis": plan["behavior_basis"], "schema_sha256": schema_sha256(plan["schema"]),
        "scope": plan["scope"], "proposal_sha256": refusal["proposal_sha256"],
    }


def scoped_body_plan(source, class_name, plan, retry):
    """Keep the selected scope and required changes while making the reply a body map."""
    if any(plan[key] != retry.get(key) for key in ("source_sha256", "behavior_basis", "scope")) or (
        schema_sha256(plan["schema"]) != retry.get("schema_sha256")
    ):
        raise _Refused("stale_scope", "The body retry is for a different receiver construction.")
    body = receiver_repair_move.prepare_scope(
        source, {"class_name": class_name, "signatures": plan["headers"]}, plan["scope"],
        warrant=plan["warrant"], use_declaration=True,
    )
    if body is None:
        return None
    required = plan["required_bodies"]
    if "part_plans" in body and required:
        body = {**body, "schema": {**body["schema"], "required": required}}
    return {**plan, "schema": {**plan["schema"], "body_schema": body["schema"]},
            "body_plan": body, "instruction": body["instruction"], "scope_body_retry": retry}


def project_scope(frame, source, raw, plan, refusal):
    """Compile a distinct scoped proposal after rejecting the original reply in full."""
    if scope_body_retry(plan, refusal, None) is None:
        return None
    basis = plan["behavior_basis"]
    if refusal != decode(frame, source, raw, plan, basis=basis):
        return None
    shape = interface_shape._shape(frame["source"], source, frame["module"], frame.get("methods"))
    parts = receiver_python.scoped_parts(raw, shape, plan["scope"], ignore_docstrings=plan.get("layout_policy") == PUBLIC_LAYOUT)
    if parts is None:
        return None
    projected, dropped = parts
    patch = decode(frame, source, projected, plan, basis=basis)
    if patch["outcome"] != "written" or not receiver_python.bound_globals(patch["source"], shape.target.name, patch["methods"]):
        return None
    receipt = {
        "policy": SCOPE_PROJECTION, "source_sha256": plan["source_sha256"], "behavior_basis": basis,
        "schema_sha256": schema_sha256(plan["schema"]), "scope": plan["scope"], "reply_sha256": _sha(raw),
        "original_refusal": refusal, "original_behavioral_observation": None,
        "projected_reply_sha256": _sha(projected), "dropped_methods": dropped,
        "methods": patch["methods"], "candidate_sha256": _sha(patch["source"]),
        "candidate_ast_sha256": source_ast_sha256(patch["source"]),
    }
    return patch, projected, receipt


def decode(frame, source, raw, plan, *, basis):
    """Validate the exact slots, graft atomically and distinguish AST no-op from malformed fill."""
    proposal = _sha(raw)
    try:
        if _sha(source) != plan["source_sha256"]:
            raise _Refused("source", "Construction is for a different source.")
        if not basis or basis != plan["behavior_basis"]:
            raise _Refused("basis", "Construction is for a different observation basis.")
        live_expression = plan["version"] == CURRENT_VERSION and plan["site"] is not None
        if not python_surface(plan) and not live_expression:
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
        if plan["version"] >= LEAF_VERSION and (
            _fixed_import(frame, source, plan["scope"], plan["warrant"], basis) != plan.get("fixed_module_import")
        ):
            raise _Refused("imports", "The wire does not attest this compiler-owned module import.")
        incumbent = _sha(ast.dump(shape.tree))
        if plan.get("layout_policy") == PUBLIC_LAYOUT and plan["site"] is None and plan["schema"]["helpers"]:
            nodes = interface_shape._patch_nodes(raw, shape, strict_layout=True, ignore_docstrings=True)
            patch = interface_shape._write_patch(nodes, shape)
            return _checked_patch(patch, incumbent, exclusions, proposal, plan, required)
        offered = None
        if python_surface(plan):
            if body_plan := plan.get("body_plan"):
                raw = receiver_repair_move.render(raw, body_plan)
                if isinstance(raw, dict):
                    return {**raw, "proposal_sha256": proposal}
            bodies, imports, helpers, offered = _python_cells(raw, shape, plan)
            edit = None
        elif live_expression:
            expression = method_construction._unfence(raw.strip(), {"", "py", "python"})
            bodies, imports, helpers, edit = _site_fill(source, plan, ast.parse(expression, mode="eval").body)
        else:
            bodies, imports, helpers, edit = _cells(data, source, plan)
        proposal = _sha(_json({"bodies": {n: contract.json_from_ast(b)[1] for n, b in bodies.items()},
                               "imports": contract.json_from_ast(imports)[1],
                               "helpers": contract.json_from_ast(helpers)[1]}))
        if plan["site"] is None:
            if set(required) - bodies.keys():
                raise _Refused("missing_body", "Fill all required method bodies.")
            _check_required_changes(shape, bodies, required)
        if plan["site"] is None or imports:
            # The interface compiler deduplicates incumbent imports before
            # applying the ordinary policy to new bindings.
            inspect_imports = [] if offered is not None or plan.get("fixed_module_import") else imports
            _check_declarations(shape, bodies, inspect_imports, helpers)
        patch = interface_shape.apply_bodies(frame["source"], source, frame["module"], bodies, imports,
                                             frame.get("methods"), helpers=helpers, diagnostic_cells=True,
                                             offered_headers=offered)
        return _checked_patch(patch, incumbent, exclusions, proposal, plan, required, edit=edit)
    except _Refused as error:
        return {"proposal_sha256": proposal, **error.receipt}
    except interface_shape._Refusal as error:
        if python_surface(plan):
            return {**error.result, "proposal_sha256": proposal}
        return {"outcome": "refused", "code": "construction:payload", "detail": str(error), "proposal_sha256": proposal}
    except (KeyError, TypeError, ValueError, RecursionError, SyntaxError, OverflowError) as error:
        return {"outcome": "refused", "code": "construction:payload", "detail": str(error), "proposal_sha256": proposal}


def _checked_patch(patch, incumbent, exclusions, proposal, plan, required, *, edit=None):
    if patch["outcome"] == "written":
        normalized = source_ast_sha256(patch["source"])
        if normalized == incumbent:
            raise _Refused("no_op", "The filled module has the incumbent AST. Change the implicated subtree.",
                           proposal_sha256=normalized)
        matches = [item["id"] for item in exclusions if normalized == item["ast_sha256"]]
        legacy_rejection = (required and "propagation" not in plan["warrant"]
                            and normalized == plan["warrant"]["rejected_ast_sha256"])
        if matches or legacy_rejection:
            raise _Refused("checked_rejected_ast", "This fill reproduces the exact checked rejected source AST.",
                           exclusion_ids=matches, proposal_sha256=normalized)
        if edit is not None:
            patch["binding_edit"] = edit
    return {**patch, "proposal_sha256": proposal}


def _inline_location(data, refusal, plan):
    site = refusal.get("site", {})
    path = site.get("path", "")
    method = site.get("method")
    if (refusal["code"] != "construction:statement_role" or method not in plan["scope"]
            or not path.startswith(f"$.bodies.{method}[") or not path.endswith(".line")):
        return None
    matches = list(_CELL_PATH.finditer(path[1:]))
    if "".join(item[0] for item in matches) != path[1:]:
        return None
    parts = [item[1] if item[1] is not None else int(item[2]) for item in matches]
    parent = data
    for part in parts[:-2]:
        parent = parent[part]
    index = parts[-2]
    cell = parent[index]
    if type(cell) is not dict or cell.keys() != {"line"}:
        return None
    return parent, index, path, cell


def recover_inline(frame, source, raw, plan, *, basis, refusal=None):
    """Reissue the exact fill with equivalent typed constituents under current policy.

    The strict decoder remains the authority. A recorded normalization can be
    reproduced on the same source and wire. No historical caller opts in.
    """
    if plan["version"] != COMPACT_VERSION or plan["site"] is not None:
        return None
    original = decode(frame, source, raw, plan, basis=basis)
    if original["code"] != "construction:statement_role" or refusal is not None and refusal != original:
        return None
    try:
        payload = json.loads(raw, object_pairs_hook=_fields, parse_float=_number, parse_constant=_number)
        current, changes = original, []
        for _ in range(8):
            if (location := _inline_location(payload, current, plan)) is None:
                return None
            parent, index, path, cell = location
            if (normal := receiver_constituents.inline_statement(cell["line"], path)) is None:
                return None
            replacement, exact = normal
            parent[index] = replacement
            changes.append({"path": path, "original": cell, "normalized": replacement, "ast_sha256": _sha(exact)})
            normalized = _json(payload)
            current = decode(frame, source, normalized, plan, basis=basis)
            if current["outcome"] == "written" or current["code"] in {
                "construction:no_op", "construction:checked_rejected_ast", "construction:unchanged_required_body",
            }:
                return current, normalized, {
                    "policy": INLINE_POLICY, "source_sha256": plan["source_sha256"], "behavior_basis": basis,
                    "schema_sha256": schema_sha256(plan["schema"]), "original_sha256": _sha(raw),
                    "normalized_sha256": _sha(normalized), "original_refusal": original, "changes": changes,
                }
    except (KeyError, IndexError, TypeError, ValueError, RecursionError):
        return None
    return None

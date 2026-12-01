"""Read and lower source-authorized fragments of finite receiver contracts.

prepare(prose, frame, shape, path) recognizes complete, header-scoped laws for a
string-domain registry, equality, disequality, sorted feasible projection and
least assignment, or as typed directed graph operations. It returns provenance,
finite public checks, a semantic seat and any exact observation-only cells. Unsupported prose or live starter code leaves the fragment open.

lower rechecks the reading's source identities and the starter execution
before applying fixed bodies atomically. Its output is a trial for the
ordinary observer and semantic epoch. It says nothing about undeclared inputs.
"""

from __future__ import annotations

import ast
import re

from ..semantics import relational_contract, relational_eval
from . import interface_shape, receiver_graph, receiver_semantic, state_contract
from .semantic_contract import _digest

_NAME = r"([^\W\d]\w*)"
_HEADER = re.compile(r"-\s+" + _NAME + r"\s*\(")
_INTRO = re.compile(r"Implement (\w+) in (\w+\.py)(?: against (\w+) in (\w+)\.py)?\.")
_EXAMPLE = re.compile(r"Worked example(?: \d+)?(?: \([^()]*\))?:", re.IGNORECASE)
_REGISTER = re.compile(r"Register variable " + _NAME + r" with allowed (type|value) set \(intersect if " + _NAME + r" already exists\)\.")
_COMPARE = re.compile(r"Require (type|value)\(" + _NAME + r"\) (==|!=) \1\(" + _NAME + r"\)\.")
_PROJECT = re.compile(
    r"Return sorted list of concrete (type|value)s " + _NAME + r" for " + _NAME +
    r" that appear in AT LEAST ONE globally valid assignment across all variables \(or \[\] if unsatisfiable\)\.",
    re.IGNORECASE,
)
_LEAST = re.compile(
    r"Return lexicographically smallest valid assignment \{(?:var|variable): (type|value)\} "
    r"\(minimizing sorted\(assignment\.items\(\)\)\), or None if unsatisfiable\."
)
_ROLES = ("register", "equal", "different", "project", "least")
_FIELDS = ("_uroboros_domains", "_uroboros_equal", "_uroboros_different")
_HELPER = "_uroboros_assignments"
_PROJECT_HELPER = "_uroboros_projection"
_PRODUCT = "_uroboros_product"
_GLOBALS = {*_FIELDS, _HELPER, _PROJECT_HELPER, _PRODUCT, "sorted", "dict", "zip", "all", "str", "list", "NotImplementedError"}


def _law(line, parameters, returns):
    if match := _REGISTER.fullmatch(line):
        variable, noun, repeated = match.groups()
        values = [name for name in parameters if name != variable]
        if (variable == repeated and parameters.get(variable) == "str" and len(values) == 1
                and parameters[values[0]] == "list[str]" and returns == "None"):
            return "register", [variable, values[0]], noun
    if match := _COMPARE.fullmatch(line):
        noun, left, sign, right = match.groups()
        if left != right and parameters == {left: "str", right: "str"} and returns == "None":
            return ("equal" if sign == "==" else "different"), [left, right], noun
    if match := _PROJECT.fullmatch(line):
        noun, item, variable = match.groups()
        if item != variable and parameters == {variable: "str"} and returns == "list[str]":
            return "project", [variable], noun.lower()
    if (match := _LEAST.fullmatch(line)) and not parameters and returns in ("dict[str, str] | None", "None | dict[str, str]"):
        return "least", [], match[1]
    return receiver_graph.law(line, parameters, returns)


def _signature(method):
    args = method.args
    if args.defaults or args.vararg or args.kwarg or args.kwonlyargs:
        return None
    receiver, *parameters = args.posonlyargs + args.args
    return receiver.arg, {arg.arg: ast.unparse(arg.annotation) if arg.annotation else "" for arg in parameters}


def _example(text, signatures):
    if not (text.startswith("|") and text.endswith("|")):
        return False
    columns = tuple(cell.strip() for cell in text[1:-1].split("|"))
    if len(columns) != 2:
        return False
    if tuple(column.lower() for column in columns) in state_contract._HEADERS or all(
        re.fullmatch(r":?-+:?", column) for column in columns
    ):
        return True
    call, outcome = columns
    if not (call.startswith("`") and call.endswith("`") and outcome.startswith("returns `") and outcome.endswith("`")):
        return False
    try:
        if not isinstance(ast.parse(call[1:-1], mode="eval").body, ast.Call):
            return False
        ast.literal_eval(outcome[len("returns `"):-1])
        return state_contract._prose_step(text, 1, True, signatures) is not None
    except (SyntaxError, ValueError):
        return False


def _read(prose, frame, shape, path):
    signatures = shape["signatures"]
    roles, opened, pending = {}, [], None
    requirements = introduced = False
    offset = 0
    for number, raw in enumerate(prose.splitlines(keepends=True), 1):
        text = raw.splitlines()[0]
        line = text.strip()
        source = {"line": number, "text": text, "span": [offset, offset + len(text)]}
        offset += len(raw)
        if not line:
            continue
        if pending:
            method, declaration = pending
            header = state_contract._function(method, signatures[method])
            signature = _signature(header)
            law = _law(line, signature[1], ast.unparse(header.returns)) if signature and header.returns else None
            if law and law[0] not in roles and all(item["method"] != method for item in roles.values()):
                role, operands, noun = law
                roles[role] = {"method": method, "operands": operands, "parameters": list(signature[1]),
                               "receiver": signature[0], "value_kind": noun,
                               "source": source, "declaration": declaration}
                pending = None
                continue
            opened.append(declaration)
            pending = None
        if requirements and (match := _HEADER.match(line)):
            method = match[1]
            try:
                declared = state_contract._declaration(line.removeprefix("-").strip(), signatures)
            except state_contract._Refused:
                declared = False
            if declared and method != "__init__":
                pending = method, source
                continue
        if line == "Requirements:" and not requirements:
            requirements = True
        elif not requirements and not introduced and (intro := _INTRO.fullmatch(line)) and (
            intro[1] == shape["class_name"] and intro[2] == path and (
                intro[3] is None or intro[3] == shape["base_name"] and intro[4] == frame["module"]
            )
        ):
            introduced = True
        elif not (requirements and (_EXAMPLE.fullmatch(line) or _example(line, signatures))):
            opened.append(source)
    if pending:
        opened.append(pending[1])
    return roles, opened


def _body(method):
    body = method.body if method is not None else []
    return body[1:] if body and interface_shape._doc(body[0]) else body


def _empty(method):
    return all(isinstance(node, ast.Pass) or (
        isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and node.value.value is Ellipsis
    ) for node in _body(method))


def _stub(method):
    body = _body(method)
    if _empty(method):
        return True
    if len(body) != 1 or not isinstance(body[0], ast.Raise) or body[0].cause:
        return False
    exc = body[0].exc
    if isinstance(exc, ast.Call) and not (exc.args or exc.keywords):
        exc = exc.func
    return isinstance(exc, ast.Name) and exc.id == "NotImplementedError"


def empty_shell(frame):
    """Recognize declarations whose concrete and inherited methods are all placeholders."""
    starter = interface_shape._shape(frame["source"], frame["starter"], frame["module"], frame.get("methods"))
    return all(_stub(method) for method in {**starter.public, **starter.current}.values())


def _inert_init(method, receiver):
    """Allow existing writes of empty builtin containers to plain private fields."""
    for stmt in _body(method):
        if isinstance(stmt, ast.Pass):
            continue
        if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Attribute):
            target, value = stmt.target, stmt.value
        elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            target, value = stmt.targets[0], stmt.value
        else:
            return False
        if not (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                and target.value.id == receiver and target.attr.startswith("_") and not target.attr.startswith("__")
                and isinstance(value, (ast.Dict, ast.List)) and not (value.keys if isinstance(value, ast.Dict) else value.elts)):
            return False
    return True


def _safe_start(frame, roles, *, graph=False):
    module, starter, interface = frame["module"], frame["starter"], frame["source"]
    implementation = interface_shape._shape(interface, starter, module, frame.get("methods"))
    base_tree, base = interface_shape._module(interface)
    inherited = interface_shape._members(base, interface=module is not None)
    methods = {item["method"] for item in roles.values()}
    reserved, fields = (_GLOBALS, _FIELDS) if not graph else (receiver_graph.BINDINGS, (receiver_graph.FIELD,))
    if (set(implementation.current) - methods - {"__init__"} or set(inherited) - methods - {"__init__"}
            or any(not _stub(implementation.current.get(name)) or not _stub(inherited.get(name)) for name in methods)
            or module is not None and not _empty(inherited.get("__init__"))
            or reserved & (interface_shape._bindings(implementation.tree).keys() | interface_shape._bindings(base_tree).keys())
            or any(isinstance(node, ast.Attribute) and node.attr in fields
                   for tree in (base_tree, implementation.tree) for node in ast.walk(tree))):
        return False
    init = interface_shape._fixed_methods(implementation)["__init__"]
    sig = _signature(init)
    return bool(sig and not sig[1] and _inert_init(implementation.current.get("__init__"), sig[0]))


def _identity(prose, frame, shape, path):
    return {"prose_sha256": state_contract._digest(prose), "interface_sha256": state_contract._digest(frame["source"]),
            "source_sha256": state_contract._digest(frame["starter"]),
            "declarations_sha256": _digest([path, frame["module"], shape["all_signatures"], shape["signatures"]])}


def _step(roles, operation, *operands, expected=None):
    entry = roles[operation]
    bindings = dict(zip(entry["operands"], operands, strict=True))
    return {"method": entry["method"], "args": [bindings[name] for name in entry["parameters"]],
            "expect": {"return": expected}}


def _relation(roles, domains, constraints):
    variables = {name: f"v{i:03}" for i, name in enumerate(sorted(domains))}
    predicates = []
    for i, (operation, left, right) in enumerate(constraints):
        term = {"op": "eq", "args": [{"ref": variables[left]}, {"ref": variables[right]}]}
        if operation == "different":
            term = {"op": "not", "args": [term]}
        predicates.append({"id": f"constraint:{i}", "predicate": term, "source": str(roles[operation]["source"]["line"])})
    document = {"format": "semantic.contract/1", "id": "receiver_assignment",
                "roles": {role: {"sort": "str", "domain": sorted(domains[name])} for name, role in variables.items()},
                "definitions": {}, "obligations": predicates}
    return document, variables


def _query(validated, predicate, bound=None):
    facts = [] if bound is None else [{"id": "assigned_prefix", "basis": validated["basis"], "bindings": bound}]
    receipt = relational_eval.evaluate(validated, facts, predicate)
    if receipt["code"] not in ("semantic_eval:inconsistent", "semantic_eval:entailed",
                              "semantic_eval:open", "semantic_eval:refuted"):
        raise ValueError(receipt["code"])
    return receipt["witnesses"].get("positive")


def _least_assignment(validated, variables, domains):
    """Choose the least feasible prefix one variable at a time."""
    true = {"literal": True}
    if _query(validated, true) is None:
        return None
    prefix = {}
    for name, role in variables.items():
        for value in sorted(domains[name]):
            trial = {**prefix, role: value}
            if _query(validated, true, trial) is not None:
                prefix = trial
                break
    return {name: prefix[role] for name, role in variables.items()}


def _checked_case(roles, actions, readouts):
    """Ground finite public expectations with the shared relational evaluator."""
    domains, constraints, steps = {}, [], []
    for operation, left, right in actions:
        steps.append(_step(roles, operation, left, right))
        if operation == "register":
            values = set(right)
            domains[left] = domains[left] & values if left in domains else values
        else:
            constraints.append((operation, left, right))
    document, variables = _relation(roles, domains, constraints)
    empty = sorted(name for name, domain in domains.items() if not domain)
    validated = None if empty else relational_contract.validate(document)
    for operation, args in readouts:
        if operation == "least":
            expected = None if validated is None else _least_assignment(validated, variables, domains)
        else:
            name, = args
            expected = [] if validated is None else [
                value for value in sorted(domains[name])
                if _query(validated, {"op": "eq", "args": [{"ref": variables[name]}, {"literal": value}]}) is not None
            ]
        steps.append(_step(roles, operation, *args, expected=expected))
    return {
        "history": {"steps": steps}, "relation": None if empty else document,
        "empty_domains": empty,
        "laws": [roles[operation]["source"] for operation, *_ in [*actions, *readouts]],
        "assignment_basis": "empty_product_identity" if not domains else "all_registered_variables",
    }


def _checks(roles):
    least = ("least", ())
    projection = ("project", ("a",))
    pair = [("register", "b", ["a", "b", "c"]), ("register", "a", ["b", "a"])]
    return [
        _checked_case(roles, [], [least, least]),
        _checked_case(roles, [*pair, ("register", "c", ["b", "a"]),
                              ("register", "b", ["b", "a", "b", "d"]),
                              ("equal", "a", "c"), ("different", "a", "b")],
                      [projection, ("project", ("b",)), least]),
        _checked_case(roles, [*pair, ("equal", "a", "b"), ("different", "a", "b")], [projection, least]),
        _checked_case(roles, [("register", "a", []), ("register", "a", ["a"])], [projection, least]),
        _checked_case(roles, [("register", "a", ["a"]), ("register", "a", ["b"])], [projection, least]),
    ]


def prepare(prose, frame, shape, path):
    if len(prose) > 64_000 or len(prose.splitlines()) > 512 or "Requirements:" not in prose:
        return None
    roles, unread = _read(prose, frame, shape, path)
    if not roles:
        return None
    methods = {item["method"] for item in roles.values()}
    missing = sorted(set(shape["all_signatures"]) - methods - {"__init__"})
    graph = roles.keys() <= receiver_graph.OPERATORS.keys()
    required = {"directed_pair", "reachable"} if graph else set(_ROLES)
    open_roles = sorted(required - roles.keys())
    open_cells = [roles["distance"]["method"]] if graph and "distance" in roles else []
    scope = ("directed graph operations on registered string vertices" if graph
             else "finite string domains and operations on registered variables")
    receipt = {"code": "receiver_construction:open", **_identity(prose, frame, shape, path),
               "roles": roles, "unread": unread, "open_cells": list(shape["signatures"]),
               "unbound_methods": missing, "open_roles": open_roles,
               "scope": scope}
    if unread or missing or open_roles:
        return receipt
    if len({item["value_kind"] for item in roles.values()}) != 1:
        return {**receipt, "detail": "The clauses do not identify one common value role."}
    if not _safe_start(frame, roles, graph=graph):
        return {**receipt, "detail": "Existing receiver code or a binding prevents atomic construction."}
    if graph and any(
        receiver_graph.BINDINGS & {role["receiver"], *role["parameters"]} for role in roles.values()
    ):
        return {**receipt, "detail": "A declared local binding prevents graph lowering."}
    try:
        checks = receiver_graph.checks(roles, _step) if graph else _checks(roles)
    except ValueError as exc:
        return {**receipt, "detail": str(exc)}
    dependencies = (
        {role: list(receiver_graph.OPERATORS[role]) for role in roles} if graph
        else {"project": ["register", "equal", "different"], "least": ["register", "equal", "different"]}
    )
    proof = {**receipt, "code": "receiver_construction:grounded", "open_cells": open_cells,
             "checks": checks, "coverage_policy": "finite_witnesses_for_every_recognized_operation",
             "dependencies": dependencies}
    if graph:
        proof["operator_register"] = "directed_relation"
    authority = _digest(proof)
    prepared = receiver_semantic.prepare(
        {"contract": (next(item["relation"] for item in checks if item["relation"] is not None) if graph else checks[1]["relation"]), "authority": {"kind": "authored", "source": "receiver_construction:" + authority},
         "policy": {"format": "semantic.policy/1", "sites": []}, "probes": []}, shape["signatures"],
    )
    if prepared["code"] != receiver_semantic.READY:
        return {**receipt, "detail": prepared["code"]}
    return {**proof, "authority_sha256": authority, "seat": prepared}


def _lower(frame, roles):
    implementation = interface_shape._shape(frame["source"], frame["starter"], frame["module"], frame.get("methods"))
    init = interface_shape._fixed_methods(implementation)["__init__"]
    receiver = (init.args.posonlyargs or init.args.args)[0].arg
    bodies = {"__init__": list(init.body if "__init__" in implementation.current else []) + ast.parse(
        f"{receiver}.{_FIELDS[0]} = {{}}\n{receiver}.{_FIELDS[1]} = []\n{receiver}.{_FIELDS[2]} = []").body}
    for operation, role in roles.items():
        receiver = role["receiver"]
        domains, equal, different = (f"{receiver}.{field}" for field in _FIELDS)
        assignments = f"{receiver}.{_HELPER}()"
        operands = role["operands"]
        if operation == "register":
            variable, values = operands
            temporary = next(f"_item{i}" for i in range(4) if f"_item{i}" not in {receiver, *operands})
            block = (f"if {variable} in {domains}:\n"
                     f"    {domains}[{variable}].intersection_update({values})\n"
                     f"else:\n    {domains}[{variable}] = {{{temporary} for {temporary} in {values}}}")
        elif operation in ("equal", "different"):
            left, right = operands
            block = f"{equal if operation == 'equal' else different}.append(({left}, {right}))"
        elif operation == "project":
            variable, = operands
            block = f"return {receiver}.{_PROJECT_HELPER}({variable})"
        else:
            temporary = "_assignment" if receiver != "_assignment" else "_choice"
            block = f"for {temporary} in {assignments}:\n    return {temporary}\nreturn None"
        current = implementation.current.get(role["method"])
        doc = current.body[:1] if current and interface_shape._doc(current.body[0]) else []
        bodies[role["method"]] = doc + ast.parse(block).body
    helpers = ast.parse(f"""def {_HELPER}(self):
    names = sorted(self.{_FIELDS[0]})
    domains = [sorted(self.{_FIELDS[0]}[name]) for name in names]
    for values in {_PRODUCT}(*domains):
        assignment = dict(zip(names, values))
        if (all(assignment[left] == assignment[right] for left, right in self.{_FIELDS[1]})
                and all(assignment[left] != assignment[right] for left, right in self.{_FIELDS[2]})):
            yield assignment

def {_PROJECT_HELPER}(self, variable):
    return sorted({{assignment[variable] for assignment in self.{_HELPER}()}})
""").body
    imports = ast.parse(f"from itertools import product as {_PRODUCT}").body
    return interface_shape.apply_bodies(frame["source"], frame["starter"], frame["module"],
                                        bodies, imports, frame.get("methods"), helpers=helpers)


def lower(opening, prose, frame, shape, path, source, basis, execution, expected_execution):
    """Bind an atomic AST trial to its exact input and previously measured epoch."""
    identity = _identity(prose, frame, shape, path)
    proof = {key: value for key, value in opening.items() if key not in ("authority_sha256", "seat")}
    if (opening["code"] != "receiver_construction:grounded"
            or any(opening.get(key) != value for key, value in identity.items())
            or opening["authority_sha256"] != _digest(proof)
            or opening["seat"]["seated"]["authority"]["source"] != "receiver_construction:" + opening["authority_sha256"]
            or state_contract._digest(source) != identity["source_sha256"]
            or execution != expected_execution
            or execution.get("source") != identity["source_sha256"]
            or execution.get("behavior_basis") != basis):
        return {"outcome": "refused", "code": "receiver_construction:stale_basis"}
    roles = opening["roles"]
    if opening.get("operator_register") == "directed_relation":
        implementation = interface_shape._shape(frame["source"], source, frame["module"], frame.get("methods"))
        init = interface_shape._fixed_methods(implementation)["__init__"]
        receiver = (init.args.posonlyargs or init.args.args)[0].arg
        bodies, helpers = receiver_graph.bodies(roles, receiver)
        for name, body in bodies.items():
            current = implementation.current.get(name)
            if name == "__init__" and current is not None:
                bodies[name] = [*current.body, *body]
            elif current and interface_shape._doc(current.body[0]):
                bodies[name] = [current.body[0], *body]
        cells = {"bodies": list(bodies), "helpers": [receiver_graph.HELPER], "imports": []}
        patch = interface_shape.apply_bodies(frame["source"], source, frame["module"], bodies, [],
                                             frame.get("methods"), helpers=helpers)
    else:
        patch = _lower(frame, roles)
        cells = {
            "bodies": ["__init__", *(role["method"] for role in roles.values())],
            "helpers": [_HELPER, _PROJECT_HELPER], "imports": [_PRODUCT],
        }
    if patch["outcome"] == "written":
        patch["warrant"] = {
            "type": "source_linked_finite_relation", **identity, "behavior_basis": basis,
            "semantic_basis": opening["seat"]["seated"]["basis"],
            "candidate_sha256": state_contract._digest(patch["source"]),
            "authority_sha256": opening["authority_sha256"], "roles": opening["roles"],
            "dependencies": opening["dependencies"], "open_cells": opening["open_cells"],
            "lowered_cells": cells,
            "baseline_execution": execution, "scope": opening["scope"],
        }
    return patch

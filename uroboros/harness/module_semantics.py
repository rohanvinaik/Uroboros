"""Lower a confirmed module premise into the common finite relational planner.

``frames(compiled, taught)`` returns bounded frames and named projection
residual. It recognizes total integer return definitions over integer inputs,
including arithmetic and guarded choice. The original author and independent
review are recorded by the caller. The finite points come from native
teaching. Policy sites represent candidate differences within this projection.
The checked premise and its native tests still apply over their stated scope.
"""

import ast
import hashlib
import operator
from itertools import islice

from . import premises, repair

_OUTPUT = "return_value"
_BINARY = {ast.Add: "add", ast.Sub: "sub", ast.Mult: "mul"}
_OPERATORS = {"add": operator.add, "sub": operator.sub, "mul": operator.mul,
              "lt": operator.lt, "le": operator.le, "eq": operator.eq}
_POINTS = 4
_SITES = 8


def _op(name, *args):
    return {"op": name, "args": list(args)}


def _term(tree, roles):
    match tree:
        case ast.Name(id=name) if name in roles:
            return {"ref": name}
        case ast.Constant(value=value) if type(value) is int:
            return {"literal": value}
        case ast.UnaryOp(op=ast.USub(), operand=value):
            return _op("sub", {"literal": 0}, _term(value, roles))
        case ast.BinOp(left=left, op=op, right=right) if type(op) in _BINARY:
            return _op(_BINARY[type(op)], _term(left, roles), _term(right, roles))
        case ast.Compare(left=left, ops=[op], comparators=[right]):
            terms = (_term(left, roles), _term(right, roles))
            if isinstance(op, ast.Gt | ast.GtE):
                terms = terms[::-1]
            if isinstance(op, ast.Lt | ast.Gt):
                return _op("lt", *terms)
            if isinstance(op, ast.LtE | ast.GtE):
                return _op("le", *terms)
            if isinstance(op, ast.Eq):
                return _op("eq", *terms)
        case ast.IfExp(test=test, body=yes, orelse=no):
            return _op("if", _term(test, roles), _term(yes, roles), _term(no, roles))
    raise ValueError("unsupported_term")


def _sites(term, roles, path=()):
    if term.get("op") in ("lt", "le"):
        other = "lt" if term["op"] == "le" else "le"
        yield path, "vary_boundary", [{**term, "op": other}]
    if "ref" in term and len(roles) > 1:
        yield path, "substitute_reference", [{"ref": name} for name in roles if name != term["ref"]]
    for index, child in enumerate(term.get("args", ())):
        yield from _sites(child, roles, (*path, "args", index))


def _evaluate(term, values, changed, path=()):
    """Close the finite output domain under the enrolled single-site changes."""
    if changed is not None and path == changed[0]:
        term = changed[1]
    if "ref" in term:
        return values[term["ref"]]
    if "literal" in term:
        return term["literal"]
    args = term["args"]

    def read(index):
        return _evaluate(args[index], values, changed, (*path, "args", index))
    if term["op"] == "if":
        return read(1 if read(0) else 2)
    return _OPERATORS[term["op"]](read(0), read(1))


def _probes(compiled, taught, premise):
    name = compiled["function"]
    for test in taught["tests"]:
        if test["premise"] != premise or test["kind"] != "defines":
            continue
        for index, case in enumerate(test["cases"][:_POINTS]):
            bindings = {role: ast.literal_eval(value) for role, value in case["env"].items()}
            expected = ast.literal_eval(case["value"])
            if type(expected) is not int or any(type(value) is not int for value in bindings.values()):
                raise ValueError("unsupported_point")
            yield expected, {"id": f"{name}_{premise}_point_{index}", "bind": bindings, "mode": "call", "output": _OUTPUT,
                             "execution": {"name": name, "args": [], "kwargs": bindings}}


def _boundary_samples(unit, compiled, tree, sites, samples):
    """Enroll equality points only when the native premise independently admits them."""
    name = compiled["function"]
    seen = {tuple(probe["bind"].items()) for _, probe in samples}
    found = []
    for index, (path, operator_, alternatives) in enumerate(sites):
        if operator_ != "vary_boundary":
            continue
        node = tree
        for key in path:
            node = node[key]
        for side, (ref, other) in enumerate((node["args"], node["args"][::-1])):
            if "ref" not in ref or not ({"ref", "literal"} & other.keys()):
                continue
            for _, probe in samples:
                initial = probe["bind"]
                value = initial[other["ref"]] if "ref" in other else other["literal"]
                bind = {**initial, ref["ref"]: value}
                if tuple(bind.items()) in seen:
                    continue
                expected = _evaluate(tree, bind, None)
                if _evaluate(tree, bind, (path, alternatives[0])) == expected:
                    continue
                seen.add(tuple(bind.items()))
                call = f"{name}({', '.join(f'{key}={number!r}' for key, number in bind.items())})"
                code, grades = premises.decide_records(unit, compiled["qualname"], [
                    {"id": "boundary", "call": call, "observed": {"returns": repr(expected)}, "result_type": "int"},
                ])
                if code == "checked" and grades.get("boundary", {}).get("verdict") == "entailed":
                    found.append((expected, {**probe, "id": f"{probe['id']}_boundary_{index}_{side}",
                                             "bind": bind, "execution": {**probe["execution"], "kwargs": bind}}))
                    break
            if len(found) >= _POINTS:
                return found
    return found


def _frame(unit, compiled, taught, relation):
    inputs = compiled["inputs"]
    name = compiled["function"]
    if (not inputs or set(inputs.values()) != {"int"} or _OUTPUT in inputs
            or name != compiled["qualname"] or name.startswith("_")):
        raise ValueError("unsupported_scope")
    if relation.get("defines") is None:
        raise ValueError("unsupported_scope")
    tree = _term(ast.parse(relation["defines"], mode="eval").body, inputs)
    sites = list(islice(_sites(tree, inputs), _SITES + 1))
    if len(sites) > _SITES or sum(len(row[2]) for row in sites) > _SITES:
        raise ValueError("site_bound")
    samples = list(_probes(compiled, taught, relation["id"]))
    if not samples:
        raise ValueError("no_points")
    samples = [*_boundary_samples(unit, compiled, tree, sites, samples), *samples]
    values = set()
    for expected, probe in samples:
        bind = probe["bind"]
        if _evaluate(tree, bind, None) != expected:
            raise ValueError("prediction_disagrees")
        values.add(expected)
        values.update(_evaluate(tree, bind, (path, alt)) for path, _, alternatives in sites for alt in alternatives)
    if any(type(value) is not int or value.bit_length() > 240 for value in values):
        raise ValueError("point_bound")
    roles = {role: {"sort": "int", "domain": sorted({probe["bind"][role] for _, probe in samples})} for role in inputs}
    roles[_OUTPUT] = {"sort": "int", "domain": sorted(values)}
    policy = [{"id": f"site_{index}", "operator": operator_, "owner": "obligation", "name": relation["id"],
               "path": ["args", 1, *path], "alternatives": alternatives}
              for index, (path, operator_, alternatives) in enumerate(sites)]
    return {
        "contract": {"format": "semantic.contract/1", "id": name, "roles": roles, "definitions": {},
                     "obligations": [{"id": relation["id"], "source": relation["clause"],
                                      "predicate": _op("eq", {"ref": _OUTPUT}, tree)}]},
        "authority": {"kind": "authored", "source": relation["clause"]},
        "probes": [probe for _, probe in samples],
        "policy": {"format": "semantic.policy/1", "sites": policy},
    }


def _reading(unit, compiled, taught, relation, authority):
    identity = hashlib.sha256(repair.candidate_key([authority, relation["id"]]).encode()).hexdigest()
    receipt = {"function": compiled["qualname"], "authority": authority, "premise": relation["id"],
               "source": relation["clause"], "identity": identity}
    try:
        return {**receipt, "code": "module_semantics:framed", "frame": _frame(unit, compiled, taught, relation)}
    except (SyntaxError, RecursionError) as error:
        return {**receipt, "code": f"module_semantics:{type(error).__name__}"}
    except ValueError as error:
        return {**receipt, "code": f"module_semantics:{error}"}


def frames(unit, compiled, taught):
    """Project scopes separately under their confirmed source and review."""
    authority = {"author": compiled["authored"], "confirmation": compiled["confirmation"],
                 "premise_digest": taught["digest"]}
    return [_reading(unit, compiled, taught, relation, authority)
            for relation in [*compiled["relations"], *compiled["rules"]]]

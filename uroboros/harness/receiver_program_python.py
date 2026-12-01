"""Offer a measured Python hypothesis for fully grounded receiver operations.

An empty starter may receive one owned private representation. A live starter
can supply the same scalar or keyed representation through an exact constructor
assignment and expose a single method trial. Nothing here selects a result.
"""

from __future__ import annotations

import ast
import builtins
import hashlib

from . import (
    interface_shape,
    receiver_construction,
    receiver_progress,
    receiver_semantic,
)

_FIELD = "_uroboros_state"
_TEMP = "_uroboros_result"


def _name(name):
    return ast.Name(id=name, ctx=ast.Load())


def _literal(value):
    return ast.Constant(value=value)


def _member(field, key, ctx=None):
    return ast.Subscript(value=field, slice=_name(key), ctx=ctx or ast.Load())


def _comparison(left, comparison, right):
    return ast.Compare(left=left, ops=[comparison], comparators=[right])


def _call(name, *values):
    return ast.Call(func=_name(name), args=list(values), keywords=[])


def _condition(guard, field):
    op = guard["op"]
    value = _name(guard["arg"])
    if op in {"present", "missing"}:
        return _comparison(value, ast.In() if op == "present" else ast.NotIn(), field)
    if op == "equal":
        literal = _literal(guard["value"])
        return ast.BoolOp(op=ast.And(), values=[
            _comparison(_call("type", value), ast.Is(), _call("type", literal)),
            _comparison(value, ast.Eq(), literal),
        ])
    typed = (_comparison(_call("type", value), ast.IsNot(), _name("int")) if op == "invalid_exact_int"
             else ast.UnaryOp(op=ast.Not(), operand=_call("isinstance", value, _name("int"))))
    return ast.BoolOp(op=ast.Or(), values=[typed, _comparison(value, ast.Lt(), _literal(guard["limit"]))])


def _expression(term, field):
    op = term["op"]
    if op == "literal":
        return _literal(term["value"])
    if op == "arg":
        return _name(term["arg"])
    if op in {"previous", "current"}:
        return field
    if op in {"item", "new_item"}:
        return _member(field, term["arg"])
    if op == "member":
        return _comparison(_name(term["arg"]), ast.In(), field)
    if op == "size":
        return _call("len", field)
    operand = _literal(term["value"]) if "value" in term else _name(term["arg"])
    return ast.BinOp(left=field, op=ast.Add() if op == "add" else ast.Sub(), right=operand)


def _assign(target, result):
    return ast.Assign(targets=[target], value=result)


def _body(branch, field):
    effect, outcome = branch["effect"], branch["outcome"]
    op = effect["op"]
    result = []
    value = _expression(outcome["value"], field) if outcome["op"] == "return" else None
    if value is not None and op != "identity" and outcome["value"]["op"] in {"previous", "item", "member", "add", "subtract"}:
        result.append(_assign(ast.Name(id=_TEMP, ctx=ast.Store()), value))
        value = _name(_TEMP)
    if op == "assign":
        result.append(_assign(ast.Attribute(value=field.value, attr=field.attr, ctx=ast.Store()), _expression(effect["value"], field)))
    if op == "store":
        result.append(_assign(_member(field, effect["key"], ast.Store()), _expression(effect["value"], field)))
    if op == "erase":
        result.append(ast.Expr(value=ast.Call(func=ast.Attribute(value=field, attr="pop", ctx=ast.Load()),
                                             args=[_name(effect["key"]), _literal(None)], keywords=[])))
    if outcome["op"] == "raise":
        return [*result, ast.Raise(exc=_name(outcome["exception"]), cause=None)]
    if value is None:
        raise ValueError("An open outcome cannot be lowered.")
    return [*result, ast.Return(value=value)]


def _receiver(method):
    return (method.args.posonlyargs + method.args.args)[0].arg


def _field(receiver, name, *, store=False):
    return ast.Attribute(value=_name(receiver), attr=name, ctx=ast.Store() if store else ast.Load())


def _doc(method):
    body = method.body if method is not None else []
    return body[:1] if body and interface_shape._doc(body[0]) else []


def _initial(state):
    return ast.Dict(keys=[], values=[]) if state["kind"] == "keyed" else _literal(state["initial"])


def _existing_field(implementation, state):
    init = implementation.current.get("__init__")
    tail = init.body[len(_doc(init)):] if init is not None else []
    if len(tail) != 1 or not isinstance(tail[0], ast.Assign) or len(tail[0].targets) != 1:
        return None
    target, value = tail[0].targets[0], tail[0].value
    try:
        actual = ast.literal_eval(value)
    except (ValueError, TypeError, SyntaxError):
        return None
    expected = {} if state["kind"] == "keyed" else state["initial"]
    if (not isinstance(target, ast.Attribute) or not isinstance(target.value, ast.Name)
            or target.value.id != _receiver(init) or target.attr.startswith("__")
            or type(actual) is not type(expected) or actual != expected):
        return None
    for method in implementation.current.values():
        receiver = _receiver(method)
        reads = {id(node.value) for node in ast.walk(method) if isinstance(node, ast.Attribute)
                 and isinstance(node.value, ast.Name) and node.value.id == receiver and node.attr == target.attr}
        for node in ast.walk(method):
            if isinstance(node, ast.Name) and node.id == receiver and id(node) not in reads:
                return None
    return target.attr


def _methods(program, fixed, current, scope, field_name):
    result = {}
    for name in scope:
        field = _field(_receiver(fixed[name]), field_name)
        body = _doc(current.get(name))
        if name == "__init__":
            result[name] = [*body, _assign(_field(field.value.id, field_name, store=True), _initial(program["state"]))]
            continue
        for branch in program["methods"][name]["branches"]:
            statements = _body(branch, field)
            if branch["when"]["op"] == "always":
                body.extend(statements)
            else:
                body.append(ast.If(test=_condition(branch["when"], field), body=statements, orelse=[]))
        result[name] = body
    return result


def _digest(source):
    return hashlib.sha256(source.encode()).hexdigest()


def prepare(plan, links, frame, source, measured, histories, observer, observer_basis, basis, seen=()):
    """Return one typed trial on an exactly attested incumbent, or decline."""
    program = plan.get("relation", {}).get("factored_program")
    if program is None:
        return None
    digest = _digest(source)
    if measured.get("semantic_execution") != receiver_semantic.execution_receipt(digest, observer_basis, basis, histories):
        return None
    projection = receiver_progress.project(measured, digest, histories, observer)
    if projection is None:
        return None
    try:
        implementation = interface_shape._shape(frame["source"], source, frame["module"], frame.get("methods"))
        fixed = interface_shape._fixed_methods(implementation)
        methods = program["methods"]
        public = {*methods, "__init__"}
        if set(implementation.current) - public or set(implementation.public) != public or fixed.keys() != public:
            return None
        if frame["module"] is not None and not all(receiver_construction._stub(method) for method in implementation.public.values()):
            return None
        candidate_scopes = []
        field_name = _existing_field(implementation, program["state"])
        if field_name is not None:
            fault = receiver_progress.reached(links, measured, digest, histories, observer, basis, plan["basis"],
                                              observer_basis=observer_basis)
            if fault and fault["standing"] == "contradiction":
                candidate_scopes = [[method] for method in fault["scope"] if method in methods]
        elif frame["module"] is None and all(receiver_construction._stub(method) for method in implementation.current.values()) or frame["module"] is not None and all(receiver_construction._stub(method) for method in (
            *implementation.current.values(), *implementation.public.values(),
        )):
            field_name, candidate_scopes = _FIELD, [list(fixed)]
        for scope in candidate_scopes:
            bodies = _methods(program, fixed, implementation.current, scope, field_name)
            allowed_exceptions = {name for name, value in vars(builtins).items()
                                  if isinstance(value, type) and issubclass(value, Exception)}
            required = {node.exc.id for body in bodies.values() for node in _nodes(body) if isinstance(node, ast.Raise)}
            if required - allowed_exceptions:
                continue
            for name, body in bodies.items():
                names = {node.id for node in _nodes(body) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
                generated = names & (required | {"type", "int", "isinstance", "len"})
                parameters = {node.arg for node in ast.walk(fixed[name].args) if isinstance(node, ast.arg)}
                if _TEMP in parameters or generated & (parameters | interface_shape._bindings(implementation.tree).keys()):
                    break
            else:
                patch = interface_shape.apply_bodies(frame["source"], source, frame["module"], bodies, [], frame.get("methods"))
                if patch["outcome"] == "written":
                    candidate = _digest(patch["source"])
                    if candidate != digest and candidate not in seen:
                        warrant = {"type": "compiled_receiver_program", "standing": "implementation_hypothesis",
                                   "authority": plan["basis"], "source_sha256": digest, "candidate_sha256": candidate,
                                   "observer_sha256": observer, "behavior_basis": basis, "scope": scope, "field": field_name,
                                   "protected": sorted(projection["completed"] | projection["tests"])}
                        return {"patch": patch, "warrant": warrant}
    except (AttributeError, KeyError, TypeError, SyntaxError, ValueError, interface_shape._Refusal):
        return None
    return None


def _nodes(statements):
    for statement in statements:
        yield from ast.walk(statement)

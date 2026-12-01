"""Closed finite terms for ``semantic.contract/1``.

``validate(document)`` returns ``semantic_contract:ready`` with a detached wire
contract, exact ``basis`` and scope-resolved ``meaning``, or
``semantic_contract:invalid`` with ``detail``. Basis is SHA-256 of sorted-key
compact JSON; meaning omits obligation sources and normalizes lexical binders.
Neither digest is a proof of equivalence.

``instantiate(definition, role_map, scope)`` returns
``semantic_contract:instantiated`` with a detached ``term``, or the same invalid
receipt. Scope supplies names, not sorts or definition signatures, so this
operation checks wire and scope; full type checking belongs to ``validate``.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from typing import Any


class _Invalid(ValueError):
    pass


# Checked before any hashing, copying via a generic protocol, or interpretation.
_MAX_DEPTH = 64
_MAX_NODES = 32768
_MAX_STRING = 16384
_MAX_TEXT = 1_000_000
_MAX_INTEGER = 1024  # input bits
_MAX_ROLES = 256
_BUILTIN = {"bool": bool, "int": int, "str": str, "null": type(None)}
OUTCOME_SORT = "receiver_outcome"
_ARITY = {
    "add": 2,
    "sub": 2,
    "mul": 2,
    "lt": 2,
    "le": 2,
    "eq": 2,
    "not": 1,
    "and": 2,
    "or": 2,
    "implies": 2,
    "if": 3,
}
_BOOL = ("bool", bool)
_INT = ("int", int)


def _wire(value):
    """Copy a bounded JSON tree, accepting only exact builtin containers/scalars."""
    nodes, text = 0, 0

    def copy(item, depth):
        nonlocal nodes, text
        nodes += 1
        if nodes > _MAX_NODES or depth > _MAX_DEPTH:
            raise _Invalid("wire tree exceeds size or depth bound")
        kind = type(item)
        if kind is dict:
            if len(item) > _MAX_NODES - nodes:
                raise _Invalid("wire object exceeds size bound")
            result = {}
            for key, child in item.items():
                if type(key) is not str:
                    raise _Invalid("wire keys must be exact strings")
                result[copy(key, depth + 1)] = copy(child, depth + 1)
            return result
        if kind is list:
            if len(item) > _MAX_NODES - nodes:
                raise _Invalid("wire array exceeds size bound")
            return [copy(child, depth + 1) for child in item]
        if kind is str:
            if len(item) > _MAX_STRING:
                raise _Invalid("wire string exceeds length bound")
            try:
                text += len(item.encode("utf-8"))
            except UnicodeEncodeError:
                raise _Invalid("wire strings must be valid Unicode") from None
            if text > _MAX_TEXT:
                raise _Invalid("wire text exceeds size bound")
        elif kind is int:
            if item.bit_length() > _MAX_INTEGER:
                raise _Invalid("wire integer exceeds bit bound")
        elif kind is float:
            if not math.isfinite(item):
                raise _Invalid("nonfinite wire number")
        elif kind is not bool and item is not None:
            raise _Invalid("unsupported wire value")
        return item

    return copy(value, 0)


def _fields(value, *fields):
    return (
        type(value) is dict
        and len(value) == len(fields)
        and all(type(key) is str and key in fields for key in value)
    )


def _name(value):
    if type(value) is not str or not value.isidentifier():
        raise _Invalid("expected an identifier")
    return value


def _text(value):
    if type(value) is not str or not value:
        raise _Invalid("expected nonempty text")
    return value


def _digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("ascii")).hexdigest()


def _structural_key(value):
    kind = type(value)
    if kind is list:
        return kind, tuple(map(_structural_key, value))
    if kind is dict:
        return kind, tuple((key, _structural_key(member)) for key, member in sorted(value.items()))
    if kind is float:
        return kind, value.hex()
    return kind, value


def is_outcome(value):
    """Recognize one native outcome channel within an already validated wire."""
    return type(value) is dict and (
        set(value) in ({"return"}, {"projected"}) or set(value) == {"raises"}
        and type(value["raises"]) is str and value["raises"].isidentifier()
    )


def same_outcome(left, right):
    """Match the observer's recursive equality on complete typed outcomes."""
    return _structural_key(left) == _structural_key(right)


def _value_key(value):
    # Same scalar type and value. The basis still preserves the wire spelling
    # of signed zero; unlike Python's untyped equality, True never equals 1.
    return _structural_key(value) if type(value) is dict else (type(value), value)


def _form(term):
    """Return a checked outer form for a term in a checked wire tree."""
    if _fields(term, "literal") and (type(term["literal"]) not in (list, dict) or is_outcome(term["literal"])):
        return "literal", term["literal"], ()
    if _fields(term, "ref"):
        return "ref", _name(term["ref"]), ()
    if _fields(term, "call", "args") and type(term["args"]) is list:
        return "call", _name(term["call"]), term["args"]
    if _fields(term, "op", "args") and type(term["args"]) is list:
        op = _name(term["op"])
        if _ARITY.get(op) != len(term["args"]):
            raise _Invalid(f"unknown operator or wrong arity: {op}")
        return "op", op, term["args"]
    if _fields(term, "quantifier", "binder", "body") or _fields(
        term, "quantifier", "binder", "body", "domain"
    ):
        quantifier = term["quantifier"]
        if quantifier not in ("all", "any"):
            raise _Invalid("unknown quantifier")
        binder = _name(term["binder"])
        return (
            "quantifier",
            (quantifier, binder, _name(term.get("domain", binder))),
            (term["body"],),
        )
    raise _Invalid("malformed term")


def _parameters(definition):
    if (
        not _fields(definition, "parameters", "body")
        or type(definition["parameters"]) is not list
    ):
        raise _Invalid("malformed definition")
    params = tuple(_name(name) for name in definition["parameters"])
    if len(set(params)) != len(params):
        raise _Invalid("duplicate definition parameter")
    return params


def _walk(term):
    tag, value, children = _form(term)
    yield tag, value
    for child in children:
        yield from _walk(child)


# A literal starts with only a scalar kind; a declared role has a nominal sort.
# Literal-only if expressions can likewise be used in a compatible nominal context.
def _merge(first, second):
    if first[1] is not second[1] or (first[0] and second[0] and first[0] != second[0]):
        raise _Invalid("incompatible term sorts")
    return first if first[0] else second


@dataclass(frozen=True)
class _Term:
    tag: str
    value: object
    children: tuple
    kind: tuple
    free: frozenset[int]  # global role indexes; lexical variables never enter this set


def _compile(term, names, kinds, definitions, local=None):
    tag, value, children = _form(term)
    if local is None:
        local = {}
    if tag == "literal":
        return _Term(tag, value, (), (OUTCOME_SORT if is_outcome(value) else None, type(value)), frozenset())
    if tag == "ref":
        if value in local:
            slot, kind = local[value]
            return _Term("local", slot, (), kind, frozenset())
        if value not in names:
            raise _Invalid(f"undeclared role: {value}")
        index = names[value]
        return _Term("global", index, (), kinds[index], frozenset((index,)))
    if tag == "quantifier":
        mode, binder, domain = value
        if domain not in names:
            raise _Invalid(f"undeclared domain role: {domain}")
        index = names[domain]
        # A lexical key can shadow an earlier key; its slot cannot shadow a slot.
        slot = 1 + max((entry[0] for entry in local.values()), default=-1)
        body = _compile(
            children[0],
            names,
            kinds,
            definitions,
            {**local, binder: (slot, kinds[index])},
        )
        _merge(body.kind, _BOOL)
        return _Term(tag, (mode, index), (body,), _BOOL, body.free)

    args = tuple(
        _compile(child, names, kinds, definitions, local) for child in children
    )
    free = frozenset().union(*(child.free for child in args))
    if tag == "call":
        if value not in definitions:
            raise _Invalid(f"unknown definition: {value}")
        formals, body = definitions[value]
        if len(formals) != len(args):
            raise _Invalid(f"wrong definition arity: {value}")
        for expected, actual in zip(formals, args):
            _merge(expected, actual.kind)
        # Argument dependencies may be conservative (unused or in a lazy branch).
        return _Term(tag, value, args, body.kind, free | body.free)
    if value in ("add", "sub", "mul", "lt", "le"):
        for arg in args:
            _merge(arg.kind, _INT)
        kind = _BOOL if value in ("lt", "le") else _INT
    elif value in ("not", "and", "or", "implies"):
        for arg in args:
            _merge(arg.kind, _BOOL)
        kind = _BOOL
    elif value == "if":
        _merge(args[0].kind, _BOOL)
        kind = _merge(args[1].kind, args[2].kind)
    else:  # eq is exact value equality, also defined across scalar kinds.
        kind = _BOOL
    return _Term(tag, value, args, kind, free)


def _normal(term):
    return [term.tag, term.value, [_normal(child) for child in term.children]]


@dataclass(frozen=True)
class _Language:
    names: dict
    kinds: tuple
    domains: tuple
    definitions: dict
    obligations: tuple

    def predicate(self, wire):
        term = _compile(wire, self.names, self.kinds, self.definitions)
        _merge(term.kind, _BOOL)
        return term


def _roles(roles: dict[str, Any]):
    if type(roles) is not dict or len(roles) > _MAX_ROLES:
        raise _Invalid("malformed roles or too many roles")
    names, kinds, domains = {}, [], []
    sort_types = dict(_BUILTIN)
    for name in sorted(roles):
        _name(name)
        role = roles[name]
        if not _fields(role, "sort", "domain"):
            raise _Invalid(f"malformed role: {name}")
        sort, domain = _text(role["sort"]), role["domain"]
        if type(domain) is not list or not domain:
            raise _Invalid(f"expected a nonempty domain: {name}")
        underlying = sort_types.setdefault(sort, type(domain[0]))
        if sort == OUTCOME_SORT:
            if not all(is_outcome(value) for value in domain):
                raise _Invalid(f"expected complete receiver outcome values: {name}")
        elif underlying in (list, dict) or any(
            type(value) is not underlying for value in domain
        ):
            raise _Invalid(f"inconsistent domain scalar types: {name}")
        if len({_value_key(value) for value in domain}) != len(domain):
            raise _Invalid(f"duplicate domain value: {name}")
        names[name] = len(kinds)
        kinds.append((sort, underlying))
        domains.append(tuple(domain))
    return names, tuple(kinds), tuple(domains)


def _definitions(declarations: dict[str, Any], names, kinds):
    if type(declarations) is not dict:
        raise _Invalid("malformed definitions")
    definitions, parameters, graph = {}, {}, {}
    for name in sorted(declarations):
        _name(name)
        declaration = declarations[name]
        parameters[name] = _parameters(declaration)
        if any(param not in names for param in parameters[name]):
            raise _Invalid(f"undeclared definition formal: {name}")
        dependencies = {
            value for tag, value in _walk(declaration["body"]) if tag == "call"
        }
        if dependencies - declarations.keys():
            raise _Invalid(f"unknown dependency of definition: {name}")
        graph[name] = sorted(dependencies)
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError:
        raise _Invalid("cyclic definition dependencies") from None
    for name in order:
        formals = tuple(kinds[names[param]] for param in parameters[name])
        local = {
            param: (index, formals[index])
            for index, param in enumerate(parameters[name])
        }
        body = _compile(declarations[name]["body"], names, kinds, definitions, local)
        definitions[name] = (formals, body)
    return definitions


def _prepare(document):
    doc = _wire(document)
    if not _fields(doc, "format", "id", "roles", "definitions", "obligations"):
        raise _Invalid("malformed contract")
    if doc["format"] != "semantic.contract/1":
        raise _Invalid("unknown contract format")
    _text(doc["id"])
    names, kinds, domains = _roles(doc["roles"])
    definitions = _definitions(doc["definitions"], names, kinds)
    if type(doc["obligations"]) is not list:
        raise _Invalid("malformed obligations")
    ids, obligations = set(), []
    for obligation in doc["obligations"]:
        if not _fields(obligation, "id", "source", "predicate"):
            raise _Invalid("malformed obligation")
        name = _text(obligation["id"])
        _text(obligation["source"])
        if name in ids:
            raise _Invalid(f"duplicate obligation ID: {name}")
        ids.add(name)
        term = _compile(obligation["predicate"], names, kinds, definitions)
        _merge(term.kind, _BOOL)
        obligations.append((name, term))
    meaning = {
        **doc,
        "definitions": {
            name: [[kind[0] for kind in formals], _normal(body)]
            for name, (formals, body) in definitions.items()
        },
        "obligations": [[name, _normal(term)] for name, term in obligations],
    }
    ready = {
        "code": "semantic_contract:ready",
        "contract": doc,
        "basis": _digest(doc),
        "meaning": _digest(meaning),
    }
    return ready, _Language(names, kinds, domains, definitions, tuple(obligations))


def validate(document) -> dict:
    try:
        ready, _ = _prepare(document)
        return ready
    except _Invalid as exc:
        return {"code": "semantic_contract:invalid", "detail": str(exc)}


def _scope_names(scope):
    kind = type(scope)
    if (
        not (
            kind is list
            or kind is tuple
            or kind is set
            or kind is frozenset
            or kind is dict
            or kind is type({}.keys())
        )
        or len(scope) > _MAX_NODES
    ):
        raise _Invalid("scope must be a bounded collection of names")
    return {_name(name) for name in _wire(list(scope))}


def _term_names(term, allowed, domains, occupied, bound=frozenset(), uses=None):
    """Check scoping and collect free references, not domain selectors."""
    tag, value, children = _form(term)
    if tag == "ref":
        if value not in allowed and value not in bound:
            raise _Invalid(f"out-of-scope reference: {value}")
        occupied.add(value)
        return {value} if value not in bound else set()
    if tag == "quantifier":
        _, binder, domain = value
        if domain not in domains:
            raise _Invalid(f"out-of-scope domain: {domain}")
        occupied.update((binder, domain))
        bound = bound | {binder}
    refs = set()
    for child in children:
        refs.update(_term_names(child, allowed, domains, occupied, bound, uses))
    if uses is not None and tag == "quantifier":
        uses[id(term)] = refs
    return refs


def _substitute(body, arguments, free, occupied, uses):
    counter = 0

    def visit(term, local):
        nonlocal counter
        tag, value, children = _form(term)
        if tag == "ref":
            if value in local:
                return {"ref": local[value]}
            return arguments.get(value, term)
        if tag == "quantifier":
            _, binder, domain = value
            chosen = binder
            if any(
                binder in free[formal] for formal in uses[id(term)] & arguments.keys()
            ):
                while True:
                    chosen = f"_q{counter}"
                    counter += 1
                    if chosen not in occupied:
                        break
                occupied.add(chosen)
            result = {
                **term,
                "binder": chosen,
                "body": visit(children[0], {**local, binder: chosen}),
            }
            if chosen != binder:
                result["domain"] = domain
            return result
        if tag in ("call", "op"):
            return {**term, "args": [visit(child, local) for child in children]}
        return term

    return visit(body, {})


def instantiate(definition, role_map, scope) -> dict:
    try:
        definition, role_map = _wire(definition), _wire(role_map)
        params = set(_parameters(definition))
        if type(role_map) is not dict or role_map.keys() != params:
            raise _Invalid("argument map must bind exactly the formals")
        names = _scope_names(scope)
        visible = names | params
        occupied, uses = visible.copy(), {}
        _term_names(definition["body"], visible, visible, occupied, uses=uses)
        free = {
            name: _term_names(term, names, names, occupied)
            for name, term in role_map.items()
        }
        term = _wire(_substitute(definition["body"], role_map, free, occupied, uses))
        return {"code": "semantic_contract:instantiated", "term": term}
    except _Invalid as exc:
        return {"code": "semantic_contract:invalid", "detail": str(exc)}

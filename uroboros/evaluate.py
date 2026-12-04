"""Evaluation of terms over an assignment (docs/INTENT_LANGUAGE.md, The solver; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 7):
    Undefined(reason): frozen dataclass; the value of a term that cannot be evaluated, with its reason.
    evaluate(term, env, relations=None) -> object | Undefined.
        Lit: its value. Role: env[name]. AtEvent: env["role@event"]. Var: the enclosing quantifier's binding.
        Apply: expanded (terms, relations) and evaluated. Quant: iterates env[domain], all and any short-circuit.
        Op: Python semantics, except eq and ne use values.same, in and not_in use membership by values.same, and and
        or short-circuit over Booleans, and ifelse evaluates only the chosen branch. Any Python exception inside an
        operator is Undefined("<op>: <ExceptionName>"). An Undefined argument propagates (the first one wins). A
        non-bool condition for and, or, not and ifelse is Undefined("not boolean: <op>").
        An unknown or recursive relation raises ValueError (from relations.expand), deliberately and not as
        Undefined: it is a malformed contract, which the checker rejects before evaluation.

Standard library only.
"""

import operator
from dataclasses import dataclass

from uroboros import values
from uroboros.relations import Relation, expand
from uroboros.terms import AtEvent, Apply, Lit, Op, Quant, Role, Var

_BINARY = {
    "add": operator.add,
    "sub": operator.sub,
    "mul": operator.mul,
    "truediv": operator.truediv,
    "floordiv": operator.floordiv,
    "mod": operator.mod,
    "lt": operator.lt,
    "le": operator.le,
    "gt": operator.gt,
    "ge": operator.ge,
    "getitem": operator.getitem,
}

_BUILTIN = {
    "len": len,
    "abs": abs,
    "sorted": sorted,
    "sum": sum,
    "round": round,
    "min": min,
    "max": max,
}


@dataclass(frozen=True)
class Undefined:
    reason: str


def evaluate(term, env: dict[str, object], relations: dict[str, Relation] | None = None) -> object | Undefined:
    return _eval(term, env, relations or {}, {})


def _eval(term, env: dict, relations: dict, local: dict):
    if isinstance(term, Lit):
        return term.value
    if isinstance(term, Role):
        if term.name in env:
            return env[term.name]
        return Undefined(f"unbound: {term.name}")
    if isinstance(term, AtEvent):
        key = f"{term.role}@{term.event}"
        if key in env:
            return env[key]
        return Undefined(f"unbound: {key}")
    if isinstance(term, Var):
        if term.name in local:
            return local[term.name]
        return Undefined(f"unbound: {term.name}")
    if isinstance(term, Apply):
        return _eval(expand(term, relations), env, relations, local)
    if isinstance(term, Quant):
        return _quant(term, env, relations, local)
    if isinstance(term, Op):
        return _op(term, env, relations, local)
    raise TypeError(f"not a term: {term!r}")


def _quant(term: Quant, env: dict, relations: dict, local: dict):
    if term.domain not in env:
        return Undefined(f"unbound: {term.domain}")
    try:
        items = list(env[term.domain])
    except TypeError:
        return Undefined(f"not iterable: {term.domain}")
    stop_on = term.kind == "any"  # any stops on True; all stops on False
    for item in items:
        value = _eval(term.body, env, relations, {**local, term.binder: item})
        if isinstance(value, Undefined):
            return value
        if not isinstance(value, bool):
            return Undefined(f"not boolean: {term.kind}")
        if value is stop_on:
            return stop_on
    return not stop_on


def _op(term: Op, env: dict, relations: dict, local: dict):
    name = term.name
    if name in ("and", "or"):
        return _logic(term, env, relations, local)
    if name == "ifelse":
        cond = _eval(term.args[0], env, relations, local)
        if isinstance(cond, Undefined):
            return cond
        if not isinstance(cond, bool):
            return Undefined("not boolean: ifelse")
        return _eval(term.args[1] if cond else term.args[2], env, relations, local)
    args = []
    for arg in term.args:
        value = _eval(arg, env, relations, local)
        if isinstance(value, Undefined):
            return value
        args.append(value)
    try:
        return _apply_op(name, args)
    except Exception as exc:  # any Python failure inside an operator is an undefined value, with its name
        return Undefined(f"{name}: {type(exc).__name__}")


def _logic(term: Op, env: dict, relations: dict, local: dict):
    # and stops on False and or stops on True; a non-bool or an undefined operand ends the evaluation.
    stop_on = term.name == "or"
    for arg in term.args:
        value = _eval(arg, env, relations, local)
        if isinstance(value, Undefined):
            return value
        if not isinstance(value, bool):
            return Undefined(f"not boolean: {term.name}")
        if value is stop_on:
            return stop_on
    return not stop_on


def _apply_op(name: str, args: list):
    if name in _BINARY:
        return _BINARY[name](*args)
    if name == "neg":
        return -args[0]
    if name == "eq":
        return values.same(args[0], args[1])
    if name == "ne":
        return not values.same(args[0], args[1])
    if name == "in":
        return _member(args[0], args[1])
    if name == "not_in":
        return not _member(args[0], args[1])
    if name == "not":
        if not isinstance(args[0], bool):
            return Undefined("not boolean: not")
        return not args[0]
    if name in _BUILTIN:
        return _BUILTIN[name](*args)
    raise ValueError(f"unknown operator: {name}")


def _member(item, container) -> bool:
    return any(values.same(item, element) for element in container)

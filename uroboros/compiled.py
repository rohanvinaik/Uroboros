"""A term compiled once to a closure (docs/BUILD_SPEC.md, Phase 2S, performance; no behaviour change).

Frozen interface.
    compile_term(term) -> Callable[[dict], object]. compile_term(t)(env) is evaluate(t, env) for every term and env: the same
        value, the same Undefined and its reason, the same exceptions (a malformed relation use raises ValueError). The
        interpreter in evaluate.py is the reference; this is evaluated by the same rules, with the walk over the term done once.
        An Apply, a Quant or a Comp is left to the interpreter (relations are not supplied here, so an Apply is a malformed contract
        and raises as it does there).

Dependencies: evaluate (the reference and the operator semantics), terms, values. Standard library and the package's own modules only.
"""

from collections.abc import Callable
from typing import Any

from uroboros import values
from uroboros.evaluate import (UNLISTED, Undefined, _BINARY, _apply_op, _defined, _eval, _read, _unlisted_op)
from uroboros.terms import AtEvent, Apply, Comp, Lit, Op, Quant, Role, Var

Closure = Callable[[dict, dict], Any]  # (env, the quantifier bindings) -> the interpreter's value, UNLISTED included


def compile_term(term) -> Callable[[dict], object]:
    run = _compile(term)
    return lambda env: _defined(run(env, {}))


def _compile(term) -> Closure:
    if isinstance(term, Lit):
        value = term.value
        return lambda env, local: value
    if isinstance(term, Role):
        name = term.name
        return lambda env, local: _read(env, name)
    if isinstance(term, AtEvent):
        key = f"{term.role}@{term.event}"
        return lambda env, local: _read(env, key)
    if isinstance(term, Var):
        name = term.name
        return lambda env, local: _read(local, name)
    if isinstance(term, Op):
        return _compile_op(term)
    if isinstance(term, (Apply, Quant, Comp)):
        return lambda env, local: _eval(term, env, {}, local)
    raise TypeError(f"not a term: {term!r}")


def _compile_op(term: Op) -> Closure:
    name = term.name
    if name in ("and", "or"):
        return _compile_logic(term)
    arguments = [_compile(arg) for arg in term.args]
    if name == "ifelse":
        return _compile_ifelse(arguments)
    if len(arguments) == 2:
        return _compile_binary(name, arguments[0], arguments[1])
    return _compile_general(name, arguments)


def _compile_ifelse(arguments: list[Closure]) -> Closure:
    cond, then, other = arguments

    def run(env: dict, local: dict):
        chosen = _defined(cond(env, local))
        if isinstance(chosen, Undefined):
            return chosen
        if not isinstance(chosen, bool):
            return Undefined("not boolean: ifelse")
        return then(env, local) if chosen else other(env, local)

    return run


def _compile_logic(term: Op) -> Closure:
    arguments = [_compile(arg) for arg in term.args]
    decisive = term.name == "or"
    kind = term.name

    def run(env: dict, local: dict):
        unresolved: Undefined | None = None
        for argument in arguments:
            value = _defined(argument(env, local))
            if isinstance(value, Undefined):
                unresolved = unresolved or value
            elif not isinstance(value, bool):
                unresolved = unresolved or Undefined(f"not boolean: {kind}")
            elif value is decisive:
                return decisive
        return unresolved if unresolved is not None else not decisive

    return run


def _binary_function(name: str) -> Callable[[Any, Any], Any]:
    if name in _BINARY:
        return _BINARY[name]
    if name == "eq":
        return values.same
    if name == "ne":
        return lambda a, b: not values.same(a, b)
    return lambda a, b: _apply_op(name, [a, b])


def _compile_binary(name: str, left: Closure, right: Closure) -> Closure:
    apply = _binary_function(name)

    def run(env: dict, local: dict):
        a = left(env, local)
        if isinstance(a, Undefined):
            return a
        b = right(env, local)
        if isinstance(b, Undefined):
            return b
        if a is UNLISTED or b is UNLISTED:
            return _unlisted_op(name, [a, b])
        try:
            return apply(a, b)
        except Exception as exc:  # as evaluate._op: any Python failure inside an operator is an undefined value
            return Undefined(f"{name}: {type(exc).__name__}")

    return run


def _compile_general(name: str, arguments: list[Closure]) -> Closure:
    def run(env: dict, local: dict):
        args = []
        for argument in arguments:
            value = argument(env, local)
            if isinstance(value, Undefined):
                return value
            args.append(value)
        if any(arg is UNLISTED for arg in args):
            return _unlisted_op(name, args)
        try:
            return _apply_op(name, args)
        except Exception as exc:
            return Undefined(f"{name}: {type(exc).__name__}")

    return run


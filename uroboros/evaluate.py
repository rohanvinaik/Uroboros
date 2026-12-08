"""Evaluation of terms over an assignment (docs/INTENT_LANGUAGE.md, The solver; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 7):
    Undefined(reason): frozen dataclass; the value of a term that cannot be evaluated, with its reason.
    evaluate(term, env, relations=None) -> object | Undefined.
        Lit: its value. Role: env[name]. AtEvent: env["role@event"]. Var: the enclosing quantifier's binding.
        Apply: expanded (terms, relations) and evaluated. Quant: iterates env[domain] (all and any stop on a decisive element).
        Op: Python semantics, except eq and ne use values.same; in and not_in are substring when both operands are
        str, else membership by values.same in a list, tuple, set, frozenset or the keys of a dict (anything else
        is a TypeError); getitem on a dict looks the key up by values.same, and on a list, tuple or str takes an int
        that is not a bool; and and or are Kleene (and: False if any operand is False, else Undefined if any is, else True; or the dual; a non-bool
        operand counts as Undefined), all and any over a domain likewise, a set or frozenset domain taken in order of
        (type name, repr); and ifelse evaluates only the chosen branch, Undefined on an Undefined condition.
        A Raised (values.Raised, S15) is a value a term may end in, and is compared by values.same under eq, ne, in and
        not_in (also as an element of a literal container). Every other operator with a Raised argument, or a Raised as
        the container of in or not_in, is Undefined("raised"), and so is a Raised operand of and, or, not, ifelse or a
        quantifier (S16). A Raised is not UNLISTED: a term may end in it.
        UNLISTED is the extra member of an open solver domain (solver.Domain): a value no assertion names. It differs
        from every named value (eq False, ne True, in False, not_in True, either argument order) and is Undefined
        against another UNLISTED (eq, ne), as the container of in and not_in, and as the item of a substring test. Every other operator touching it, a
        Quant domain bound to it, and a term that ends in it are Undefined("unlisted"). Any Python exception inside an
        operator is Undefined("<op>: <ExceptionName>"). An Undefined argument propagates (the first one wins). A
        non-bool condition for and, or, not and ifelse is Undefined("not boolean: <op>").
        An unknown or recursive relation raises ValueError (from relations.expand), deliberately and not as
        Undefined: it is a malformed contract, which the checker rejects before evaluation.

Standard library only.
"""

import math
import operator
from dataclasses import dataclass

from uroboros import values
from uroboros.relations import Relation, expand
from uroboros.terms import AtEvent, Apply, Comp, Lit, Op, Quant, Role, Var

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


class _Unlisted:
    """The extra member of an open domain: every value the domain does not list."""

    def __repr__(self) -> str:
        return "UNLISTED"


UNLISTED = _Unlisted()


def evaluate(term, env: dict[str, object], relations: dict[str, Relation] | None = None) -> object | Undefined:
    return _defined(_eval(term, env, relations or {}, {}))


def _defined(value):
    """UNLISTED is not a value a term can end in: as a result it is Undefined("unlisted")."""
    return Undefined("unlisted") if value is UNLISTED else value


def _eval(term, env: dict, relations: dict, local: dict):
    if isinstance(term, Lit):
        return term.value
    if isinstance(term, Role):
        return _read(env, term.name)
    if isinstance(term, AtEvent):
        return _read(env, f"{term.role}@{term.event}")
    if isinstance(term, Var):
        return _read(local, term.name)
    if isinstance(term, Apply):
        return _eval(expand(term, relations), env, relations, local)
    if isinstance(term, Quant):
        return _quant(term, env, relations, local)
    if isinstance(term, Comp):
        return _comp(term, env, relations, local)
    if isinstance(term, Op):
        return _op(term, env, relations, local)
    raise TypeError(f"not a term: {term!r}")


def _comp(term: Comp, env: dict, relations: dict, local: dict):
    """A selection or mapping (Phase 2M, unit 3). The source must be a sequence (a set in order). filter keeps, in order, the
    elements at which the body is True; an element at which it is not a bool, or is Undefined, makes the whole Undefined
    (membership unknown is not false). map is the body's value at each element, Undefined if any is."""
    source = _defined(_eval(term.source, env, relations, local))
    if isinstance(source, Undefined):
        return source
    if not isinstance(source, (list, tuple, set, frozenset, str)):
        return Undefined(f"{term.kind}: not a sequence")
    kept: list = []
    for item in ordered(source):
        value = _defined(_eval(term.body, env, relations, {**local, term.binder: item}))
        if isinstance(value, Undefined):
            return value
        if term.kind == "map":
            kept.append(value)
        elif not isinstance(value, bool):
            return Undefined("not boolean: filter")
        elif value:
            kept.append(item)
    return kept


def _read(scope: dict, key: str):
    """The bound value (possibly UNLISTED, which only an operator may read), or Undefined when unbound."""
    if key not in scope:
        return Undefined(f"unbound: {key}")
    return scope[key]


def _quant(term: Quant, env: dict, relations: dict, local: dict):
    domain = _defined(_read(env, term.domain))
    if isinstance(domain, Undefined):
        return domain
    try:
        items = ordered(domain)
    except TypeError:
        return Undefined(f"not iterable: {term.domain}")
    decisive = term.kind == "any"  # any is decided by a True element; all by a False one
    unresolved: Undefined | None = None
    for item in items:
        value = _defined(_eval(term.body, env, relations, {**local, term.binder: item}))
        if isinstance(value, Undefined):
            unresolved = unresolved or value
        elif values.is_raised(value):
            unresolved = unresolved or Undefined("raised")
        elif not isinstance(value, bool):
            unresolved = unresolved or Undefined(f"not boolean: {term.kind}")
        elif value is decisive:
            return decisive
    return unresolved if unresolved is not None else not decisive


def ordered(domain) -> list:
    """The domain's elements; a set or frozenset in a deterministic order, sorted by (type name, repr)."""
    if isinstance(domain, (set, frozenset)):
        return sorted(domain, key=lambda item: (type(item).__name__, repr(item)))
    return list(domain)


def _op(term: Op, env: dict, relations: dict, local: dict):
    name = term.name
    if name in ("and", "or"):
        return _logic(term, env, relations, local)
    if name == "ifelse":
        cond = _defined(_eval(term.args[0], env, relations, local))
        if isinstance(cond, Undefined):
            return cond
        if values.is_raised(cond):
            return Undefined("raised")
        if not isinstance(cond, bool):
            return Undefined("not boolean: ifelse")
        return _eval(term.args[1] if cond else term.args[2], env, relations, local)
    args = []
    for arg in term.args:
        value = _eval(arg, env, relations, local)
        if isinstance(value, Undefined):
            return value
        args.append(value)
    if any(arg is UNLISTED for arg in args):
        return _unlisted_op(name, args)
    if _raised_undefined(name, args):
        return Undefined("raised")
    try:
        return _apply_op(name, args)
    except Exception as exc:  # any Python failure inside an operator is an undefined value, with its name
        return Undefined(f"{name}: {type(exc).__name__}")


_RAISED_OPERATORS = frozenset({"eq", "ne", "in", "not_in"})


def _raised_undefined(name: str, args: list) -> bool:
    """A Raised argument makes an operator Undefined, except that eq, ne, in and not_in take a Raised as an element;
    in and not_in with a Raised container are Undefined too."""
    if not any(values.is_raised(arg) for arg in args):
        return False
    if name not in _RAISED_OPERATORS:
        return True
    return name in ("in", "not_in") and values.is_raised(args[1])


def _logic(term: Op, env: dict, relations: dict, local: dict):
    """Kleene, whatever the operand order: and is False if any operand is False, else Undefined if any is, else True;
    or is True if any is True, else Undefined if any is, else False. A non-bool operand counts as Undefined."""
    decisive = term.name == "or"
    unresolved: Undefined | None = None
    for arg in term.args:
        value = _defined(_eval(arg, env, relations, local))
        if isinstance(value, Undefined):
            unresolved = unresolved or value
        elif values.is_raised(value):
            unresolved = unresolved or Undefined("raised")
        elif not isinstance(value, bool):
            unresolved = unresolved or Undefined(f"not boolean: {term.name}")
        elif value is decisive:
            return decisive
    return unresolved if unresolved is not None else not decisive


def _unlisted_op(name: str, args: list):
    """An operator with an UNLISTED argument. UNLISTED is a value no assertion names, so it differs from any named
    value (eq False, ne True, in False, not_in True) but may or may not equal another UNLISTED. Anything else is
    Undefined("unlisted")."""
    if name in ("eq", "ne"):
        if args[0] is UNLISTED and args[1] is UNLISTED:
            return Undefined("unlisted")
        return name == "ne"
    if name in ("in", "not_in"):
        container = args[1]
        if container is UNLISTED or isinstance(container, str):
            return Undefined("unlisted")
        if not isinstance(container, (str, list, tuple, set, frozenset, dict)):
            return Undefined(f"{name}: TypeError")
        return name == "not_in"
    return Undefined("unlisted")


def _apply_op(name: str, args: list):
    if name in _INTERNAL:
        return _apply_internal(name, args)
    if name in _BINARY:
        return _BINARY[name](*args)
    if name == "getitem":
        return _getitem(args[0], args[1])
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
    if name in _STATE:
        return _apply_state(name, args)
    if name in ("all", "any"):
        return _sequence_quant(name, args[0])
    raise ValueError(f"unknown operator: {name}")


def _sequence_quant(name: str, items):
    """all and any, unary, over a list or tuple of Booleans, with the Kleene rules of a Quant (Phase 2M, unit 3): one False
    decides all and one True decides any; an Undefined or non-bool element is unresolved."""
    if not isinstance(items, (list, tuple)):
        return Undefined(f"{name}: not a sequence")
    decisive = name == "any"
    unresolved: Undefined | None = None
    for value in items:
        if isinstance(value, Undefined):
            unresolved = unresolved or value
        elif values.is_raised(value):
            unresolved = unresolved or Undefined("raised")
        elif not isinstance(value, bool):
            unresolved = unresolved or Undefined(f"not boolean: {name}")
        elif value is decisive:
            return decisive
    return unresolved if unresolved is not None else not decisive


_INTERNAL = frozenset({"distinct", "floor", "ceil", "trunc", "round_half_up", "fmod"})

_STATE = frozenset({"put", "delete", "adjoin", "append", "tail"})


def _apply_state(name: str, args: list):
    """The terms over a state (Phase 2M, unit 2). Keys and elements are matched by values.same, as getitem on a dict is.
    delete and tail are partial: Undefined where the key, element or sequence is absent or empty (never False)."""
    if name == "put":
        return _put(args[0], args[1], args[2])
    if name == "delete":
        return _delete(args[0], args[1])
    if name == "adjoin":
        if not isinstance(args[0], (set, frozenset)):
            return Undefined("adjoin: not a set")
        return set(args[0]) if _has_same(args[0], args[1]) else set(args[0]) | {args[1]}
    if name == "append":
        if not isinstance(args[0], list):
            return Undefined("append: not a list")
        return args[0] + [args[1]]
    return args[0][1:] if isinstance(args[0], list) and args[0] else Undefined("tail: empty")


def _has_same(container, item) -> bool:
    return any(values.same(item, element) for element in container)


def _put(mapping, key, value):
    """The dict with key mapped to value; an existing key equal under values.same is replaced, else added. A result that
    cannot be held as a dict (two keys equal under == but not under values.same) is a collision."""
    if not isinstance(mapping, dict):
        return Undefined("put: not a map")
    matches = [candidate for candidate in mapping if values.same(candidate, key)]
    if matches:
        return {**mapping, matches[0]: value}
    result = {**mapping, key: value}
    return result if len(result) == len(mapping) + 1 else Undefined("put: key collision")


def _delete(container, item):
    """A dict without the key, or a set or frozenset without the element; Undefined when it is absent."""
    if isinstance(container, dict):
        if not any(values.same(candidate, item) for candidate in container):
            return Undefined("delete: absent")
        return {key: value for key, value in container.items() if not values.same(key, item)}
    if isinstance(container, (set, frozenset)):
        if not _has_same(container, item):
            return Undefined("delete: absent")
        return type(container)(element for element in container if not values.same(element, item))
    return Undefined("delete: not a map or set")

_ROUNDERS = {"floor": math.floor, "ceil": math.ceil, "trunc": math.trunc}


def _is_number(value) -> bool:
    """An int or a float; a bool is not a number here (it is its own sort)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _apply_internal(name: str, args: list):
    """The internal operators (terms.OPS). A non-number is Undefined, not an exception; a list or tuple is required by
    distinct, and any Python failure (a TypeError from distinct, a ValueError from fmod by zero) is caught by _op."""
    if name == "distinct":
        return _distinct(args[0])
    if name == "fmod":
        return _fmod(args[0], args[1])
    return _rounding(name, args[0])


def _rounding(name: str, value):
    if not _is_number(value):
        return Undefined(f"{name}: not a number")
    if name == "round_half_up":
        return _round_half_up(value)
    return _ROUNDERS[name](value)


def _round_half_up(value):
    """An int is its own rounding. A float rounds to the nearest integer, a half going up: floor, then one more when the
    fraction is at least one half. The fraction x - floor(x) is exact for floats, so no sum rounds across the half."""
    if isinstance(value, int):
        return value
    floor = math.floor(value)
    return floor + 1 if value - floor >= 0.5 else floor


def _distinct(seq) -> list:
    """The elements of a list or tuple, each kept at its first occurrence, equal by values.same."""
    if not isinstance(seq, (list, tuple)):
        raise TypeError("distinct takes a list or a tuple")
    kept: list = []
    for item in seq:
        if not any(values.same(item, earlier) for earlier in kept):
            kept.append(item)
    return kept


def _fmod(a, b):
    """Two ints: exact integer arithmetic, truncated toward zero, the sign of the dividend (as math.fmod). Otherwise
    math.fmod on the floats. A zero divisor is a Python ZeroDivisionError or ValueError, caught as Undefined by _op."""
    if not (_is_number(a) and _is_number(b)):
        return Undefined("fmod: not a number")
    if type(a) is int and type(b) is int:
        remainder = abs(a) % abs(b)
        return remainder if a >= 0 else -remainder
    return math.fmod(a, b)


def _member(item, container) -> bool:
    """Substring when both are str; otherwise membership by values.same in a list, tuple, set, frozenset or the keys
    of a dict. Anything else is a TypeError, so Undefined."""
    if isinstance(container, str):
        if not isinstance(item, str):
            raise TypeError("a str contains only a str")
        return item in container
    if isinstance(container, (list, tuple, set, frozenset, dict)):
        return any(values.same(item, element) for element in container)
    raise TypeError("not a container")


def _getitem(container, key):
    """A dict is read by values.same on the key; a list, tuple or str by an int that is not a bool."""
    if isinstance(container, dict):
        for candidate, value in container.items():
            if values.same(key, candidate):
                return value
        raise KeyError(key)
    if isinstance(container, (list, tuple, str)):
        if type(key) is not int:
            raise TypeError("an index is an int")
        return container[key]
    raise TypeError("not subscriptable")

"""Outcome and type operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 5).

Frozen interface (L3, unit 5): OPERATORS: return_or_raise, exception_class, exact_type, result_relation (family
"Outcome and type"). return_or_raise and exception_class act on the histories' expectations; exact_type and
result_relation act on literal and equality terms. The exception classes an operator may name are KeyError,
ValueError, IndexError and TypeError, plus those the history names. Standard library only.
"""

import dataclasses
import re

from uroboros import histories, obligations, terms, values
from uroboros.operators import (
    Generated,
    Operator,
    history_variant,
    results,
    term_at,
    term_sites,
    vary_terms,
)
from uroboros.terms import Lit, Op, Role, Term
from uroboros.values import Raised

FAMILY = "Outcome and type"
STANDARD_EXCEPTIONS = ("KeyError", "ValueError", "IndexError", "TypeError")


def _history_expects(ob) -> tuple[histories.Expect, ...]:
    return ob.history.expects if isinstance(ob, obligations.HistoryObligation) else ()


def _exception_names(ob) -> tuple[str, ...]:
    """The exception classes the history names, in order of first mention."""
    names: list[str] = []
    for expect in _history_expects(ob):
        if expect.kind == "raise" and expect.exception is not None and expect.exception not in names:
            names.append(expect.exception)
    return tuple(names)


def _without(items: tuple, index: int) -> tuple:
    return items[:index] + items[index + 1 :]


def _replaced(items: tuple, index: int, new) -> tuple:
    return items[:index] + (new,) + items[index + 1 :]


def _read_calls(ob, term: Term) -> tuple[histories.Call, ...]:
    """The calls whose result role the term reads."""
    roles = terms.free_roles(term)
    return tuple(call for call in ob.history.calls if call.result is not None and call.result in roles)


def _add(variants: list, skipped: list, outcome) -> None:
    """Adds an (site, description, obligation) variant, or records the skip when its history is refused."""
    if isinstance(outcome, str):
        skipped.append(outcome)
    elif outcome is not None:
        variants.append(outcome)


def _raised_of(arg: object) -> Raised | None:
    """The Raised a literal operand holds, or None."""
    if isinstance(arg, Lit) and isinstance(arg.value, Raised):
        return arg.value
    return None


def _raise_literal_index(args: tuple) -> int | None:
    """The position of the raise literal among an eq or ne's operands, or None."""
    for index, arg in enumerate(args):
        if _raised_of(arg) is not None:
            return index
    return None


_RESULT_ROLE = re.compile(r"result_*")


def result_role_of(roles: dict[str, str]) -> str | None:
    """The callable's result role among its roles: brief.roles_for inserts it last, named "result" with underscores
    while a parameter takes the name. None when the last role is not a result name (no declared return)."""
    if not roles:
        return None
    last = next(reversed(roles))
    return last if _RESULT_ROLE.fullmatch(last) else None


def raise_body(ob, roles: dict[str, str]) -> tuple[str, str] | None:
    """(operator, exception) when an expression obligation's body is eq or ne of the result role and a raise literal,
    in either order (S20); None for any other obligation, body or role."""
    if not isinstance(ob, obligations.Obligation):
        return None
    body = ob.body
    if not (isinstance(body, Op) and body.name in ("eq", "ne") and len(body.args) == 2):
        return None
    result = result_role_of(roles)
    if not any(isinstance(arg, Role) and arg.name == result for arg in body.args):
        return None
    index = _raise_literal_index(body.args)
    if index is None:
        return None
    raised = _raised_of(body.args[index])
    assert raised is not None
    return body.name, raised.exception


def _raise_body_variant(ob, body: Op, site: str, description: str):
    """(site, description, varied) with the body replaced; a ValueError from the obligation is the one refusal."""
    try:
        return (site, description, dataclasses.replace(ob, body=body))
    except ValueError as exc:
        return f"{site}: {exc}"


def _return_or_raise_on_raise_body(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    footprint = ("raise", "return")
    found = raise_body(ob, roles)
    if found is None:
        return results("return_or_raise", FAMILY, footprint, ob, ())
    op, exception = found
    flipped = "ne" if op == "eq" else "eq"
    variants: list = []
    skipped: list[str] = []
    description = f"body: {op} -> {flipped} (raises {exception})"
    _add(variants, skipped, _raise_body_variant(ob, Op(flipped, ob.body.args), "body", description))
    return results("return_or_raise", FAMILY, footprint, ob, tuple(variants), skipped)


def _exception_class_on_raise_body(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    found = raise_body(ob, roles)
    if found is None:
        return results("exception_class", FAMILY, ("raise",), ob, ())
    _op, current = found
    index = _raise_literal_index(ob.body.args)
    assert index is not None
    names: list[str] = list(STANDARD_EXCEPTIONS)
    if current not in names:
        names.append(current)
    variants: list = []
    skipped: list[str] = []
    for name in names:
        if name == current:
            continue
        args = ob.body.args[:index] + (Lit(Raised(name)),) + ob.body.args[index + 1 :]
        description = f"body: raise {current} -> {name}"
        _add(variants, skipped, _raise_body_variant(ob, Op(ob.body.name, args), "body", description))
    return results("exception_class", FAMILY, ("raise",), ob, tuple(variants), skipped)


def return_or_raise(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    footprint = ("raise", "return")
    if not isinstance(ob, obligations.HistoryObligation):
        return _return_or_raise_on_raise_body(ob, roles)
    variants: list = []
    skipped: list[str] = []
    expects = ob.history.expects
    names = _exception_names(ob)
    for index, expect in enumerate(expects):
        site = f"expect/{index}"
        if expect.kind == "raise":
            outcome = history_variant(ob, _without(expects, index), site, f"{site}: raise {expect.exception} removed")
            _add(variants, skipped, outcome)
        elif expect.kind == "assert" and expect.term is not None:
            for call in _read_calls(ob, expect.term):
                for name in names:
                    new = histories.Expect(call.event, "raise", exception=name)
                    description = f"{site}: assert replaced by {call.event} raising {name}"
                    _add(variants, skipped, history_variant(ob, _replaced(expects, index, new), site, description))
    return results("return_or_raise", FAMILY, footprint, ob, tuple(variants), skipped)


def exception_class(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    if isinstance(ob, obligations.Obligation):
        return _exception_class_on_raise_body(ob, roles)
    variants: list = []
    skipped: list[str] = []
    expects = _history_expects(ob)
    for index, expect in enumerate(expects):
        if expect.kind != "raise" or expect.exception is None:
            continue
        site = f"expect/{index}"
        for name in STANDARD_EXCEPTIONS:
            if name == expect.exception:
                continue
            new = histories.Expect(expect.event, "raise", exception=name)
            description = f"{site}: raise {expect.exception} -> {name}"
            _add(variants, skipped, history_variant(ob, _replaced(expects, index, new), site, description))
    return results("exception_class", FAMILY, ("raise",), ob, tuple(variants), skipped)


def _float_or_none(value: int) -> float | None:
    """The float of an int, or None when it is too large for a float (the variant is skipped)."""
    try:
        return float(value)
    except OverflowError:
        return None


def _exact_values(value: object) -> tuple[object, ...]:
    """The typed neighbours of a literal value (exact_type). An int too large for a float has no float neighbour."""
    if type(value) is int:
        as_float = _float_or_none(value)
        neighbours: tuple[object, ...] = () if as_float is None else (as_float,)
        return neighbours + (bool(value),) if value in (0, 1) else neighbours
    if type(value) is bool:
        return (int(value),)
    if type(value) is float and value.is_integer():
        return (int(value),)
    if type(value) is list:
        return (tuple(value), None) if not value else (tuple(value),)
    if type(value) is tuple:
        return (list(value),)
    if value is None:
        return ([],)
    return ()


def _exact_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    """A literal in a value position. Operands of and, or and not, and an ifelse condition are Boolean positions:
    a literal there is a guard, not a meaning, so it is not retyped (the lead's decision, not a ruling of Rohan's)."""
    if not isinstance(sub, Lit):
        return ()
    if path:
        parent = term_at(root, path[:-1])
        if isinstance(parent, Op) and parent.name in ("and", "or", "not"):
            return ()
        if isinstance(parent, Op) and parent.name == "ifelse" and path[-1] == 0:
            return ()
    return tuple(Lit(value) for value in _exact_values(sub.value))


def _boolean_root_sites(ob) -> frozenset[str]:
    """Sites that are a whole Boolean position: an Obligation's applicability (every site in it), and a HistoryObligation's
    assert term (its root)."""
    if isinstance(ob, obligations.HistoryObligation):
        return frozenset(
            f"expect/{index}" for index, expect in enumerate(ob.history.expects) if expect.kind == "assert"
        )
    return frozenset()


def _is_boolean_site(site: str, roots: frozenset[str]) -> bool:
    return site in roots or site == "applicability" or site.startswith("applicability/")


def exact_type(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    roots = _boolean_root_sites(ob)
    variants = tuple(
        variant
        for variant in vary_terms(ob, _exact_fn, skipped)
        if not _is_boolean_site(variant[0], roots)
    )
    return results("exact_type", FAMILY, ("return",), ob, variants, skipped)


def _obligation_terms(ob) -> tuple[Term, ...]:
    if isinstance(ob, obligations.HistoryObligation):
        return tuple(expect.term for expect in ob.history.expects if expect.term is not None)
    return (ob.body, ob.applicability)


def _literal_values(ob) -> tuple[object, ...]:
    return tuple(sub.value for term in _obligation_terms(ob) for _path, sub in term_sites(term) if isinstance(sub, Lit))


def _sort_or_none(value: object) -> str | None:
    try:
        return values.sort_of(value)
    except ValueError:
        return None


def _allowed_set(value: object, literals: tuple[object, ...]) -> tuple[object, ...]:
    """The literal and the other literals of its sort, the literal first, each distinct by values.same."""
    sort = _sort_or_none(value)
    if sort is None:
        return ()
    others: list[object] = []
    for other in literals:
        if _sort_or_none(other) == sort and not values.same(other, value) and not any(
            values.same(other, kept) for kept in others
        ):
            others.append(other)
    return (value,) + tuple(others) if others else ()


def _relation_fn(literals: tuple[object, ...]):
    def fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
        if not (isinstance(sub, Op) and sub.name == "eq" and len(sub.args) == 2):
            return ()
        out: list[Term] = []
        for side in (0, 1):
            literal, other = sub.args[side], sub.args[1 - side]
            if isinstance(literal, Lit):
                allowed = _allowed_set(literal.value, literals)
                if allowed:
                    out.append(Op("in", (other, Lit(allowed))))
        return tuple(out)

    return fn


def result_relation(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _relation_fn(_literal_values(ob)), skipped)
    return results("result_relation", FAMILY, ("return",), ob, variants, skipped)


OPERATORS: tuple[Operator, ...] = (
    Operator("return_or_raise", FAMILY, ("raise", "return"), return_or_raise),
    Operator("exception_class", FAMILY, ("raise",), exception_class),
    Operator("exact_type", FAMILY, ("return",), exact_type),
    Operator("result_relation", FAMILY, ("return",), result_relation),
)

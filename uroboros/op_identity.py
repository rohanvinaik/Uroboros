"""Identity and multiplicity operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 6).

Frozen interface (L3, unit 6): OPERATORS: count_unit, identity_key, vary_quantifier, alias_or_copy, output_order
(family "Identity and multiplicity"). identity_key and alias_or_copy are unsupported until the language declares
keys and handle writes; vary_quantifier reports the over-every-member-ever-added case as unsupported whenever a
quantifier is present. count_unit maps len(t) to len(distinct(t)) and len(distinct(t)) to len(t). Standard library only.
"""

from uroboros.obligations import HistoryObligation
from uroboros.operators import Generated, Operator, results, static_sort, term_sites, unsupported, vary_terms
from uroboros.terms import Op, Quant, Term

FAMILY = "Identity and multiplicity"
_FLIP = {"all": "any", "any": "all"}
_EVER_ADDED = (
    "over every member ever added: unsupported (a quantifier's domain is the current members; "
    "no membership over time is stated)"
)


def _count_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    """len(t) -> len(distinct(t)), and len(distinct(t)) -> len(t): the same homolog both ways (Rohan, 2026-12-05, "Yes,
    approved"), so a brief that counts distinct values has a rival that counts occurrences."""
    if isinstance(sub, Op) and sub.name == "len" and len(sub.args) == 1:
        inner = sub.args[0]
        if isinstance(inner, Op) and inner.name == "distinct":
            return (Op("len", (inner.args[0],)),)
        return (Op("len", (Op("distinct", (inner,)),)),)
    return ()


def count_unit(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _count_fn, skipped)
    return results("count_unit", FAMILY, ("return",), ob, variants, skipped)


def identity_key(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("identity_key", ob, "the language declares no keys yet")


def _quant_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    if isinstance(sub, Quant):
        return (Quant(_FLIP[sub.kind], sub.binder, sub.domain, sub.body),)
    return ()


def _has_quant(ob) -> bool:
    return any(isinstance(sub, Quant) for term in _all_terms(ob) for _path, sub in term_sites(term))


def _all_terms(ob) -> tuple[Term, ...]:
    if isinstance(ob, HistoryObligation):
        return tuple(expect.term for expect in ob.history.expects if expect.term is not None)
    return (ob.body, ob.applicability)


def vary_quantifier(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _quant_fn, skipped)
    out = results("vary_quantifier", FAMILY, ("return",), ob, variants, skipped)
    if _has_quant(ob):
        out = out + (Generated("unsupported", "vary_quantifier", ob.id, None, _EVER_ADDED),)
    return out


def alias_or_copy(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("alias_or_copy", ob, "histories carry no handle writes yet")


def _sorted_fn(roles: dict[str, str]):
    def fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
        if not isinstance(sub, Op):
            return ()
        if sub.name == "sorted" and len(sub.args) == 1:
            return (sub.args[0],)
        if sub.name == "eq" and len(sub.args) == 2:
            first, second = sub.args
            if static_sort(first, roles) == "list" or static_sort(second, roles) == "list":
                return (Op("eq", (Op("sorted", (first,)), Op("sorted", (second,)))),)
        return ()

    return fn


def output_order(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _sorted_fn(roles), skipped)
    return results("output_order", FAMILY, ("return",), ob, variants, skipped)


OPERATORS: tuple[Operator, ...] = (
    Operator("count_unit", FAMILY, ("return",), count_unit),
    Operator("identity_key", FAMILY, ("return",), identity_key),
    Operator("vary_quantifier", FAMILY, ("return",), vary_quantifier),
    Operator("alias_or_copy", FAMILY, ("later_read",), alias_or_copy),
    Operator("output_order", FAMILY, ("return",), output_order),
)

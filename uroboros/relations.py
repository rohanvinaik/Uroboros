"""Named relations and their instantiation (docs/INTENT_LANGUAGE.md, Means of abstraction; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 3):
    Relation(name, params, body): frozen dataclass. params is a tuple of (role name, sort) pairs.
    instantiate(relation, args) -> Term: ValueError on an arity mismatch; the body with params replaced by args,
        capture-avoiding (terms.substitute).
    expand(term, relations) -> Term: every Apply replaced by its instantiated body, recursively. ValueError naming the
        cycle when relations are recursive; ValueError for an unknown relation.

Standard library only.
"""

from dataclasses import dataclass

from uroboros import terms
from uroboros.terms import Apply, Comp, Op, Quant, Term


@dataclass(frozen=True)
class Relation:
    name: str
    params: tuple[tuple[str, str], ...]
    body: Term


def instantiate(relation: Relation, args: tuple) -> Term:
    """The relation's body with its parameters replaced by the arguments."""
    if len(args) != len(relation.params):
        raise ValueError(f"{relation.name} takes {len(relation.params)} arguments, got {len(args)}")
    mapping = {name: arg for (name, _sort), arg in zip(relation.params, args)}
    return terms.substitute(relation.body, mapping)


def expand(term: Term, relations: dict[str, Relation]) -> Term:
    """Replace every Apply by its instantiated body, recursively."""
    return _expand(term, relations, ())


def _expand(term, relations: dict[str, Relation], stack: tuple[str, ...]) -> Term:
    if isinstance(term, Apply):
        if term.relation in stack:
            cycle = " -> ".join(stack[stack.index(term.relation):] + (term.relation,))
            raise ValueError(f"recursive relation: {cycle}")
        if term.relation not in relations:
            raise ValueError(f"unknown relation: {term.relation}")
        relation = relations[term.relation]
        args = tuple(_expand(arg, relations, stack) for arg in term.args)
        body = instantiate(relation, args)
        return _expand(body, relations, stack + (term.relation,))
    if isinstance(term, Op):
        return Op(term.name, tuple(_expand(arg, relations, stack) for arg in term.args))
    if isinstance(term, Quant):
        return Quant(term.kind, term.binder, term.domain, _expand(term.body, relations, stack))
    if isinstance(term, Comp):
        return Comp(term.kind, term.binder, _expand(term.source, relations, stack), _expand(term.body, relations, stack))
    return term

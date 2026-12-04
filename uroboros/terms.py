"""Terms and typed roles (docs/INTENT_LANGUAGE.md, Primitives and Means of combination; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 2):
    Lit(value), Role(name, sort), Var(name), AtEvent(role, event), Op(name, args), Apply(relation, args),
    Quant(kind, binder, domain, body): frozen dataclasses. Term = Lit | Role | Var | Op | AtEvent | Apply | Quant.
    OPS: dict operator name -> arity (int), or None for variadic. Op.__post_init__ checks the name and the arity;
        and/or take at least 2 arguments, min/max at least 1, round 1 or 2. Quant.__post_init__ checks the kind.
    free_roles(term) -> frozenset[str]: the role names the term names (Role nodes, the role of each AtEvent, and the
        domain of each Quant). Apply contributes its arguments only; expand a term first to see a relation's roles.
    free_vars(term) -> frozenset[str]: Var names not bound by an enclosing Quant.
    substitute(term, mapping) -> Term: replaces Role(name) by mapping[name], simultaneously, and capture-avoiding.
        An AtEvent whose role is mapped is re-pointed only when the replacement is a Role; otherwise ValueError.
        A Quant domain mapped to a non-Role is ValueError.

Standard library only.
"""

from dataclasses import dataclass

OPS: dict[str, int | None] = {
    "add": 2,
    "sub": 2,
    "mul": 2,
    "truediv": 2,
    "floordiv": 2,
    "mod": 2,
    "neg": 1,
    "eq": 2,
    "ne": 2,
    "lt": 2,
    "le": 2,
    "gt": 2,
    "ge": 2,
    "in": 2,
    "not_in": 2,
    "and": None,
    "or": None,
    "not": 1,
    "ifelse": 3,
    "getitem": 2,
    "len": 1,
    "abs": 1,
    "sorted": 1,
    "sum": 1,
    "round": None,
    "min": None,
    "max": None,
}

# The minimum and maximum argument counts for the variadic operators.
_VARIADIC_RANGE: dict[str, tuple[int, int | None]] = {
    "and": (2, None),
    "or": (2, None),
    "round": (1, 2),
    "min": (1, None),
    "max": (1, None),
}

QUANT_KINDS = ("all", "any")


@dataclass(frozen=True)
class Lit:
    value: object


@dataclass(frozen=True)
class Role:
    name: str
    sort: str


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class AtEvent:
    role: str
    event: str


@dataclass(frozen=True)
class Op:
    name: str
    args: tuple["Term", ...]

    def __post_init__(self):
        if self.name not in OPS:
            raise ValueError(f"unknown operator: {self.name}")
        arity = OPS[self.name]
        count = len(self.args)
        if arity is not None:
            if count != arity:
                raise ValueError(f"{self.name} takes {arity} arguments, got {count}")
            return
        low, high = _VARIADIC_RANGE[self.name]
        if count < low or (high is not None and count > high):
            raise ValueError(f"{self.name} takes {low} to {high or 'any number of'} arguments, got {count}")


@dataclass(frozen=True)
class Apply:
    relation: str
    args: tuple["Term", ...]


@dataclass(frozen=True)
class Quant:
    kind: str
    binder: str
    domain: str
    body: "Term"

    def __post_init__(self):
        if self.kind not in QUANT_KINDS:
            raise ValueError(f"unknown quantifier kind: {self.kind}")


Term = Lit | Role | Var | Op | AtEvent | Apply | Quant


def free_roles(term: Term) -> frozenset[str]:
    """Role names the term names: Role nodes, the role of each AtEvent, and each Quant domain.

    An AtEvent counts by its role name only. The solver keys an AtEvent value as "role@event" in its domains and
    environments (solver.py), so a role read at an event and the same role's current value are one name here.
    A Quant's domain is a role read, so it is included. Apply contributes its arguments only.
    """
    if isinstance(term, Role):
        return frozenset({term.name})
    if isinstance(term, AtEvent):
        return frozenset({term.role})
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(free_roles(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return free_roles(term.body) | {term.domain}
    return frozenset()


def free_vars(term: Term) -> frozenset[str]:
    """Var names not bound by an enclosing Quant."""
    if isinstance(term, Var):
        return frozenset({term.name})
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(free_vars(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return free_vars(term.body) - {term.binder}
    return frozenset()


def substitute(term: Term, mapping: dict[str, Term]) -> Term:
    """Replace Role(name) by mapping[name], simultaneously, avoiding capture by Quant binders."""
    if isinstance(term, Role):
        return mapping.get(term.name, term)
    if isinstance(term, AtEvent):
        if term.role not in mapping:
            return term
        replacement = mapping[term.role]
        if not isinstance(replacement, Role):
            raise ValueError(f"AtEvent of {term.role} can only be re-pointed at a Role")
        return AtEvent(replacement.name, term.event)
    if isinstance(term, Op):
        return Op(term.name, tuple(substitute(arg, mapping) for arg in term.args))
    if isinstance(term, Apply):
        return Apply(term.relation, tuple(substitute(arg, mapping) for arg in term.args))
    if isinstance(term, Quant):
        domain = term.domain
        if domain in mapping:
            replacement = mapping[domain]
            if not isinstance(replacement, Role):
                raise ValueError(f"quantifier domain {domain} can only be re-pointed at a Role")
            domain = replacement.name
        body, binder = term.body, term.binder
        incoming = frozenset().union(*(free_vars(value) for value in mapping.values())) if mapping else frozenset()
        if binder in incoming:
            fresh = _fresh_name(binder, incoming | free_vars(body))
            body = _rename_var(body, binder, fresh)
            binder = fresh
        return Quant(term.kind, binder, domain, substitute(body, mapping))
    return term


def _fresh_name(base: str, taken: frozenset[str]) -> str:
    counter = 1
    while f"{base}_{counter}" in taken:
        counter += 1
    return f"{base}_{counter}"


def _rename_var(term: Term, old: str, new: str) -> Term:
    """Rename the free occurrences of Var(old) to Var(new)."""
    if isinstance(term, Var):
        return Var(new) if term.name == old else term
    if isinstance(term, Op):
        return Op(term.name, tuple(_rename_var(arg, old, new) for arg in term.args))
    if isinstance(term, Apply):
        return Apply(term.relation, tuple(_rename_var(arg, old, new) for arg in term.args))
    if isinstance(term, Quant):
        if term.binder == old:
            return term
        return Quant(term.kind, term.binder, term.domain, _rename_var(term.body, old, new))
    return term



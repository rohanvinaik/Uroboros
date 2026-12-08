"""Terms and typed roles (docs/INTENT_LANGUAGE.md, Primitives and Means of combination; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 2):
    Lit(value), Role(name, sort), Var(name), AtEvent(role, event), Op(name, args), Apply(relation, args),
    Quant(kind, binder, domain, body): frozen dataclasses. Term = Lit | Role | Var | Op | AtEvent | Apply | Quant.
    OPS: dict operator name -> arity (int), or None for variadic. Op.__post_init__ checks the name and the arity;
        and/or take at least 2 arguments, min/max at least 1, round 1 or 2. Quant.__post_init__ checks the kind.
        Internal operators (L3): distinct, floor, ceil, trunc, round_half_up, fmod. They are in OPS so that the
        operators can build them, and nothing else produces them: proposal_expr parses only its own approved subset.
        evaluate.py gives them their values; render_term shows them as calls (distinct(x), fmod(a, b)).
    free_roles(term) -> frozenset[str]: the role names the term names (Role nodes, the role of each AtEvent, and the
        domain of each Quant). Apply contributes its arguments only; expand a term first to see a relation's roles.
    free_vars(term) -> frozenset[str]: Var names not bound by an enclosing Quant.
    at_events(term) -> frozenset[tuple[str, str]]: the (role, event) pair of each AtEvent in the term.
    Lit equality is values.same: Lit(1) != Lit(True), Lit(0.0) != Lit(-0.0); the hash is consistent with it.
    substitute(term, mapping) -> Term: replaces Role(name) by mapping[name], simultaneously, and capture-avoiding:
        a renamed binder gets a name free in no replacement, free in no body, and bound nowhere inside its body.
        An AtEvent whose role is mapped is re-pointed only when the replacement is a Role; otherwise ValueError.
        A Quant domain mapped to a non-Role is ValueError.
    substitute_role(term, role, replacement) -> Term: substitute(term, {role: replacement}).

Standard library only.
"""

from dataclasses import dataclass

from uroboros import values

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
    # Internal (L3, docs/SEMANTIC_OPERATORS.md, Realization): only the operators produce these; proposal_expr never
    # does (its own _BUILTINS list excludes them), so the reader cannot write them. They are rendered as calls.
    "distinct": 1,
    "floor": 1,
    "ceil": 1,
    "trunc": 1,
    "round_half_up": 1,
    "fmod": 2,
    # State (Phase 2M, unit 2, docs/INTENT_LANGUAGE.md, Terms over a state): internal, in OPS as the internal operators are;
    # proposal_expr's parse does not take them. put(m, k, v), delete(c, x), adjoin(s, x), append(q, x), tail(q).
    "put": 3,
    "delete": 2,
    "adjoin": 2,
    "append": 2,
    "tail": 1,
    # Selection (Phase 2M, unit 3, docs/INTENT_LANGUAGE.md): all and any are unary over a sequence of Booleans, the
    # Kleene rules of a Quant; a Comp is the filter and map stages (Comp below).
    "all": 1,
    "any": 1,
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
COMP_KINDS = ("filter", "map")


@dataclass(frozen=True, eq=False)
class Lit:
    value: object

    def __eq__(self, other: object) -> bool:
        """Equal iff the values are the same under values.same: Lit(1) != Lit(True), Lit(0.0) != Lit(-0.0).
        A value outside the sorts is equal only to itself."""
        if not isinstance(other, Lit):
            return NotImplemented
        try:
            return values.same(self.value, other.value)
        except ValueError:
            return self.value is other.value

    def __hash__(self) -> int:
        """Consistent with __eq__: the type name, and for a scalar its repr. A container hashes by type name alone,
        since equal containers can differ in iteration order."""
        if values.is_raised(self.value):
            return hash(("Raised", self.value.exception))
        name = type(self.value).__name__
        if isinstance(self.value, (bool, int, float, str, type(None))):
            return hash((name, repr(self.value)))
        return hash(name)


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


@dataclass(frozen=True)
class Comp:
    """A selection or mapping over a sequence (Phase 2M, unit 3; SICP §2.2.3's filter and map). kind "filter" keeps the
    elements of source at which body holds; kind "map" is body at each element. body reads Var(binder)."""

    kind: str
    binder: str
    source: "Term"
    body: "Term"

    def __post_init__(self):
        if self.kind not in COMP_KINDS:
            raise ValueError(f"unknown comprehension kind: {self.kind}")


Term = Lit | Role | Var | Op | AtEvent | Apply | Quant | Comp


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
    if isinstance(term, Comp):
        return free_roles(term.source) | free_roles(term.body)
    return frozenset()


def free_vars(term: Term) -> frozenset[str]:
    """Var names not bound by an enclosing Quant."""
    if isinstance(term, Var):
        return frozenset({term.name})
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(free_vars(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return free_vars(term.body) - {term.binder}
    if isinstance(term, Comp):
        return (free_vars(term.body) - {term.binder}) | free_vars(term.source)
    return frozenset()


def at_events(term: Term) -> frozenset[tuple[str, str]]:
    """The (role, event) pair of each AtEvent in the term."""
    if isinstance(term, AtEvent):
        return frozenset({(term.role, term.event)})
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(at_events(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return at_events(term.body)
    if isinstance(term, Comp):
        return at_events(term.source) | at_events(term.body)
    return frozenset()


def _bound_vars(term: Term) -> frozenset[str]:
    """Every name a Quant binds anywhere inside the term."""
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(_bound_vars(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return _bound_vars(term.body) | {term.binder}
    if isinstance(term, Comp):
        return _bound_vars(term.source) | _bound_vars(term.body) | {term.binder}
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
            fresh = _fresh_name(binder, incoming | free_vars(body) | _bound_vars(body))
            body = _rename_var(body, binder, fresh)
            binder = fresh
        return Quant(term.kind, binder, domain, substitute(body, mapping))
    if isinstance(term, Comp):
        # The source is outside the binder's scope, so only the body is renamed; the binder is renamed as a Quant's is.
        incoming = frozenset().union(*(free_vars(value) for value in mapping.values())) if mapping else frozenset()
        source, body, binder = term.source, term.body, term.binder
        if binder in incoming:
            fresh = _fresh_name(binder, incoming | free_vars(body) | _bound_vars(body))
            body = _rename_var(body, binder, fresh)
            binder = fresh
        return Comp(term.kind, binder, substitute(source, mapping), substitute(body, mapping))
    return term


def substitute_role(term: Term, role: str, replacement: Term) -> Term:
    """Replace every Role(role) by the replacement: substitute(term, {role: replacement}) (Phase 2S, unit 3)."""
    return substitute(term, {role: replacement})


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
    if isinstance(term, Comp):
        body = term.body if term.binder == old else _rename_var(term.body, old, new)
        return Comp(term.kind, term.binder, _rename_var(term.source, old, new), body)
    return term



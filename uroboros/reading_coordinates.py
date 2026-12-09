"""The coordinates of a reading (docs/SEMANTIC_COMPUTER.md, design item 2; docs/BUILD_SPEC.md, Phase 2L, unit 1).

A candidate obligation is ruled on eleven coordinates. Each is a function of the obligation to a finite set of text atoms,
so that a source can rule one coordinate yes (`has`: the candidate has every atom), in (`in`: it has one of them) or
no (`not`: it has none), or leave it unruled. Silence never narrows: a coordinate nothing rules is not a premise.

Frozen interface (pure, standard library plus the language's own modules):
    COORDINATES = ("scope", "sign", "channel", "raises", "effect", "state_role", "mentions", "operator", "condition",
        "literals", "binding").
    BEARING = ("channel", "effect", "raises"): the coordinates whose has or in rulings remove NONE (L-S4).
    POLARITIES = ("has", "in", "not").
    features_of(candidate, brief) -> dict[str, frozenset[str]]: candidate an Obligation, a HistoryObligation or None (NONE).
        Every coordinate is a key. None: every coordinate is empty.
    holds(polarity, atoms, value) -> bool: has, in or not, over the atoms (the candidate's pattern) and the value (the
        candidate's own atoms). An atom "*:X" matches a value atom whose text after its first two colon-separated fields
        is X. ValueError for another polarity.
"""

from typing import Iterator

from uroboros.brief import Brief, roles_for
from uroboros.obligations import HistoryObligation, Obligation, is_precondition
from uroboros.scope import Scope
from uroboros.terms import AtEvent, Apply, Comp, Lit, Op, Quant, Role, Term, Var, at_events, free_roles
from uroboros.values import is_raised

COORDINATES: tuple[str, ...] = ("scope", "sign", "channel", "raises", "effect", "state_role", "mentions", "operator",
                                "condition", "literals", "binding")
BEARING: tuple[str, ...] = ("channel", "effect", "raises")
POLARITIES: tuple[str, ...] = ("has", "in", "not")

_TRUE = Lit(True)
_WILDCARD = "*:"
_STRONG_EFFECT = {"put": "store", "append": "store", "delete": "remove", "tail": "remove", "adjoin": "adjoin"}


def features_of(candidate: Obligation | HistoryObligation | None, brief: Brief) -> dict[str, frozenset[str]]:
    """The eleven coordinates of a candidate, each a frozenset of atoms (unit 1, rules 1 to 10)."""
    if candidate is None:
        return _empty()
    if isinstance(candidate, HistoryObligation):
        return _history_features(candidate)
    return _obligation_features(candidate, brief)


def holds(polarity: str, atoms: frozenset[str] | set[str], value: frozenset[str] | set[str]) -> bool:
    """Whether the atoms hold of the value under the polarity: has (every atom is matched), in (some atom is), not (none is)."""
    if polarity not in POLARITIES:
        raise ValueError(f"unknown polarity: {polarity}")
    matched = [any(_matches(atom, v) for v in value) for atom in atoms]
    if polarity == "has":
        return all(matched)
    if polarity == "in":
        return any(matched)
    return not any(matched)


def _empty() -> dict[str, frozenset[str]]:
    return {name: frozenset() for name in COORDINATES}


def _history_features(ob: HistoryObligation) -> dict[str, frozenset[str]]:
    features = _empty()
    features["scope"] = _scope_atoms(ob.scope)
    features["sign"] = frozenset({ob.sign})
    features["channel"] = frozenset({"history"})
    return features


def _obligation_features(ob: Obligation, brief: Brief) -> dict[str, frozenset[str]]:
    body, applic = ob.body, ob.applicability
    path = ob.scope.unit.path
    inputs = _inputs(brief, path)
    result = _result(brief, path, inputs)
    channel = _channel(ob, body, inputs)
    state_names = frozenset(role for role, _event in at_events(body) | at_events(applic))
    return {
        "scope": _scope_atoms(ob.scope),
        "sign": frozenset({ob.sign}),
        "channel": frozenset({channel}),
        "raises": frozenset(_raised_names(body)),
        "effect": _effect(body) if channel == "state" else frozenset(),
        "state_role": frozenset(role for role, event in at_events(body) if event == "after"),
        "mentions": _mentions(body, applic, state_names, result),
        "operator": frozenset(f"op:{name}" for name in _operators(body) | _operators(applic)),
        "condition": _condition(applic),
        "literals": _literals(body, applic),
        "binding": frozenset(_binding(body, "b") | _binding(applic, "a")),
    }


def _matches(atom: str, value_atom: str) -> bool:
    if atom.startswith(_WILDCARD):
        parts = value_atom.split(":", 2)
        return len(parts) == 3 and parts[2] == atom[len(_WILDCARD):]
    return atom == value_atom


def _scope_atoms(scope: Scope) -> frozenset[str]:
    return frozenset({".".join(scope.unit.path)})


def _inputs(brief: Brief, path: tuple[str, ...]) -> frozenset[str]:
    for candidate in brief.declarations.callables:
        if candidate.path == path:
            return frozenset(param.name for param in candidate.params)
    return frozenset()


def _result(brief: Brief, path: tuple[str, ...], inputs: frozenset[str]) -> str | None:
    """The name of the callable's result role, the role that is no parameter; None when there is no callable or none."""
    if not any(candidate.path == path for candidate in brief.declarations.callables):
        return None
    names = [name for name in roles_for(brief.declarations, path) if name not in inputs]
    return names[0] if names else None


def _channel(ob: Obligation, body: Term, inputs: frozenset[str]) -> str:
    if _raises_by_comparison(body):
        return "raise"
    if any(event == "after" for _role, event in at_events(body)):
        return "state"
    if is_precondition(ob, inputs):
        return "input"
    return "return"


def _raises_by_comparison(body: Term) -> bool:
    """Whether a raised literal is an argument of an eq or ne in the body."""
    return any(isinstance(node, Op) and node.name in ("eq", "ne")
               and any(isinstance(arg, Lit) and is_raised(arg.value) for arg in node.args)
               for node in _nodes(body))


def _raised_names(term: Term) -> list[str]:
    return [node.value.exception for node in _nodes(term) if isinstance(node, Lit) and is_raised(node.value)]


def _effect(body: Term) -> frozenset[str]:
    """The effect labels of the state conjuncts of the body (rule 4; only for a state channel)."""
    found: set[str] = set()
    for conjunct in _conjuncts(body):
        label = _after_effect(conjunct)
        if label is not None:
            found.add(label)
        elif any(event == "after" for _role, event in at_events(conjunct)):
            found.add("other")
    return frozenset(found)


def _conjuncts(term: Term) -> Iterator[Term]:
    if isinstance(term, Op) and term.name == "and":
        for arg in term.args:
            yield from _conjuncts(arg)
    else:
        yield term


def _after_effect(conjunct: Term) -> str | None:
    """The label of a conjunct of the form eq(AtEvent(r, after), T), either way round; None for any other conjunct."""
    if not (isinstance(conjunct, Op) and conjunct.name == "eq" and len(conjunct.args) == 2):
        return None
    left, right = conjunct.args
    for after_side, other in ((left, right), (right, left)):
        if isinstance(after_side, AtEvent) and after_side.event == "after":
            return _effect_of(after_side.role, other)
    return None


def _effect_of(role: str, value: Term) -> str:
    if isinstance(value, Op):
        if value.name in _STRONG_EFFECT:
            return _STRONG_EFFECT[value.name]
        if value.name == "add" and value.args and value.args[0] == AtEvent(role, "before"):
            return "increment"
        return "other"
    if value == AtEvent(role, "before"):
        return "keep"
    if isinstance(value, Lit):
        return "start"
    return "other"


def _mentions(body: Term, applic: Term, state_names: frozenset[str], result: str | None) -> frozenset[str]:
    names = free_roles(body) | free_roles(applic)
    return frozenset(f"role:{name}" for name in names if name not in state_names and name != result)


def _operators(term: Term) -> set[str]:
    """The operator names of a term: each Op, and each Quant's kind and each Comp's kind (rule 7)."""
    names: set[str] = set()
    for node in _nodes(term):
        if isinstance(node, Op):
            names.add(node.name)
        elif isinstance(node, Quant):
            names.add(node.kind)
        elif isinstance(node, Comp):
            names.add(node.kind)
    return names


def _condition(applic: Term) -> frozenset[str]:
    if applic == _TRUE:
        return frozenset({"unconditional"})
    roles = frozenset(f"role:{name}" for name in free_roles(applic))
    ops = frozenset(f"op:{node.name}" for node in _nodes(applic) if isinstance(node, Op))
    return roles | ops


def _literals(body: Term, applic: Term) -> frozenset[str]:
    atoms = {f"lit:{_lit_text(node)}" for node in _nodes(body) if isinstance(node, Lit)}
    if applic != _TRUE:
        atoms |= {f"lit:{_lit_text(node)}" for node in _nodes(applic) if isinstance(node, Lit)}
    return frozenset(atoms)


def _lit_text(lit: Lit) -> str:
    if is_raised(lit.value):
        return f"raises({lit.value.exception})"
    return repr(lit.value)


def _binding(term: Term, prefix: str) -> set[str]:
    """The binding atoms of the Ops of a term: each leaf argument, by its Op's prefix, path and argument index (rule 10)."""
    atoms: set[str] = set()
    for node, path in _with_paths(term, ()):
        if not isinstance(node, Op):
            continue
        where = ".".join(str(index) for index in path) or "root"
        for index, arg in enumerate(node.args):
            if _is_leaf(arg):
                atoms.add(f"{prefix}:{where}:{node.name}/{index}={_leaf_text(arg)}")
    return atoms


def _is_leaf(term: Term) -> bool:
    return isinstance(term, (Lit, Role, Var, AtEvent))


def _leaf_text(term: Term) -> str:
    if isinstance(term, Role):
        return f"role:{term.name}"
    if isinstance(term, Lit):
        return f"lit:{repr(term.value)}"
    if isinstance(term, Var):
        return f"var:{term.name}"
    if isinstance(term, AtEvent):
        return f"at:{term.role}@{term.event}"
    raise ValueError("not a leaf")


def _children(term: Term) -> tuple[Term, ...]:
    if isinstance(term, (Op, Apply)):
        return term.args
    if isinstance(term, Quant):
        return (term.body,)
    if isinstance(term, Comp):
        return (term.source, term.body)
    return ()


def _nodes(term: Term) -> Iterator[Term]:
    """Every node of the term, in pre-order."""
    yield term
    for child in _children(term):
        yield from _nodes(child)


def _with_paths(term: Term, path: tuple[int, ...]) -> Iterator[tuple[Term, tuple[int, ...]]]:
    """Every node of the term in pre-order, with its path of child indices from the root."""
    yield term, path
    for index, child in enumerate(_children(term)):
        yield from _with_paths(child, path + (index,))

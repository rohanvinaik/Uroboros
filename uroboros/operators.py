"""The operator universe: shared types and helpers (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3).

Frozen interface (L3, unit 2):
    CHANNELS = ("return", "raise", "later_read"): the observation channels of this phase, from histories.CHANNELS.
    REGISTRY_VERSION = "1".
    Rival(id, operator, family, obligation_id, site, rival, footprint, description): frozen dataclass. id is
        f"{operator}:{obligation_id}:{site}:{n}". site is a printable address: "body/0/1" for a term path,
        "applicability/..." likewise, "expect/2" for a history expectation (with "/path" into its term). rival is the
        varied copy (an Obligation or HistoryObligation whose id is f"{obligation_id}~{n}"), which changes only at its
        site. footprint: the channels it can move. description: one line.
    Generated(code, operator, obligation_id, rival, detail): frozen dataclass. code is one of
        codes.codes_of("operator_generator"): generated (rival set), inapplicable, unsupported (detail: the reason),
        bounded. rival is None unless generated.
    Operator(name, family, footprint, apply): frozen dataclass. apply(obligation, roles) -> tuple[Generated, ...],
        where roles is role_table(obligation, brief).
    role_table(obligation, brief) -> dict[str, str]: role name -> sort. For an Obligation: the callable's roles
        (brief.roles_for) for a function, method or export unit, {} otherwise. For a HistoryObligation: its params, plus
        every result role bound in its history with the sort of the declared return of its call. A role with no sort
        (an unannotated parameter, an undeclared return) is omitted.
    term_sites(term) -> tuple[(path, subterm), ...]: every subterm, pre-order. A path is a tuple of child indices:
        Op and Apply arguments by index, a Quant body as (0,), a Comp's source as (0,) and body as (1,), an ifelse as its args (condition, then, else).
    term_at(term, path) -> term. replace_at(term, path, new) -> term: the term with the subterm at path replaced.
    static_sort(term, roles) -> str | None: a Role takes roles[name] (else its own sort); a Lit its values.sort_of;
        comparisons (eq ne lt le gt ge in not_in), and, or, not are "bool"; len is "int"; arithmetic (add sub mul
        truediv floordiv mod neg abs min max sum round floor ceil trunc round_half_up fmod) over int and float operands:
        truediv is "float"; floor, ceil, trunc, round_half_up and a one-argument round are "int" (as evaluate.py
        computes them); otherwise "int" when every operand is int, else "float"; any operand not settled as int or
        float gives None. a Quant is "bool" (the lead's decision: a quantifier is a predicate). getitem, ifelse and Apply are None.
    vary_terms(ob, fn, skipped=None) -> tuple[(site, description, varied obligation), ...]: for each term slot of the
        obligation (an Obligation's body and applicability; a HistoryObligation's assert and return terms), each
        subterm site, and each replacement fn(term, path, subterm) gives: a varied obligation. A replacement that makes
        the obligation fail its own validation (ValueError) is left out and its message appended to skipped.
    results(operator, family, footprint, ob, variants, skipped=()) -> tuple[Generated, ...]: no variant gives one
        inapplicable (its detail names any skipped variants); else one generated per variant, with a Rival.
    unsupported(operator, ob, reason) -> tuple[Generated, ...]: one unsupported with the reason as its detail.
    with_history(ob, calls, expects) -> HistoryObligation: the history with its calls and expectations replaced
        (added at L3 unit 4 for op_outcome and op_effects; ValueError when History refuses them).
    history_variant(ob, expects, site, description) -> (site, description, varied) | str: the variant with the
        expectations replaced, or the refusal message (a str) when History refuses it.

Standard library only.
"""

import dataclasses
from dataclasses import dataclass
from typing import Callable

from uroboros import brief as brief_mod
from uroboros import effect_roles, histories, obligations, values
from uroboros.brief import Declarations, roles_for
from uroboros.proposal_expr import render_term
from uroboros.terms import Apply, AtEvent, Comp, Lit, Op, Quant, Role, Term

CHANNELS: tuple[str, ...] = tuple(channel for channel in histories.CHANNELS if channel != "emitted_output")
REGISTRY_VERSION = "1"

Ob = obligations.Obligation | obligations.HistoryObligation

_NUMERIC = frozenset(
    {
        "add", "sub", "mul", "truediv", "floordiv", "mod", "neg", "abs", "min", "max", "sum",
        "round", "floor", "ceil", "trunc", "round_half_up", "fmod",
    }
)
_INT_FROM_FLOAT = frozenset({"floor", "ceil", "trunc", "round_half_up"})
_COMPARISONS = frozenset({"eq", "ne", "lt", "le", "gt", "ge", "in", "not_in"})
_BOOLEAN = frozenset({"and", "or", "not"})


@dataclass(frozen=True)
class Rival:
    id: str
    operator: str
    family: str
    obligation_id: str
    site: str
    rival: object
    footprint: tuple[str, ...]
    description: str


@dataclass(frozen=True)
class Generated:
    code: str
    operator: str
    obligation_id: str
    rival: Rival | None
    detail: str


@dataclass(frozen=True)
class Context:
    """What an operator over state is given beside the obligation and its roles (Phase 2M, unit 13; the lead's decision, 2026-12-08): the
    obligations the generator was given, the unit's other obligations among them, and the brief, whose abstract values give the roles of
    a class with their abstract sorts and whose declarations give the parameters of a method."""

    obligations: tuple
    brief: brief_mod.Brief


@dataclass(frozen=True)
class Operator:
    """contextual: apply takes the Context as a third argument (the operators over state that need the unit's other obligations)."""

    name: str
    family: str
    footprint: tuple[str, ...]
    apply: Callable[..., tuple[Generated, ...]]
    contextual: bool = False


def role_table(obligation: Ob, brief: brief_mod.Brief) -> dict[str, str]:
    """Role name -> sort, for the roles an operator may substitute between (see the module docstring). A method of a class
    with a known abstract value has its state roles too (Phase 2M, unit 5: effect_roles.roles_with_state)."""
    if isinstance(obligation, obligations.HistoryObligation):
        return _clean(_history_sorts(obligation, brief.declarations))
    unit = obligation.scope.unit
    if unit.kind not in ("function", "method", "export"):
        return {}
    return _clean(effect_roles.roles_with_state(brief, unit.path))


def _clean(sorts: dict[str, str]) -> dict[str, str]:
    return {name: sort for name, sort in sorts.items() if sort}


def _history_sorts(ob: obligations.HistoryObligation, declarations: Declarations) -> dict[str, str]:
    sorts = dict(ob.params)
    for call in ob.history.calls:
        if call.result is not None:
            sorts[call.result] = _call_return(declarations, call, sorts)
    return sorts


def _call_return(declarations: Declarations, call: histories.Call, sorts: dict[str, str]) -> str:
    """The declared return sort of a call: a function or constructor when it has no receiver, else the method of the
    receiver's sort. An undeclared call has no sort."""
    if call.receiver is None:
        matches = [c for c in declarations.callables if c.kind in ("function", "class") and c.path[-1] == call.name]
    else:
        receiver_sort = sorts.get(call.receiver, "")
        matches = [
            c
            for c in declarations.callables
            if c.kind == "method" and c.path[1] == receiver_sort and c.path[2] == call.name
        ]
    return matches[0].returns if matches else ""


def _children(term: Term) -> tuple[Term, ...]:
    if isinstance(term, (Op, Apply)):
        return term.args
    if isinstance(term, Quant):
        return (term.body,)
    if isinstance(term, Comp):
        return (term.source, term.body)
    return ()


def term_sites(term: Term) -> tuple[tuple[tuple[int, ...], Term], ...]:
    """Every subterm with its path, the root first, then each child's subtree in order."""
    sites: list[tuple[tuple[int, ...], Term]] = [((), term)]
    for index, child in enumerate(_children(term)):
        sites.extend(((index,) + path, sub) for path, sub in term_sites(child))
    return tuple(sites)


def term_at(term: Term, path: tuple[int, ...]) -> Term:
    for index in path:
        term = _children(term)[index]
    return term


def replace_at(term: Term, path: tuple[int, ...], new: Term) -> Term:
    """The term with the subterm at path replaced by new. A path that leaves the term is a ValueError."""
    if not path:
        return new
    index, rest = path[0], path[1:]
    if isinstance(term, Op):
        args = list(term.args)
        args[index] = replace_at(args[index], rest, new)
        return Op(term.name, tuple(args))
    if isinstance(term, Apply):
        args = list(term.args)
        args[index] = replace_at(args[index], rest, new)
        return Apply(term.relation, tuple(args))
    if isinstance(term, Quant) and index == 0:
        return dataclasses.replace(term, body=replace_at(term.body, rest, new))
    if isinstance(term, Comp) and index in (0, 1):
        field = "source" if index == 0 else "body"
        return dataclasses.replace(term, **{field: replace_at(getattr(term, field), rest, new)})
    raise ValueError(f"path {path} leaves the term")


def static_sort(term: Term, roles: dict[str, str]) -> str | None:
    """The sort a term has from its shape and roles, or None when it is not settled by them (see the docstring)."""
    if isinstance(term, Role):
        return roles.get(term.name) or term.sort or None
    if isinstance(term, Lit):
        try:
            return values.sort_of(term.value)
        except ValueError:
            return None
    if isinstance(term, Op):
        return _op_sort(term, roles)
    if isinstance(term, Quant):
        return "bool"
    if isinstance(term, AtEvent):
        # A state role read at an event has the role's concrete sort (Phase 2M, unit 5).
        return roles.get(term.role) or None
    if isinstance(term, Comp):
        # A map is a list; a filter keeps its source's sort (Phase 2M, unit 3).
        return "list" if term.kind == "map" else static_sort(term.source, roles)
    return None


def _op_sort(term: Op, roles: dict[str, str]) -> str | None:
    if term.name in _COMPARISONS or term.name in _BOOLEAN or term.name in ("all", "any"):
        return "bool"
    if term.name == "len":
        return "int"
    if term.name in _SAME_SORT_AS_FIRST:
        return static_sort(term.args[0], roles)
    if term.name in _STATE_SORTS:
        return _STATE_SORTS[term.name]
    if term.name in _NUMERIC:
        return _numeric_sort(term, roles)
    return None


# The state operators (Phase 2M, unit 2): put, delete and tail have the sort of their first argument; adjoin is a set and
# append a list.
_SAME_SORT_AS_FIRST = frozenset({"put", "delete", "tail"})
_STATE_SORTS = {"adjoin": "set", "append": "list"}


def _numeric_sort(term: Op, roles: dict[str, str]) -> str | None:
    """Arithmetic over int and float operands. truediv is float. floor, ceil, trunc, round_half_up and a one-argument
    round return an int (as evaluate.py computes them). Otherwise int when every operand is int, else float. Any
    operand that is not settled as int or float settles nothing."""
    sorts = [static_sort(arg, roles) for arg in term.args]
    if not all(sort in ("int", "float") for sort in sorts):
        return None
    if term.name == "truediv":
        return "float"
    if term.name in _INT_FROM_FLOAT or (term.name == "round" and len(term.args) == 1):
        return "int"
    return "int" if all(sort == "int" for sort in sorts) else "float"


def vary_terms(
    ob: Ob,
    fn: Callable[[Term, tuple[int, ...], Term], tuple[Term, ...]],
    skipped: list[str] | None = None,
) -> tuple[tuple[str, str, Ob], ...]:
    """Each replacement fn gives at each subterm site of each term slot, as (site, description, varied obligation)."""
    variants: list[tuple[str, str, Ob]] = []
    for label, term, rebuild in _term_slots(ob):
        for path, sub in term_sites(term):
            site = _address(label, path)
            try:
                replacements = fn(term, path, sub)
            except OverflowError as exc:
                _record_skip(skipped, site, exc)
                continue
            for new in replacements:
                try:
                    varied = rebuild(replace_at(term, path, new))
                except (ValueError, OverflowError) as exc:
                    _record_skip(skipped, site, exc)
                    continue
                variants.append((site, f"{site}: {_show(sub)} -> {_show(new)}", varied))
    return tuple(variants)


def _record_skip(skipped: list[str] | None, site: str, exc: Exception) -> None:
    if skipped is not None:
        skipped.append(f"{site}: {exc}")


def _term_slots(ob: Ob):
    """(label, term, rebuild) for each term slot of the obligation; rebuild(new_term) is the obligation with that slot."""
    if isinstance(ob, obligations.HistoryObligation):
        for index, expect in enumerate(ob.history.expects):
            if expect.term is not None:
                yield f"expect/{index}", expect.term, _expect_rebuild(ob, index)
        return
    yield "body", ob.body, lambda term: dataclasses.replace(ob, body=term)
    yield "applicability", ob.applicability, lambda term: dataclasses.replace(ob, applicability=term)


def _expect_rebuild(ob: obligations.HistoryObligation, index: int) -> Callable[[Term], Ob]:
    def rebuild(term: Term) -> Ob:
        expects = list(ob.history.expects)
        expects[index] = dataclasses.replace(expects[index], term=term)
        return dataclasses.replace(ob, history=dataclasses.replace(ob.history, expects=tuple(expects)))

    return rebuild


def _address(label: str, path: tuple[int, ...]) -> str:
    return "/".join((label,) + tuple(str(index) for index in path))


def _show(term: Term) -> str:
    try:
        return render_term(term)
    except ValueError:
        return repr(term)


def results(
    operator: str,
    family: str,
    footprint: tuple[str, ...],
    ob: Ob,
    variants: tuple[tuple[str, str, Ob], ...],
    skipped: tuple[str, ...] | list[str] = (),
) -> tuple[Generated, ...]:
    """Inapplicable when there are no variants (the detail names any skipped ones); else one generated per variant."""
    obligation_id = ob.id
    if not variants:
        detail = "no applicable site"
        if skipped:
            detail += "; variants failed validation: " + "; ".join(skipped)
        return (Generated("inapplicable", operator, obligation_id, None, detail),)
    out: list[Generated] = []
    for number, (site, description, varied) in enumerate(variants, start=1):
        rival_ob = dataclasses.replace(varied, id=f"{obligation_id}~{number}")
        rival = Rival(
            id=f"{operator}:{obligation_id}:{site}:{number}",
            operator=operator,
            family=family,
            obligation_id=obligation_id,
            site=site,
            rival=rival_ob,
            footprint=footprint,
            description=description,
        )
        out.append(Generated("generated", operator, obligation_id, rival, description))
    return tuple(out)


def with_history(ob: Ob, calls: tuple[histories.Call, ...], expects: tuple[histories.Expect, ...]) -> Ob:
    """The HistoryObligation with its calls and expectations replaced; ValueError when History refuses them."""
    return dataclasses.replace(ob, history=histories.History(tuple(calls), tuple(expects)))


def history_variant(ob: Ob, expects: tuple[histories.Expect, ...], site: str, description: str):
    """(site, description, varied) with the expectations replaced, or the ValueError message as a str when refused."""
    try:
        return (site, description, with_history(ob, ob.history.calls, expects))  # type: ignore[union-attr]
    except ValueError as exc:
        return f"{site}: {exc}"


def unsupported(operator: str, ob: Ob, reason: str) -> tuple[Generated, ...]:
    return (Generated("unsupported", operator, ob.id, None, reason),)

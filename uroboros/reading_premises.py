"""Sorts, examples and answers as premises (docs/BUILD_SPEC.md, Phase 2L, unit 8; design item 4; L-S6, L-S8).

The strict sources that are not the deterministic reader: the declarations (the sorts of the roles, the element sorts of
the state roles and the settled operand sorts), the brief's examples (through example_check, as the test a premise calls),
and the person's answers. Each is a Premise of kind strict with a recorded cause; no test reads another candidate.

Frozen interface (pure):
    SOURCES = ("sorts", "example", "answer").
    sort_cause(obligation, brief) -> str | None: None for NONE and for an obligation with no sort fault; otherwise the first
        fault in this order: the checker's code (effect_roles.check, "<code>: <detail>"); a role used but not declared at the
        unit, or declared with another sort; an operand of a state operator (put, getitem, delete, adjoin, append, add) of the
        wrong sort, against the state role's element sorts; an eq or ne, or an ordering comparison, whose settled sorts differ
        or are not ordered. A HistoryObligation has no body or applicability: only the checker's code applies to it.
    sort_premise(site_id) -> Premise: id "<site>.sorts", source "sorts", strict, identity "declarations". ValueError when the snapshot has no brief.
    example_premise(example, site_id) -> Premise: id "<site>.<example id>", source "example", strict, identity
        "example:<example id>"; a finding contradicts_example removes the candidate, its cause the finding's detail.
    undecided_examples(candidates, examples, snapshot) -> tuple[str, ...]: the ids of the examples whose check of a candidate
        is bounded or unsupported_query, in the order of examples.
    answer_premise(site_id, number, chosen, authority, yes=True) -> Premise: id "<site>.a<number>", source "answer",
        strict, identity "answer:<chosen>:<yes>". yes removes every candidate but chosen and affirms chosen; not yes removes
        chosen alone and affirms nothing. ValueError for an authority outside ("person", "operator") or a chosen id that is
        not a candidate of the site ("<site>.c<j>").
"""

from uroboros import effect_roles, example_check, operators, values
from uroboros.abstract_value import StateRole
from uroboros.brief import Brief
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.reading_types import Candidate, Premise, Snapshot
from uroboros.terms import Apply, AtEvent, Comp, Op, Quant, Role, Term

SOURCES: tuple[str, ...] = ("sorts", "example", "answer")
_UNDECIDED: tuple[str, ...] = ("bounded", "unsupported_query")
_AUTHORITIES: tuple[str, ...] = ("person", "operator")
_ORDERED: tuple[str, ...] = ("lt", "le", "gt", "ge")
_EQUALITY: tuple[str, ...] = ("eq", "ne")


# The sorts.

def sort_cause(obligation, brief: Brief) -> str | None:
    """The first sort fault of the obligation, or None (see the module's interface)."""
    if obligation is None:
        return None
    verdict, detail = effect_roles.check(obligation, brief)
    if verdict != "admitted":
        return f"{verdict}: {detail}"
    if isinstance(obligation, HistoryObligation):
        return None
    path = obligation.scope.unit.path
    roles = _roles(brief, path)
    terms = (obligation.body, obligation.applicability)
    for stage in (_undeclared_cause, _operand_cause, _comparison_cause):
        for term in terms:
            cause = stage(term, roles, brief, path)
            if cause is not None:
                return cause
    return None


def _roles(brief: Brief, path: tuple[str, ...]) -> dict[str, str]:
    """The unit's roles with its state roles; none when the path is not a declared callable."""
    try:
        return effect_roles.roles_with_state(brief, path)
    except KeyError:
        return {}


def _undeclared_cause(term: Term, roles: dict[str, str], brief: Brief, path: tuple[str, ...]) -> str | None:
    """(b): a role named but not declared at the unit, or declared with another sort."""
    for name, sort in _role_uses(term):
        if name not in roles:
            return f"role {name} is not declared at {'.'.join(path)}"
        if sort is not None and roles[name] != sort:
            return f"role {name} is declared {roles[name]} and used as {sort}"
    return None


def _role_uses(term: Term) -> list[tuple[str, str | None]]:
    """The Role nodes of a term as (name, sort), and each Quant domain as (name, None), in pre-order."""
    if isinstance(term, Role):
        return [(term.name, term.sort)]
    if isinstance(term, Op | Apply):
        return [use for arg in term.args for use in _role_uses(arg)]
    if isinstance(term, Quant):
        return _role_uses(term.body) + [(term.domain, None)]
    if isinstance(term, Comp):
        return _role_uses(term.source) + _role_uses(term.body)
    return []


def _ops(term: Term) -> list[Op]:
    """The Op nodes of a term, in pre-order."""
    if isinstance(term, Op):
        return [term] + [node for arg in term.args for node in _ops(arg)]
    if isinstance(term, Apply):
        return [node for arg in term.args for node in _ops(arg)]
    if isinstance(term, Quant):
        return _ops(term.body)
    if isinstance(term, Comp):
        return _ops(term.source) + _ops(term.body)
    return []


def _operand_cause(term: Term, roles: dict[str, str], brief: Brief, path: tuple[str, ...]) -> str | None:
    """(c): an operand of a state operator whose settled sort is not the element sort of its state role."""
    for op in _ops(term):
        cause = _state_operand_cause(op, roles, brief, path)
        if cause is not None:
            return cause
    return None


def _state_operand_cause(op: Op, roles: dict[str, str], brief: Brief, path: tuple[str, ...]) -> str | None:
    if not op.args or not isinstance(op.args[0], AtEvent):
        return None
    role = _state_role(brief, path, op.args[0].role)
    if role is None:
        return None
    for label, expected, arg in _operand_expectations(op, role):
        found = operators.static_sort(arg, roles)
        if found is not None and found != expected:
            return f"{op.name} {label}: expects {expected}, found {found}"
    return None


def _operand_expectations(op: Op, role: StateRole) -> list[tuple[str, str, Term]]:
    """(operand label, expected sort, operand) for the state operators of M-S2's table; the element sorts K and V are a
    map's (key, value), and E is the element sort of a set, a sequence or a map's key."""
    is_map = role.abstract == "map"
    args = op.args[1:]
    if op.name == "put" and is_map and len(args) == 2:
        return [("key", role.element_sorts[0], args[0]), ("value", role.element_sorts[1], args[1])]
    if op.name == "getitem" and is_map and len(args) == 1:
        return [("key", role.element_sorts[0], args[0])]
    if op.name in ("delete", "adjoin", "append") and len(args) == 1:
        label = "key" if is_map else "element"
        return [(label, role.element_sorts[0], args[0])]
    if op.name == "add" and role.abstract == "counter" and len(args) == 1:
        return [("operand", "int", args[0])]
    return []


def _state_role(brief: Brief, path: tuple[str, ...], name: str) -> StateRole | None:
    """The state role of the class's known abstract value, by name; None when there is none."""
    class_path = path[:-1]
    value = next((v for v in brief.abstract if v.unit == class_path and v.status == "known"), None)
    if value is None:
        return None
    return next((role for role in value.roles if role.name == name), None)


def _comparison_cause(term: Term, roles: dict[str, str], brief: Brief, path: tuple[str, ...]) -> str | None:
    """(d): an eq or ne whose settled sides differ, or an ordering comparison whose settled sides differ or are not ordered."""
    for op in _ops(term):
        if op.name not in _EQUALITY + _ORDERED or len(op.args) != 2:
            continue
        left = operators.static_sort(op.args[0], roles)
        right = operators.static_sort(op.args[1], roles)
        if left is None or right is None:
            continue
        if op.name in _EQUALITY and left != right:
            return f"{op.name} of {left} and {right}"
        if op.name in _ORDERED:
            if left != right:
                return f"{op.name} of {left} and {right}"
            if left in values.SORTS and not values.has_property(left, "ordered"):
                return f"{op.name} of {left}: not ordered"
    return None


def sort_premise(site_id: str) -> Premise:
    """The declarations' premise: a candidate that is ill-sorted against them is removed, its cause sort_cause's."""

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        return sort_cause(candidate.obligation, _brief(snapshot))

    return Premise(id=f"{site_id}.sorts", source="sorts", kind="strict", identity="declarations", test=test)


def _brief(snapshot: Snapshot) -> Brief:
    """The brief a premise reads. A premise cannot be judged without it: ValueError, never a silent keep."""
    if snapshot.brief is None:
        raise ValueError("a premise of the sorts or the examples reads the brief, and the snapshot has none")
    return snapshot.brief


# The examples.

def _findings(candidate: Candidate, example, snapshot: Snapshot) -> tuple[example_check.Finding, ...]:
    """The check of the example against the candidate taken as a reading, with the unit's known obligations (the base
    of the snapshot, L-S6) except the candidate's own. NONE is checked by no example: it has no reading to check."""
    if candidate.obligation is None:
        return ()
    others = tuple(ob for ob in snapshot.known if ob.id != candidate.obligation.id)
    return example_check.check((candidate.obligation,) + others, (example,), _brief(snapshot), snapshot.ceiling)


def example_premise(example, site_id: str) -> Premise:
    """The example's premise: a candidate whose check is contradicts_example is removed, its cause the finding's
    detail; every other finding (consistent, defeats_default, not_decidable, bounded, unsupported_query) keeps it."""

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        if candidate.obligation is None:
            return None
        for finding in _findings(candidate, example, snapshot):
            if finding.code == "contradicts_example":
                return finding.detail
        return None

    return Premise(id=f"{site_id}.{example.id}", source="example", kind="strict", identity=f"example:{example.id}",
                   test=test)


def undecided_examples(candidates, examples, snapshot: Snapshot) -> tuple[str, ...]:
    """The ids of the examples whose check of some candidate is bounded or unsupported_query (in the order of examples)."""
    named: list[str] = []
    for example in examples:
        for candidate in candidates:
            if candidate.obligation is None:
                continue
            if any(finding.code in _UNDECIDED for finding in _findings(candidate, example, snapshot)):
                named.append(example.id)
                break
    return tuple(named)


# The answers.

def answer_premise(site_id: str, number: int, chosen: str, authority: str, yes: bool = True) -> Premise:
    """The person's (or an operator's) answer to a question of a site (L-S8). See the module's interface."""
    if authority not in _AUTHORITIES:
        raise ValueError(f"an answer's authority is one of {_AUTHORITIES}, got {authority!r}")
    if not chosen.startswith(f"{site_id}.c"):
        raise ValueError(f"{chosen!r} is not a candidate of {site_id}")

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        if yes:
            return None if candidate.id == chosen else f"the {authority} answered {chosen}"
        return f"the {authority} rejected {chosen}" if candidate.id == chosen else None

    return Premise(id=f"{site_id}.a{number}", source="answer", kind="strict", identity=f"answer:{chosen}:{yes}",
                   test=test, affirms=(chosen,) if yes else ())

"""The form planner (docs/FORM.md, Form from the contract, before construction; docs/BUILD_SPEC.md, L6).

Form is derived from the contract, before any code exists, because it reads the spec and not the code (prompt 103).
Rivals separated by disjoint histories are independent degrees of freedom; rivals that share separators are
entangled (the composition gap γ). Named relations become procedures. The first writer request opens one slot per
procedure, with seams where γ = 0. The codes are codes.codes_of("form_planner"): independent, entangled, seam,
no_structure.

Frozen interface (L6, unit 1; the design is the lead's, from FORM.md):
    Procedure(slot, kind, code, groups, seam_with): frozen dataclass. slot is a python_compiler.Slot. kind is "callable"
        or "relation". code is a form_planner code. groups holds the rival ids of each group, in plan order.
        seam_with is, for a relation with code seam, the dotted paths of the callables it is seamed from; else ().
    FormPlan(procedures, scopes): frozen dataclass; procedures are each declared callable in declaration order, each
        followed by its relation procedures. A class's constructor is not a slot.
    ScopeStructure(path, code, groups): frozen dataclass (the lead's decision). A HistoryObligation's scope is a class or a module,
        not one callable, so its rivals reach no callable's groups. scopes holds, for each scope path that has confirmed
        history obligations (in order of first appearance), the code and groups of the rivals generated from them, by
        the same rule as a callable's: rivals linked by a shared separating probe (a history probe carries its
        events), no_structure, entangled or independent. A callable keeps the groups of its own expression obligations.
    plan_form(obligations, generated, plan, brief, relations) -> FormPlan.

Procedures. Every declared function and method is a procedure. A declared class with no __init__ also has the procedure
__init__(self), listed before its first method. Every named relation that some confirmed obligation
(status known or interpolated, an Obligation whose scope path is the callable's path) of a callable applies, in its
body or its applicability, at any depth, is a procedure of that callable's module, with path (module, relation.name),
listed once, after the first callable that applies it. Its rivals are the rivals of every obligation that applies it. A relation applied by an obligation but absent from the
relations is a ValueError.

Rival groups. The rivals of a callable are the separations with code "separating" of the rivals generated from its
confirmed obligations. Two rivals are linked when they share a separating probe (equal Probe); the groups are the
connected components, in plan order. The code of a callable: no separated rivals, no_structure; one group, entangled;
more than one, independent. A relation procedure's rivals are the rivals of the obligations that apply it. It is a
seam, with γ = 0 between it and the callables that apply it, when it has rivals, the other rivals of all those callables
are not empty, and the two share no probe. seam_with then holds the dotted paths of all of them, in declaration order. Otherwise it is still a procedure, and its own code is computed from its own rivals by
the same rule as a callable's; the callables' codes stand.

Independent groups with no named relation are not split into invented helper procedures: a separate function needs
a contract name (the naming hygiene, prompt 092), and only named relations bring one. They stay in their callable's
slot, and the plan records the groups (the lead's decision).

Headers. A callable's header is brief.Callable.header unchanged: the person's own declared def line(s), exact (the
lead's decision). A relation has no declared text, so its header is built: its params in order, each annotated with its
sort, and the relation body's static sort (operators.static_sort) as the return sort; a sort that is "" or not an
identifier is written without an annotation, and "none" is written None. Every header ends with ` ...` so that it
parses as a def.

Standard library only, besides the package.
"""

from dataclasses import dataclass

from uroboros import operators, python_compiler
from uroboros.brief import Brief, Callable
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.relations import Relation
from uroboros.separators import Plan, Separation, probe_key
from uroboros.terms import Apply, Comp, Op, Quant, Term

NO_STRUCTURE = "no_structure"
ENTANGLED = "entangled"
INDEPENDENT = "independent"
SEAM = "seam"
_CONFIRMED = ("known", "interpolated")


@dataclass(frozen=True)
class Procedure:
    slot: python_compiler.Slot
    kind: str
    code: str
    groups: tuple[tuple[str, ...], ...]
    seam_with: tuple[str, ...]


@dataclass(frozen=True)
class ScopeStructure:
    path: tuple[str, ...]
    code: str
    groups: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class FormPlan:
    procedures: tuple[Procedure, ...]
    scopes: tuple[ScopeStructure, ...]


def plan_form(obligations: tuple, generated: tuple, plan: Plan, brief: Brief,
              relations: dict[str, Relation]) -> FormPlan:
    owners = _rival_owners(generated)
    separating = tuple(sep for sep in plan.separations if sep.code == "separating")
    module = brief.declarations.module
    units = [_unit(declared, _confirmed(obligations, declared.path), separating, owners)
             for declared in brief.declarations.callables if declared.kind != "class"]
    appliers = _appliers(units, relations)
    procedures: list[Procedure] = []
    emitted: set[str] = set()
    constructed: set[tuple[str, ...]] = set()
    for unit in units:
        procedures.extend(_init_procedure(brief, unit.declared, constructed))
        procedures.append(_callable_procedure(unit.declared, unit.rivals))
        for name in _relation_names(unit.mine, relations):
            if name not in emitted:
                emitted.add(name)
                procedures.append(_relation_procedure(module, relations[name], appliers[name], separating, owners))
    return FormPlan(tuple(procedures), _history_scopes(obligations, separating, owners))


INIT_HEADER = python_compiler.SYNTHETIC_INIT_HEADER


def _init_procedure(brief: Brief, declared: Callable, constructed: set[tuple[str, ...]]) -> list[Procedure]:
    """A declared class with no __init__ gets an `__init__(self)` slot, no other parameter, before its first method (the lead's
    decision, 2026-12-05): without one a method has nowhere to make the state it keeps."""
    if declared.kind != "method" or declared.path[:2] in constructed:
        return []
    constructed.add(declared.path[:2])
    cls = next((c for c in brief.declarations.callables if c.path == declared.path[:2] and c.kind == "class"), None)
    if cls is None or cls.header is not None:
        return []
    return [Procedure(python_compiler.Slot(declared.path[:2] + ("__init__",), INIT_HEADER), "callable", NO_STRUCTURE, (), ())]


@dataclass(frozen=True)
class _Callable:
    declared: Callable
    mine: tuple[Obligation, ...]
    rivals: tuple[Separation, ...]


def _unit(declared: Callable, mine: tuple[Obligation, ...], separating: tuple[Separation, ...],
          owners: dict[str, str]) -> _Callable:
    return _Callable(declared, mine, _rivals_of(separating, owners, {ob.id for ob in mine}))


def _appliers(units: list[_Callable], relations: dict[str, Relation]) -> dict[str, list[_Callable]]:
    found: dict[str, list[_Callable]] = {}
    for unit in units:
        for name in _relation_names(unit.mine, relations):
            found.setdefault(name, []).append(unit)
    return found


# History scopes.

def _history_scopes(obligations: tuple, separating: tuple[Separation, ...],
                    owners: dict[str, str]) -> tuple[ScopeStructure, ...]:
    by_path: dict[tuple[str, ...], set[str]] = {}
    for ob in obligations:
        if isinstance(ob, HistoryObligation) and ob.status in _CONFIRMED:
            by_path.setdefault(ob.scope.unit.path, set()).add(ob.id)
    found = []
    for path, ids in by_path.items():
        rivals = _rivals_of(separating, owners, ids)
        found.append(ScopeStructure(path, _code(rivals), _groups(rivals)))
    return tuple(found)


# Which rivals belong to what.

def _rival_owners(generated: tuple) -> dict[str, str]:
    return {entry.rival.id: entry.obligation_id for entry in generated if entry.rival is not None}


def _confirmed(obligations: tuple, path: tuple[str, ...]) -> tuple[Obligation, ...]:
    return tuple(ob for ob in obligations
                 if isinstance(ob, Obligation) and ob.status in _CONFIRMED and ob.scope.unit.path == path)


def _rivals_of(separating: tuple[Separation, ...], owners: dict[str, str], ids: set[str]) -> tuple[Separation, ...]:
    return tuple(sep for sep in separating if owners.get(sep.rival_id) in ids)


# Relations.

def _relation_names(mine: tuple[Obligation, ...], relations: dict[str, Relation]) -> tuple[str, ...]:
    names: list[str] = []
    for ob in mine:
        for name in _applied(ob):
            if name not in relations:
                raise ValueError(f"{ob.id} applies the relation {name}, which is not among the relations")
            if name not in names:
                names.append(name)
    return tuple(names)


def _applied(ob: Obligation) -> tuple[str, ...]:
    return _applied_in(ob.body) + _applied_in(ob.applicability)


def _applied_in(term: Term) -> tuple[str, ...]:
    if isinstance(term, Apply):
        return (term.relation,) + tuple(name for arg in term.args for name in _applied_in(arg))
    if isinstance(term, Op):
        return tuple(name for arg in term.args for name in _applied_in(arg))
    if isinstance(term, Quant):
        return _applied_in(term.body)
    if isinstance(term, Comp):
        return _applied_in(term.source) + _applied_in(term.body)
    return ()


def _relation_procedure(module: str, relation: Relation, appliers: list[_Callable],
                        separating: tuple[Separation, ...], owners: dict[str, str]) -> Procedure:
    applying = {ob.id for unit in appliers for ob in unit.mine if relation.name in _applied(ob)}
    own = _rivals_of(separating, owners, applying)
    own_ids = {sep.rival_id for sep in own}
    rest = tuple(sep for unit in appliers for sep in unit.rivals if sep.rival_id not in own_ids)
    slot = python_compiler.Slot((module, relation.name), _relation_header(relation))
    if own and rest and not (_probes(own) & _probes(rest)):
        return Procedure(slot, "relation", SEAM, _groups(own), tuple(".".join(unit.declared.path) for unit in appliers))
    return Procedure(slot, "relation", _code(own), _groups(own), ())


# Groups and codes.

def _probes(rivals: tuple[Separation, ...]) -> set[tuple]:
    """The probe keys of the rivals: a probe holding a list, dict or set is unhashable, its key is not."""
    return {probe_key(probe) for sep in rivals for probe in sep.probes}


def _groups(rivals: tuple[Separation, ...]) -> tuple[tuple[str, ...], ...]:
    parent = list(range(len(rivals)))
    for later in range(len(rivals)):
        for earlier in range(later):
            if _probes((rivals[earlier],)) & _probes((rivals[later],)):
                parent[_root(parent, later)] = _root(parent, earlier)
    members: dict[int, list[str]] = {}
    for index, sep in enumerate(rivals):
        members.setdefault(_root(parent, index), []).append(sep.rival_id)
    return tuple(tuple(ids) for ids in members.values())


def _root(parent: list[int], index: int) -> int:
    while parent[index] != index:
        index = parent[index]
    return index


def _code(rivals: tuple[Separation, ...]) -> str:
    count = len(_groups(rivals))
    if count == 0:
        return NO_STRUCTURE
    return ENTANGLED if count == 1 else INDEPENDENT


def _callable_procedure(declared: Callable, rivals: tuple[Separation, ...]) -> Procedure:
    if declared.header is None:
        raise ValueError(f"{'.'.join(declared.path)} has no declared header")
    slot = python_compiler.Slot(declared.path, declared.header)
    return Procedure(slot, "callable", _code(rivals), _groups(rivals), ())


# Headers.

def _annotation(sort: str) -> str:
    if sort == "none":
        return ": None"
    return f": {sort}" if sort.isidentifier() else ""


def _returns(sort: str) -> str:
    return _annotation(sort).replace(": ", " -> ", 1)


def _relation_header(relation: Relation) -> str:
    roles = dict(relation.params)
    returns = _returns(operators.static_sort(relation.body, roles) or "")
    params = ", ".join(f"{name}{_annotation(sort)}" for name, sort in relation.params)
    return f"def {relation.name}({params}){returns}: ..."

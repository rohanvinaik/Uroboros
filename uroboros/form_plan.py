"""The form planner (docs/FORM.md, Form from the contract, before construction; docs/BUILD_SPEC.md, L6).

Form is derived from the contract, before any code exists, because it reads the spec and not the code (prompt 103).
Rivals separated by disjoint histories are independent degrees of freedom; rivals that share separators are
entangled (the composition gap γ). Named relations become procedures. The first writer request opens one slot per
procedure, with seams where γ = 0. The codes are codes.codes_of("form_planner"): independent, entangled, seam,
no_structure.

Frozen interface (L6, unit 1; the design is the lead's, from FORM.md):
    Procedure(slot, kind, code, groups, seam_with): frozen dataclass. slot is a python_compiler.Slot. kind is "callable"
        or "relation". code is a form_planner code. groups holds the rival ids of each group, in plan order.
        seam_with is, for a relation with code seam, the dotted path of the callable it is seamed from; else ().
    FormPlan(procedures): frozen dataclass; each declared callable in declaration order, each followed by its relation
        procedures. A class's constructor is not a slot.
    plan_form(obligations, generated, plan, brief, relations) -> FormPlan.

Procedures. Every declared function and method is a procedure. Every named relation that some confirmed obligation
(status known or interpolated, an Obligation whose scope path is the callable's path) of a callable applies, in its
body or its applicability, at any depth, is a procedure of that callable's module, with path (module, relation.name),
listed once, after the first callable that applies it. A relation applied by an obligation but absent from the
relations is a ValueError.

Rival groups. The rivals of a callable are the separations with code "separating" of the rivals generated from its
confirmed obligations. Two rivals are linked when they share a separating probe (equal Probe); the groups are the
connected components, in plan order. The code of a callable: no separated rivals, no_structure; one group, entangled;
more than one, independent. A relation procedure's rivals are the rivals of the obligations that apply it. It is a
seam, with γ = 0 between it and the callable, when it has rivals, the rest of the callable's rivals are not empty,
and the two share no probe. Otherwise it is still a procedure, and its own code is computed from its own rivals by
the same rule as a callable's; the callable's code stands.

Independent groups with no named relation are not split into invented helper procedures: a separate function needs
a contract name (the naming hygiene, prompt 092), and only named relations bring one. They stay in their callable's
slot, and the plan records the groups (the lead's decision).

Headers. A header is rebuilt from the declarations as read_declarations parsed them: the sorts are the normalized
sorts (a container's subscript and a default's value are not kept), so a default is written `= ...`, a method
carries `self`, "none" is written None, and a sort that is "" or not an identifier is written without an annotation.
A relation's header has its params in order and the relation body's static sort (operators.static_sort) as the return
sort. Every header ends with ` ...` so that it parses as a def.

Standard library only, besides the package.
"""

from dataclasses import dataclass

from uroboros import operators, python_compiler
from uroboros.brief import Brief, Callable, Param
from uroboros.obligations import Obligation
from uroboros.relations import Relation
from uroboros.separators import Plan, Probe, Separation
from uroboros.terms import Apply, Op, Quant, Term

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
class FormPlan:
    procedures: tuple[Procedure, ...]


def plan_form(obligations: tuple, generated: tuple, plan: Plan, brief: Brief,
              relations: dict[str, Relation]) -> FormPlan:
    owners = _rival_owners(generated)
    separating = tuple(sep for sep in plan.separations if sep.code == "separating")
    module = brief.declarations.module
    procedures: list[Procedure] = []
    emitted: set[str] = set()
    for declared in brief.declarations.callables:
        if declared.kind == "class":
            continue
        mine = _confirmed(obligations, declared.path)
        rivals = _rivals_of(separating, owners, {ob.id for ob in mine})
        procedures.append(_callable_procedure(declared, rivals))
        for name in _relation_names(mine, relations):
            if name not in emitted:
                emitted.add(name)
                procedures.append(_relation_procedure(
                    module, relations[name], declared, mine, separating, owners, rivals))
    return FormPlan(tuple(procedures))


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
    return ()


def _relation_procedure(module: str, relation: Relation, owner: Callable, mine: tuple[Obligation, ...],
                        separating: tuple[Separation, ...], owners: dict[str, str],
                        callable_rivals: tuple[Separation, ...]) -> Procedure:
    applying = {ob.id for ob in mine if relation.name in _applied(ob)}
    own = _rivals_of(separating, owners, applying)
    own_ids = {sep.rival_id for sep in own}
    rest = tuple(sep for sep in callable_rivals if sep.rival_id not in own_ids)
    slot = python_compiler.Slot((module, relation.name), _relation_header(relation))
    if own and rest and not (_probes(own) & _probes(rest)):
        return Procedure(slot, "relation", SEAM, _groups(own), (".".join(owner.path),))
    return Procedure(slot, "relation", _code(own), _groups(own), ())


# Groups and codes.

def _probes(rivals: tuple[Separation, ...]) -> set[Probe]:
    return {probe for sep in rivals for probe in sep.probes}


def _groups(rivals: tuple[Separation, ...]) -> tuple[tuple[str, ...], ...]:
    parent = list(range(len(rivals)))
    for later in range(len(rivals)):
        for earlier in range(later):
            if set(rivals[earlier].probes) & set(rivals[later].probes):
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
    slot = python_compiler.Slot(declared.path, _callable_header(declared))
    return Procedure(slot, "callable", _code(rivals), _groups(rivals), ())


# Headers.

def _annotation(sort: str) -> str:
    if sort == "none":
        return ": None"
    return f": {sort}" if sort.isidentifier() else ""


def _returns(sort: str) -> str:
    return _annotation(sort).replace(": ", " -> ", 1)


def _callable_header(declared: Callable) -> str:
    parts = ["self"] if declared.kind == "method" else []
    parts += _param_parts(declared.params)
    return f"def {declared.path[-1]}({', '.join(parts)}){_returns(declared.returns)}: ..."


def _param_parts(params: tuple[Param, ...]) -> list[str]:
    parts: list[str] = []
    keyword_started = False
    for index, param in enumerate(params):
        if param.kind == "keyword_only" and not keyword_started:
            parts.append("*")
            keyword_started = True
        parts.append(f"{param.name}{_annotation(param.sort)}{' = ...' if param.has_default else ''}")
        if param.kind == "positional_only" and _last_positional_only(params, index):
            parts.append("/")
    return parts


def _last_positional_only(params: tuple[Param, ...], index: int) -> bool:
    return index + 1 == len(params) or params[index + 1].kind != "positional_only"


def _relation_header(relation: Relation) -> str:
    roles = dict(relation.params)
    returns = _returns(operators.static_sort(relation.body, roles) or "")
    params = ", ".join(f"{name}{_annotation(sort)}" for name, sort in relation.params)
    return f"def {relation.name}({params}){returns}: ..."

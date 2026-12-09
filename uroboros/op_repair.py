"""op_repair: the repair family, one question at a collision (docs/SEMANTIC_OPERATORS.md, 9. Repair and Realization of the
repair family; docs/SEMANTIC_COMPUTER.md, The two-sign partition; docs/BUILD_SPEC.md, Phase 2S, unit 4).

Frozen interface (Phase 2S, unit 4):
    YIELD = "yield_on_region"; NEAREST = "yield_nearest"; EXCLUDE = "exclude_region"; FAMILY = "repair".
    OPERATORS: three operators.Operator. Each apply(obligation, roles) gives one inapplicable entry: a repair rival needs a
        collision, which an obligation alone does not carry, so the rivals come from repair_rivals, never from apply.
        rivals.py does not register them.
    Repair(group, pin, region, requirement, witness, kappa, rivals, predictions)      # frozen
        group: the ids of the collision's premises, in the order of the obligations.
        pin: the pinning premise's id. region: R. requirement: X, with R = not X.
        witness: the first collision probe. kappa: the number of collision probes of the group.
        rivals: for each member in group order, its full yield and, for the pin when nearest is not None, its minimal yield
            straight after; then the exclude rival.
        predictions: predictions[0] is the brief as written at the witness; predictions[1 + i] is rivals[i]'s.
    repair_rivals(obligations, collisions, brief, ceiling) -> tuple[Repair, ...]
        one Repair per Group of collisions that has a pinning premise (obligations.collision_region), in group order.

Standard library only.
"""

import dataclasses
from dataclasses import dataclass
from itertools import count

from uroboros import separators
from uroboros.brief import Brief
from uroboros.obligations import Obligation, collision_region
from uroboros.operators import Generated, Operator, Rival
from uroboros.proposal_expr import render_term
from uroboros.terms import Lit, Op, Role, Term

YIELD = "yield_on_region"
NEAREST = "yield_nearest"
EXCLUDE = "exclude_region"
FAMILY = "repair"
_FOOTPRINT = ("return",)
_NEEDS_COLLISION = "repair rivals come from collisions (op_repair.repair_rivals), not from an obligation alone"
_KNOWN_OR_INTERPOLATED = ("known", "interpolated")


@dataclass(frozen=True)
class Repair:
    group: tuple[str, ...]
    pin: str
    region: Term
    requirement: Term
    witness: separators.Probe
    kappa: int
    rivals: tuple[Generated, ...]
    predictions: tuple[separators.Prediction, ...]


def _apply_alone(name: str):
    def apply(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
        return (Generated("inapplicable", name, ob.id, None, _NEEDS_COLLISION),)
    return apply


OPERATORS: tuple[Operator, Operator, Operator] = (
    Operator(YIELD, FAMILY, _FOOTPRINT, _apply_alone(YIELD)),
    Operator(NEAREST, FAMILY, _FOOTPRINT, _apply_alone(NEAREST)),
    Operator(EXCLUDE, FAMILY, _FOOTPRINT, _apply_alone(EXCLUDE)),
)


def repair_rivals(obligations: tuple, collisions: tuple, brief: Brief, ceiling: int) -> tuple[Repair, ...]:
    """One Repair per collision Group that has a pinning premise, in group order."""
    found: list[Repair] = []
    for group in collisions:
        repair = _repair(obligations, group, brief, ceiling)
        if repair is not None:
            found.append(repair)
    return tuple(found)


def _repair(obligations: tuple, group, brief: Brief, ceiling: int) -> Repair | None:
    members = tuple(ob for ob in obligations if isinstance(ob, Obligation) and ob.id in group.ids)
    if len(members) != len(group.ids) or len({m.scope.unit.path for m in members}) != 1:
        return None
    path = members[0].scope.unit.path
    role = separators.result_role(brief, path)
    declared = next((c for c in brief.declarations.callables if c.path == path), None)
    if role is None or declared is None:
        return None
    inputs = tuple(param.name for param in declared.params) + _state_roles(brief, path)
    witness = group.regions[0].probe
    cond = collision_region(members, inputs, Role(role[0], role[1]), dict(witness.assignment))
    if cond is None:
        return None
    rivals, readings = _rivals_and_readings(obligations, cond, witness, brief, ceiling)
    return Repair(tuple(m.id for m in cond.members), cond.pin.id, cond.r, cond.x, witness, len(group.regions),
                  tuple(rivals), separators.predict(tuple(readings), witness, brief, ceiling))


def _state_roles(brief: Brief, path: tuple[str, ...]) -> tuple[str, ...]:
    """The roles of the class's abstract value: at a state probe the state before the call is part of the input (Phase 2M, the lead's decision,
    2026-12-08), so a collision at a lifted step reads `before.<role>` as it reads an argument."""
    value = next((v for v in brief.abstract if v.unit == path[:-1] and v.status == "known"), None)
    return () if value is None else tuple(role.name for role in value.roles)


def _rivals_and_readings(obligations: tuple, cond, witness, brief: Brief, ceiling: int):
    """The rivals in their order, and the premise sets they describe: the brief as written, then one per rival."""
    numbers = count(1)
    site = f"region/{cond.pin.id}"
    rivals: list[Generated] = []
    varied: list[tuple[str, Obligation | None]] = []  # (member id replaced, the varied obligation or None for exclude)
    for member in cond.members:
        k = next(numbers)
        applicability = cond.x if member.applicability == Lit(True) else Op("and", (member.applicability, cond.x))
        full = dataclasses.replace(member, id=f"{member.id}~{k}", applicability=applicability)
        rivals.append(_generated(YIELD, member, full, k, site, f"{member.id} yields on the region where {render_term(cond.r)}"))
        varied.append((member.id, full))
        if member is cond.pin and cond.nearest is not None:
            k = next(numbers)
            minimal = dataclasses.replace(member, id=f"{member.id}~{k}", body=Op("eq", (cond.result, cond.nearest)))
            description = f"{member.id} gives way to the nearest allowed value where {render_term(cond.r)}"
            rivals.append(_generated(NEAREST, member, minimal, k, site, description))
            varied.append((member.id, minimal))
    k = next(numbers)
    exclude = Obligation(f"{cond.pin.id}~{k}", "required", cond.x, cond.pin.scope, cond.pin.status, cond.pin.provenance)
    rivals.append(_exclude(cond.pin, exclude, k, site, f"{render_term(cond.r)} never occurs"))
    varied.append((cond.pin.id, None))
    base = tuple(ob for ob in obligations if isinstance(ob, Obligation) and ob.status in _KNOWN_OR_INTERPOLATED
                 and ob.scope.unit.path == cond.pin.scope.unit.path)
    readings = [base] + [_with(base, member_id, new) for member_id, new in varied if new is not None]
    readings.append(base + (exclude,))
    return rivals, readings


def _with(base: tuple, member_id: str, replacement: Obligation) -> tuple:
    return tuple(replacement if ob.id == member_id else ob for ob in base)


def _generated(operator: str, member: Obligation, varied: Obligation, k: int, site: str, description: str) -> Generated:
    rival = Rival(f"{operator}:{member.id}:{site}:{k}", operator, FAMILY, member.id, site, varied, _FOOTPRINT, description)
    return Generated("generated", operator, member.id, rival, "")


def _exclude(pin: Obligation, exclude: Obligation, k: int, site: str, description: str) -> Generated:
    rival = Rival(f"{EXCLUDE}:{pin.id}:{site}:{k}", EXCLUDE, FAMILY, pin.id, site, exclude, _FOOTPRINT, description)
    return Generated("generated", EXCLUDE, pin.id, rival, "")

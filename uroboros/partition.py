"""The partition (docs/BUILD_SPEC.md, Phase 2S, unit 2; docs/SEMANTIC_COMPUTER.md, The two-sign partition).

Per unit and probe, the outcomes the confirmed obligations allow are classed: bounded, collision, DOF+ (dof_plus), open,
DOF- (dof_minus) or DOF0 (dof_zero), read in that order.

Frozen interface.
    SOURCE = "partition".
    Region(probe, code, allowed, domain, signs, deciding, rival_ids, detail, rests_on, suspended): frozen. code is one of codes.codes_of("partition"),
        else ValueError. signs is the ProbeOutcome's, unchanged. deciding: the ProbeOutcome's for a collision, () for bounded,
        else the ids of the signs that are not silent, in order. rival_ids: the pending_teacher rivals the plan says differ at
        this probe, in plan order. detail: the undecided code (or text) for bounded; "no premise speaks of the result here" for an empty domain
        (dof_zero, the lead's decision, 2026-12-05); else "<n> of <m> outcomes allowed".
    rests_on and suspended (Phase 2M, unit 10; both default to ()): the frame defaults among the outcome's deciding premises and the
        defaults suspended to decide it, copied from the ProbeOutcome. A region is warranted at the floor iff rests_on == (); what rests on
        a default is useful, never known (design item 7). A region with suspended set is open where a pending rival differs there.
    A probe the confirmed preconditions exclude (ProbeOutcome.excluded) has no region unless a pending rival differs there (a
        call question of an input condition): then an open region, deciding the excluded preconditions' ids, detail
        "outside the declared inputs unless <ids> is varied", allowed the outcomes with them lifted (the lead's decision,
        2026-12-05).
    Group(ids, regions): frozen; one collision and its regions. ids is the first region's deciding.
    Partition(regions, collisions): frozen. floor: the regions that rest on no frame default; useful: the rest. Disjoint, and together every
        region, in order.
    partition(outcomes, plan, resolutions) -> Partition. The collision regions are grouped by frozenset(region.deciding): the
        same ids in another order are one collision; groups are in order of first appearance.

Dependencies: separators (ProbeOutcome, Plan, probe_key), resolvers (Resolution), codes. Pure. Standard library and the
package's own modules only.
"""

from dataclasses import dataclass

from uroboros import codes, separators
from uroboros.resolvers import Resolution

SOURCE = "partition"
_PENDING = "pending_teacher"


@dataclass(frozen=True)
class Region:
    probe: separators.Probe
    code: str
    allowed: tuple[object, ...]
    domain: tuple[object, ...]
    signs: tuple[tuple[str, str], ...]
    deciding: tuple[str, ...]
    rival_ids: tuple[str, ...]
    detail: str
    rests_on: tuple[str, ...] = ()
    suspended: tuple[str, ...] = ()

    def __post_init__(self):
        if not codes.is_code(SOURCE, self.code):
            raise ValueError(f"unknown partition code: {self.code}")


@dataclass(frozen=True)
class Group:
    ids: tuple[str, ...]
    regions: tuple[Region, ...]


@dataclass(frozen=True)
class Partition:
    regions: tuple[Region, ...]
    collisions: tuple[Group, ...]

    @property
    def floor(self) -> tuple[Region, ...]:
        """The regions warranted at the floor: those that rest on no frame default."""
        return tuple(region for region in self.regions if region.rests_on == ())

    @property
    def useful(self) -> tuple[Region, ...]:
        """The regions that rest on a frame default: useful, never known."""
        return tuple(region for region in self.regions if region.rests_on != ())


def _differing(plan: separators.Plan, resolutions: tuple[Resolution, ...]) -> dict[tuple, tuple[str, ...]]:
    """For each probe key, the pending rival ids a separating separation differs at, in plan order."""
    pending = {r.rival_id for r in resolutions if r.code == _PENDING}
    found: dict[tuple, list[str]] = {}
    for separation in plan.separations:
        if separation.code == "separating" and separation.rival_id in pending:
            for probe in separation.probes:
                found.setdefault(separators.probe_key(probe), []).append(separation.rival_id)
    return {key: tuple(ids) for key, ids in found.items()}


def _code(outcome: separators.ProbeOutcome, rival_ids: tuple[str, ...]) -> str:
    if outcome.undecided != "":
        return "bounded"
    if outcome.domain == ():
        return "dof_zero"  # no premise speaks of the result here: nothing is said, so every outcome stands
    if outcome.allowed == ():
        return "collision"
    if outcome.suspended != () and rival_ids != ():
        return "open"  # a suspended default left the roles it covered open: asked where a pending rival differs
    if len(outcome.allowed) == 1 and len(outcome.domain) >= 2:
        return "dof_plus"
    if rival_ids != ():
        return "open"
    if len(outcome.allowed) < len(outcome.domain):
        return "dof_minus"
    return "dof_zero"


def _deciding(outcome: separators.ProbeOutcome, code: str) -> tuple[str, ...]:
    if code == "collision":
        return outcome.deciding
    if code == "bounded" or outcome.domain == ():
        return ()
    return tuple(ob_id for ob_id, sign in outcome.signs if sign != "silent")


def _detail(outcome: separators.ProbeOutcome, code: str) -> str:
    if code == "bounded":
        return outcome.undecided
    if outcome.domain == ():
        return "no premise speaks of the result here"
    return f"{len(outcome.allowed)} of {len(outcome.domain)} outcomes allowed"


def _region(outcome: separators.ProbeOutcome, differing: dict[tuple, tuple[str, ...]]) -> Region | None:
    rival_ids = differing.get(separators.probe_key(outcome.probe), ())
    if outcome.excluded:
        return _excluded_region(outcome, rival_ids)
    code = _code(outcome, rival_ids)
    return Region(outcome.probe, code, outcome.allowed, outcome.domain, outcome.signs, _deciding(outcome, code),
                  rival_ids, _detail(outcome, code), outcome.rests_on, outcome.suspended)


def _excluded_region(outcome: separators.ProbeOutcome, rival_ids: tuple[str, ...]) -> Region | None:
    """A probe outside the declared inputs: a region only where a pending rival differs (a call question), and then open."""
    if not rival_ids:
        return None
    detail = f"outside the declared inputs unless {', '.join(outcome.excluded)} is varied"
    return Region(outcome.probe, "open", outcome.allowed, outcome.domain, outcome.signs, outcome.excluded, rival_ids, detail,
                  outcome.rests_on, outcome.suspended)


def _collisions(regions: tuple[Region, ...]) -> tuple[Group, ...]:
    grouped: dict[frozenset[str], list[Region]] = {}
    for region in regions:
        if region.code == "collision":
            grouped.setdefault(frozenset(region.deciding), []).append(region)
    return tuple(Group(members[0].deciding, tuple(members)) for members in grouped.values())


def partition(outcomes: tuple[separators.ProbeOutcome, ...], plan: separators.Plan,
              resolutions: tuple[Resolution, ...]) -> Partition:
    differing = _differing(plan, resolutions)
    made = (_region(outcome, differing) for outcome in outcomes)
    regions = tuple(region for region in made if region is not None)
    return Partition(regions, _collisions(regions))

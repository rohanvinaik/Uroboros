"""The typed state of each rival (docs/SEMANTIC_COMPUTER.md, Parts 5 and Rival resolution; docs/BUILD_SPEC.md, L4,
unit 2).

Frozen interface (L4, unit 2):
    RivalState(rival_id, code, open_site, detail): frozen dataclass. code is one of codes.codes_of("rival_state").
        open_site: the target obligation's site is open (its sign is "open"). detail names the separation code and direction.
    site_is_open(obligation) -> bool: True iff the sign is "open" (the sentence leaves the site undecided: the lead's decision).
    state_of(separation, target_obligation, context, observations=None) -> RivalState. In order:
        1. the target's scope does not apply in the context: out_of_scope;
        2. the separation is agreeing: equivalent; no_probe: no_separator; bounded: bounded;
        3. separating at an open site: open_question; and, whatever the target's sign, separating with the direction
           call_question (the rival differs from an input condition only in whether the function is ever called, so it
           needs the person: the lead's decision, Rohan 2026-12-05, "Agreed"): open_question;
        4. separating at a settled site, direction narrowing: admissible;
        5. separating at a settled site, direction fence: if observations has the rival id, its value, which must be
           "observed" or "unreached" (anything else is a ValueError); else refuted_by_authority.
    states(plan, generated, obligations, context, observations=None) -> tuple[RivalState, ...]: one per separation of the
        plan, in plan order. Each separation is paired with its target obligation by the generated entry of the same rival
        id; a rival with no generated entry, or a target that is not among the obligations, is a ValueError.

Standard library only.
"""

from dataclasses import dataclass

from uroboros import codes, scope, separators
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.operators import Generated

SOURCE = "rival_state"
_OBSERVED_VALUES = ("observed", "unreached")


@dataclass(frozen=True)
class RivalState:
    rival_id: str
    code: str
    open_site: bool
    detail: str

    def __post_init__(self):
        if not codes.is_code(SOURCE, self.code):
            raise ValueError(f"unknown rival state: {self.code}")


def site_is_open(obligation: Obligation | HistoryObligation) -> bool:
    return obligation.sign == "open"


def state_of(separation: separators.Separation, target: Obligation | HistoryObligation, context: scope.Unit,
             observations: dict[str, str] | None = None) -> RivalState:
    open_site = site_is_open(target)
    detail = f"separation {separation.code}; direction {separation.direction or 'none'}"
    if not scope.applies(target.scope, context):
        return RivalState(separation.rival_id, "out_of_scope", open_site, detail)
    code = _code_for(separation, open_site, observations)
    return RivalState(separation.rival_id, code, open_site, detail)


def _code_for(separation: separators.Separation, open_site: bool, observations: dict[str, str] | None) -> str:
    if separation.code == "agreeing":
        return "equivalent"
    if separation.code == "no_probe":
        return "no_separator"
    if separation.code == "bounded":
        return "bounded"
    if separation.code != "separating":
        raise ValueError(f"unknown separation code: {separation.code}")
    if open_site or separation.direction == "call_question":
        return "open_question"
    if separation.direction == "narrowing":
        return "admissible"
    if separation.direction != "fence":
        raise ValueError(f"a separating rival has no direction: {separation.direction}")
    return _observed_or_refuted(separation.rival_id, observations)


def _observed_or_refuted(rival_id: str, observations: dict[str, str] | None) -> str:
    if observations is None or rival_id not in observations:
        return "refuted_by_authority"
    value = observations[rival_id]
    if value not in _OBSERVED_VALUES:
        raise ValueError(f"an observation of {rival_id} must be observed or unreached, not {value}")
    return value


def states(plan: separators.Plan, generated: tuple[Generated, ...], obligations: tuple, context: scope.Unit,
           observations: dict[str, str] | None = None) -> tuple[RivalState, ...]:
    by_rival = {entry.rival.id: entry for entry in generated if entry.code == "generated" and entry.rival is not None}
    out: list[RivalState] = []
    for separation in plan.separations:
        entry = by_rival.get(separation.rival_id)
        if entry is None:
            raise ValueError(f"no generated rival {separation.rival_id} for its separation")
        target = _target(obligations, entry.obligation_id)
        out.append(state_of(separation, target, context, observations))
    return tuple(out)


def _target(obligations: tuple, obligation_id: str):
    for ob in obligations:
        if ob.id == obligation_id:
            return ob
    raise ValueError(f"no obligation {obligation_id} for a rival")

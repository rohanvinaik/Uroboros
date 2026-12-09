"""The state unit of the planner (docs/BUILD_SPEC.md, Phase 2M, unit 9, design items 5 and 10, M-S6; docs/INTENT_LANGUAGE.md, State and
effects).

A method or constructor of a class with a known abstract value is planned as a state unit, beside the expression unit and the history
unit. Its probes are, for each node of state_model.reachable and each assignment of the method's parameters from the product of the
planner's input domains, Probe(path, assignment, "state", events): the assignment is the parameters and the "r@before" pairs, and the
events the witness's call events (e1, e2, ...) then the call's (the constructor's own event is e0, and a constructor's probe has no
before pair). A rival's directions, predictions and cover are an expression unit's, over the joint outcome: the premises of a reading are
its set of obligations with the frame defaults of that set (frame_default.defaults, recomputed for each reading: the defaults are a pure
function of the known set), and Prediction.allowed is the allowed joint outcomes of state_outcome.outcome_at. The unit's probes are bounded
by the ceiling, and a rival the cut probes do not separate is bounded (the planner's own rule).

Frozen interface (Phase 2M, unit 9; the planner's unit protocol, as _Expression's):
    is_state(brief, target) -> bool: the target is an Obligation scoped to a method or constructor of a class with a known abstract value.
    StateUnit(brief, path, known, rivals, ceiling): key = path, kind = "state". probes() -> (probes, cut, why). directions, predictions,
        preconditions as _Expression's. outcomes(probes) -> list[ProbeOutcome]: one per probe, with rests_on and suspended.
    predict_readings(readings, probe, brief, ceiling) -> tuple[Prediction, ...]: one Prediction per premise set at a state probe.

separators imports this module where it routes a unit (not at its top: this module imports separators).

Dependencies: frame_default, obligations, scope, separators, state_model, state_outcome, terms. Standard library only.
"""

import dataclasses
from itertools import islice, product

from uroboros import frame_default, obligations, scope, state_model, state_outcome
from uroboros.abstract_value import role_key
from uroboros.brief import Brief
from uroboros.obligations import Obligation
from uroboros.scope import Unit
from uroboros.separators import (Answer, Prediction, Probe, ProbeOutcome, _as_required, _holds, _swapped, claim)
from uroboros.terms import Term

_ADMITTED = ("known", "interpolated")


def is_state(brief: Brief, target: object) -> bool:
    """Whether the target is an obligation of a method or constructor of a class with a known abstract value."""
    if not isinstance(target, Obligation) or target.scope.unit.kind != "method":
        return False
    return _value_of(brief, target.scope.unit.path[:-1]) is not None


def _value_of(brief: Brief, class_path: tuple[str, ...]):
    return next((v for v in brief.abstract if v.unit == class_path and v.status == "known"), None)


def _known(obs: tuple) -> tuple[Obligation, ...]:
    """The obligations a reading is made of: known or interpolated. A suspended default (sign open), or a rival made of one, stays: it is a
    target for rivals, its role is open, and it is left out of the recomputed defaults (frame_default.defaults)."""
    return tuple(ob for ob in obs if isinstance(ob, Obligation) and ob.status in _ADMITTED)


def with_defaults(brief: Brief, path: tuple[str, ...], reading: tuple) -> tuple[Obligation, ...]:
    """The reading and the frame defaults of its method: the premises of the reading at a probe."""
    known = _known(reading)
    held = {ob.id for ob in known}
    own = tuple(d for d in frame_default.defaults(brief, known) if d.scope.unit.path == path and d.id not in held)
    return known + own


class StateUnit:
    """A state unit: a method or constructor of a class with an abstract value, its target set and the rivals generated for it."""

    def __init__(self, brief: Brief, path: tuple[str, ...], known: tuple, rivals: list[Obligation], ceiling: int):
        self.brief = brief
        self.key = path
        self.kind = "state"
        self.events: tuple[str, ...] = ()
        self.first = None
        self.ceiling = ceiling
        self.class_path = path[:-1]
        self.known = _known(known)
        self.context = Unit("method", path)
        self.target_set = tuple(ob for ob in self.known if scope.applies(ob.scope, self.context))
        self.rivals = rivals
        self._probes: tuple[tuple[Probe, ...], bool, str] | None = None

    # The probes.

    def probes(self) -> tuple[tuple[Probe, ...], bool, str]:
        if self._probes is None:
            self._probes = self._enumerated()
        return self._probes

    def _enumerated(self) -> tuple[tuple[Probe, ...], bool, str]:
        premises = self.known + frame_default.defaults(self.brief, self.known)
        value = _value_of(self.brief, self.class_path)
        names = [name for name, _domain in state_model.input_domains(self.brief, premises, self.key)]
        domains = [domain for _name, domain in state_model.input_domains(self.brief, premises, self.key)]
        if self.key[-1] == "__init__":
            return self._constructor_probes(names, domains)
        graph = state_model.reachable(self.brief, premises, self.class_path, self.ceiling)
        found: list[Probe] = []
        total = 0
        for index, node in enumerate(graph.nodes):
            before = tuple((role_key(role, "before"), held) for role, held in node.state)
            events = _events(node.witness)
            for combo in product(*domains):
                total += 1
                if len(found) < self.ceiling:
                    found.append(Probe(self.key, tuple(zip(names, combo)) + before, "state", events))
        cut = graph.bounded or total > self.ceiling
        if not found:
            return (), cut, "no state of the class is reachable by calls the premises pin" if value is not None else "no abstract value"
        return tuple(found), cut, ""

    def _constructor_probes(self, names: list[str], domains: list[tuple]) -> tuple[tuple[Probe, ...], bool, str]:
        combos = list(islice(product(*domains), self.ceiling + 1))
        chosen = combos[: self.ceiling]
        probes = tuple(Probe(self.key, tuple(zip(names, combo)), "state", ("e0",)) for combo in chosen)
        return probes, len(combos) > self.ceiling, "" if probes else "no probe values exist for a constructor parameter"

    # The planner's unit protocol.

    def preconditions(self, varied: str) -> list[Term]:
        """The claims of the target set that mention only input roles, the obligation being varied excepted."""
        names = [name for name, _domain in state_model.input_domains(self.brief, self.known, self.key)]
        return [claim(ob) for ob in self.target_set if ob.id != varied and obligations.is_precondition(ob, names)]

    def target_of(self, target_id: str) -> Obligation | None:
        return next((ob for ob in self.target_set if ob.id == target_id), None)

    def _readings(self, rival: Obligation, target_id: str) -> tuple[Obligation, Obligation, tuple, tuple]:
        original = self.target_of(target_id)
        assert original is not None
        target = _as_required(original) if original.sign == "open" else original
        varied = _as_required(rival) if original.sign == "open" else rival
        return (target, varied, with_defaults(self.brief, self.key, _swapped(self.target_set, original.id, target)),
                with_defaults(self.brief, self.key, _swapped(self.target_set, original.id, varied)))

    def directions(self, rival: Obligation, assignment: dict[str, object], target_id: str = "") -> tuple[Answer, Answer]:
        target, varied, target_set, rival_set = self._readings(rival, target_id)
        pair = tuple({ob.id: ob for ob in target_set + rival_set + (varied,)}.values())
        context, domains = state_outcome.domains_at(self.brief, pair, self.key, tuple(assignment.items()), self.ceiling)
        forward = _holds(target_set, {}, claim(varied), context, domains, self.ceiling)
        backward = _holds(rival_set, {}, claim(target), context, domains, self.ceiling)
        return forward, backward

    def predictions(self, rival: Obligation, assignment: dict[str, object], target_id: str = "") -> tuple[Prediction, Prediction]:
        _target, _varied, target_set, rival_set = self._readings(rival, target_id)
        return (self._prediction(target_set, assignment), self._prediction(rival_set, assignment))

    def _prediction(self, premises: tuple, assignment: dict[str, object]) -> Prediction:
        outcome = state_outcome.outcome_at(self.brief, premises, self.key, tuple(assignment.items()), self.ceiling)
        return Prediction(outcome.allowed, (), "allows" if outcome.allowed else "allows_nothing")

    # The outcomes at each probe.

    def outcomes(self, probes: tuple[Probe, ...]) -> list[ProbeOutcome]:
        premises = with_defaults(self.brief, self.key, self.target_set)
        return [dataclasses.replace(state_outcome.outcome_at(self.brief, premises, self.key, probe.assignment, self.ceiling),
                                    probe=probe) for probe in probes]


def _events(witness: tuple[tuple[str, tuple], ...]) -> tuple[str, ...]:
    """The call events of a probe: the witness's calls (not the constructor's, which is e0), then the call under probe."""
    calls = [step for step in witness if step[0] != "__init__"]
    return tuple(f"e{number}" for number in range(1, len(calls) + 2))


def predict_readings(readings: tuple[tuple, ...], probe: Probe, brief: Brief, ceiling: int) -> tuple[Prediction, ...]:
    """One Prediction per premise set at a state probe, each with the frame defaults of its own set."""
    out = []
    for reading in readings:
        outcome = state_outcome.outcome_at(brief, with_defaults(brief, probe.unit, reading), probe.unit, probe.assignment, ceiling)
        out.append(Prediction(outcome.allowed, (), "allows" if outcome.allowed else "allows_nothing"))
    return tuple(out)

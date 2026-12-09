"""What the examples tell (docs/BUILD_SPEC.md, Phase 2L, unit 10; design item 9; STORY_OF_STORIES section 3).

Across a unit's point examples, agreement (a rule), joint absence (a negative) and contradiction (an irrelevant condition)
are hypotheses. Each is a premise of kind `proposal`: it never removes a candidate in closure, it is shown on its own as an
alternative, and it only orders what the strict premises leave (hypothesis_rank). A hypothesis is never known and never
interpolated (Q2). History examples tell nothing here.

Frozen interface (pure):
    KINDS = ("rule", "negative", "irrelevant").
    Telling(kind, coordinate, atoms, examples): frozen; examples are the ids of the point examples that tell it.
    tellings(examples, brief, unit_path) -> tuple[Telling, ...]: examples are the compiled obligations (point or history).
    hypothesis_premises(tellings, site_id) -> tuple[Premise, ...]: id "<site>.h<n>", source "hypothesis", kind "proposal",
        identity "<kind>:<coordinate>:<sorted atoms, comma-joined>". Its test reads the examples it names from the snapshot.
    hypothesis_rank(candidate_id, closed) -> int: how many of closed.alternatives keep the candidate.
"""

from dataclasses import dataclass

from uroboros.brief import Brief
from uroboros.gse_code_tokens import frame_for, tokenize
from uroboros.obligations import Obligation
from uroboros.reading_coordinates import COORDINATES, features_of, holds
from uroboros.reading_types import Candidate, Closed, Premise, Snapshot

KINDS: tuple[str, ...] = ("rule", "negative", "irrelevant")


@dataclass(frozen=True)
class Telling:
    """A hypothesis over the examples: its kind, the coordinate it rules, its atoms and the ids of the examples."""

    kind: str
    coordinate: str
    atoms: frozenset[str]
    examples: tuple[str, ...]

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"unknown telling kind: {self.kind}")
        object.__setattr__(self, "atoms", frozenset(self.atoms))
        object.__setattr__(self, "examples", tuple(self.examples))


def tellings(examples, brief: Brief, unit_path: tuple[str, ...]) -> tuple[Telling, ...]:
    """The tellings of the point examples scoped to unit_path, in the order: rule channel, rule raises, the negatives in
    the brief's text order, irrelevant condition. Fewer than two such examples tell nothing."""
    points = _point_examples(examples, unit_path)
    if len(points) < 2:
        return ()
    ids = tuple(ob.id for ob in points)
    raised = [features_of(ob, brief)["raises"] for ob in points]
    channels = frozenset("raise" if names else "return" for names in raised)
    found: list[Telling] = []
    if len(channels) == 1:
        found.append(Telling("rule", "channel", channels, ids))
    if len(set(raised)) == 1 and len(raised[0]) == 1:
        found.append(Telling("rule", "raises", raised[0], ids))
    raised_any = frozenset().union(*raised)
    for name in _named_exceptions(brief, unit_path):
        if name not in raised_any:
            found.append(Telling("negative", "raises", frozenset({name}), ids))
    if channels == frozenset({"return", "raise"}):
        found.append(Telling("irrelevant", "condition", frozenset({"unconditional"}), ids))
    return tuple(found)


def hypothesis_premises(tellings, site_id: str) -> tuple[Premise, ...]:
    """One proposal premise per telling, numbered from 1 in the tellings' order."""
    return tuple(_premise(f"{site_id}.h{n}", telling) for n, telling in enumerate(tellings, 1))


def hypothesis_rank(candidate_id: str, closed: Closed) -> int:
    """How many of the closed site's alternatives keep the candidate."""
    return sum(1 for alternative in closed.alternatives if candidate_id in alternative.survivors)


def _point_examples(examples, unit_path: tuple[str, ...]) -> tuple[Obligation, ...]:
    return tuple(ob for ob in examples if isinstance(ob, Obligation) and ob.scope.unit.path == unit_path)


def _named_exceptions(brief: Brief, unit_path: tuple[str, ...]) -> tuple[str, ...]:
    """The exception names of the brief's prose spans (its EXCEPTION tokens), each once, in text order."""
    frame = frame_for(brief, unit_path)
    names: list[str] = []
    for span in brief.spans:
        for token in tokenize(span.text, frame):
            if token.kind == "EXCEPTION" and token.text not in names:
                names.append(token.text)
    return tuple(names)


def _premise(premise_id: str, telling: Telling) -> Premise:
    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        return _verdict(telling, candidate, snapshot)

    identity = f"{telling.kind}:{telling.coordinate}:{','.join(sorted(telling.atoms))}"
    return Premise(id=premise_id, source="hypothesis", kind="proposal", identity=identity, test=test)


def _verdict(telling: Telling, candidate: Candidate, snapshot: Snapshot) -> str | None:
    unit_path = _unit_path(telling, snapshot)
    features = _features(candidate, snapshot)
    scoped = candidate.obligation is not None and candidate.obligation.scope.unit.path == unit_path
    if telling.kind == "rule":
        if holds("has", telling.atoms, features[telling.coordinate]) or not scoped:
            return None
        return f"the examples {_ids(telling)} agree on {telling.coordinate} {_atoms(telling)}; this reading does not have it"
    if telling.kind == "negative":
        if holds("has", telling.atoms, features[telling.coordinate]):
            return f"the examples {_ids(telling)} never raise {_atoms(telling)}"
        return None
    if scoped and features["condition"] == frozenset({"unconditional"}) and features["channel"]:
        return f"the examples {_ids(telling)} both return and raise, so an unconditional reading is not the rule"
    return None


def _unit_path(telling: Telling, snapshot: Snapshot) -> tuple[str, ...]:
    """The unit path of the examples the telling names, read from the snapshot. ValueError when they are not there."""
    by_id = {ob.id: ob for ob in snapshot.examples}
    paths = {by_id[ob_id].scope.unit.path for ob_id in telling.examples if ob_id in by_id}
    if len(paths) != 1:
        raise ValueError(f"the examples {_ids(telling)} are not in the snapshot, or are not one unit")
    return paths.pop()


def _features(candidate: Candidate, snapshot: Snapshot) -> dict[str, frozenset[str]]:
    if candidate.obligation is None:
        return {name: frozenset() for name in COORDINATES}
    if snapshot.brief is None:
        raise ValueError("a hypothesis reads the candidate's coordinates, and the snapshot has no brief")
    return features_of(candidate.obligation, snapshot.brief)


def _ids(telling: Telling) -> str:
    return ", ".join(telling.examples)


def _atoms(telling: Telling) -> str:
    return ", ".join(sorted(telling.atoms))

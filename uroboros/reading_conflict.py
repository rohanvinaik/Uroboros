"""A certified nothing and the collision repair (docs/BUILD_SPEC.md, Phase 2L, unit 12; design item 6, `certified_none`).

A site with no survivor is a named conflict with the causes that removed every candidate. Where the cause is an example against a
reading, the conflict is Phase 2S's collision: the reading is admitted and the existing repair question asks which yields. The
example is never silently preferred.

Frozen interface (pure):
    ROUTES = ("collision", "ask", "hand_back").
    Conflict(site_id, route, causes, admitted, detail): frozen. causes are the Removals of the closed site, every removal of every
        candidate; admitted are candidate ids; detail is text.
    conflict_of(closed, without_examples, lifted) -> Conflict. closed is the site's Closed with no survivor; without_examples is the
        same site closed with no premise of source "example"; lifted holds the ids of the obligations `example_check.lift` made from
        the history examples (`<example id>.<event>`) and the ids of the point examples (a premise already, counting as lifted); an
        example is lifted when an entry is its id or begins with its id and a ".". ValueError when closed has a survivor.

Rules, in the order they are tried. (3) `without_examples` has no survivor: `hand_back`, the detail naming every removal's cause.
(2) two or more survivors: `ask`. (1) exactly one survivor `s`: `collision` admitting `(s,)` when `s` is removed by an example and
every example that removes a candidate is lifted; otherwise (4) `hand_back`, naming each such example that is not lifted ("example
<id> not lifted: its earlier calls are not pinned") or, where no example removed `s`, saying so.
"""

from dataclasses import dataclass

from uroboros.reading_types import Closed, Removal

ROUTES: tuple[str, ...] = ("collision", "ask", "hand_back")
_EXAMPLE = "example"
_IDENTITY = "example:"


@dataclass(frozen=True)
class Conflict:
    site_id: str
    route: str
    causes: tuple[Removal, ...]
    admitted: tuple[str, ...]
    detail: str

    def __post_init__(self):
        if self.route not in ROUTES:
            raise ValueError(f"not a route: {self.route!r}")


def conflict_of(closed: Closed, without_examples: Closed, lifted: tuple[str, ...]) -> Conflict:
    """The conflict of a site closed with no survivor, and the route that settles it."""
    if closed.survivors:
        raise ValueError(f"site {closed.site_id} has survivors: it is not a conflict")
    causes = closed.removals
    if not without_examples.survivors:
        return Conflict(closed.site_id, "hand_back", causes, (), _removals_text(causes))
    if len(without_examples.survivors) == 1:
        return _collision_or_hand_back(closed, causes, without_examples.survivors[0], lifted)
    return Conflict(closed.site_id, "ask", causes, (), "several readings survive without the examples")


def _collision_or_hand_back(closed: Closed, causes: tuple[Removal, ...], survivor: str, lifted: tuple[str, ...]) -> Conflict:
    by_example = _example_removals(closed)
    unlifted = [example for example in by_example if not _is_lifted(example, lifted)]
    if unlifted:
        detail = "; ".join(f"example {example} not lifted: its earlier calls are not pinned" for example in unlifted)
        return Conflict(closed.site_id, "hand_back", causes, (), detail)
    if not any(survivor in removed for removed in by_example.values()):
        return Conflict(closed.site_id, "hand_back", causes, (), f"no example removes {survivor}: {_removals_text(causes)}")
    return Conflict(closed.site_id, "collision", causes, (survivor,),
                    f"{survivor} is admitted beside the examples: " + _removals_text(_example_causes(closed)))


def _example_removals(closed: Closed) -> dict[str, set[str]]:
    """By example id, in order of first removal, the candidate ids the example removed."""
    example_of = {premise.id: str(premise.identity)[len(_IDENTITY):] for premise in closed.premises
                  if premise.source == _EXAMPLE and str(premise.identity).startswith(_IDENTITY)}
    found: dict[str, set[str]] = {}
    for removal in closed.removals:
        if removal.source == _EXAMPLE:
            found.setdefault(example_of.get(removal.premise_id, removal.premise_id), set()).add(removal.candidate_id)
    return dict(sorted(found.items()))


def _example_causes(closed: Closed) -> tuple[Removal, ...]:
    return tuple(removal for removal in closed.removals if removal.source == _EXAMPLE)


def _is_lifted(example: str, lifted: tuple[str, ...]) -> bool:
    return any(entry == example or entry.startswith(example + ".") for entry in lifted)


def _removals_text(removals: tuple[Removal, ...]) -> str:
    return "; ".join(f"{r.candidate_id} removed by {r.premise_id}: {r.cause}" for r in removals)

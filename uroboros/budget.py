"""The σ-derived limits, the non-progress counters, the reply allowance and the instrument ceiling (docs/BUILD_SPEC.md,
L7, the budget.py row, and Budgets; docs/SEMANTIC_COMPUTER.md, The controller's moves).

Whose decision each rule is. Rohan's words: "σ is the budget. There are no fixed counts." (BUILD_SPEC, Budgets, from his
rulings of 2026-12-04: "Budget is based on how complex the task is ... σ is *literally* a complexity metric."); the
stop rules are "as many consecutive non-progress attempts as σ remaining" (construction), "as many ... re-proposals as
there are spans still unconfirmed" (reading) and "as many ... moves as there are constructive regions remaining" (form);
the solver's and planner's bound is "an instrument ceiling, not a task budget ... which budget.py reads and record.py
records" (BUILD_SPEC, Budgets); "never doubled without bound" (prompt 234). The lead's decisions, not Rohan's rulings:
  - σ remaining is the minimum cover of the separating rivals not yet refuted on the incumbent (the definition is the
    lead's, approved by Rohan as "(σ remaining)");
  - max(…, 1): with nothing remaining, one non-progress attempt ends that phase;
  - the counters reset to 0 on progress and rise by 1 otherwise;
  - the reply allowance one token per character of the opened slots and their checks only;
  - the instrument ceiling has no default: a flag or the UROBOROS_CEILING variable must declare it;
  - sigma_remaining's exact is also False when the plan's own σ is not exact (a cut or a bounded rival anywhere).

Frozen interface (L7, unit 2):
    Ceiling(value, source): source is "flag" or "env".
    ceiling(flag, env=os.environ) -> Ceiling. flag if given, else env["UROBOROS_CEILING"]. Neither, or not a positive
        integer, is a ValueError naming both ways to declare it.
    sigma_remaining(plan, refuted, ceiling) -> (size, exact). The minimum cover of the separating rivals of the plan whose
        ids are not in refuted, by separators.unit_cover (the planner's own cover).
    Counters(construction, reading, form): consecutive non-progress counts, each 0 at the start.
    after_construction / after_reading / after_form(counters, progressed) -> Counters.
    construction_exhausted(counters, sigma_remaining), reading_exhausted(counters, unconfirmed_spans),
    form_exhausted(counters, constructive_regions) -> bool.
    reply_allowance(slots_text) -> int.

Standard library and uroboros.separators only.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass, replace

from uroboros import separators

ENV_VAR = "UROBOROS_CEILING"
FLAG = "flag"
ENV = "env"
_SEPARATING = "separating"


@dataclass(frozen=True)
class Ceiling:
    value: int
    source: str

    def __post_init__(self):
        if self.source not in (FLAG, ENV):
            raise ValueError(f"unknown ceiling source: {self.source}")


def ceiling(flag: int | None, env: Mapping[str, str] = os.environ) -> Ceiling:
    """The instrument ceiling: the flag when given, else the environment variable. There is no default."""
    if flag is not None:
        return Ceiling(_positive(flag, f"the flag value {flag!r}"), FLAG)
    raw = env.get(ENV_VAR)
    if raw is None:
        raise ValueError(_undeclared())
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{ENV_VAR} is not an integer: {raw!r}. {_undeclared()}") from None
    return Ceiling(_positive(value, f"{ENV_VAR}={raw!r}"), ENV)


def _undeclared() -> str:
    return (
        "no instrument ceiling is declared: give a positive integer as the ceiling flag, or set "
        f"{ENV_VAR} to one. The ceiling is a property of this environment and has no default."
    )


def _positive(value: int, how: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"the instrument ceiling must be a positive integer, got {how}. {_undeclared()}")
    return value


def sigma_remaining(plan: separators.Plan, refuted: frozenset[str], ceiling: int) -> tuple[int, bool]:
    """The size of the minimum cover of the separating rivals not in refuted, and whether it is exact."""
    if ceiling < 1:
        raise ValueError("the ceiling is at least 1")
    registry: list[separators.Probe] = []
    separated = [
        _covering_indexes(separation, registry)
        for separation in plan.separations
        if separation.code == _SEPARATING and separation.rival_id not in refuted
    ]
    indexes, exact = separators.unit_cover(separated, separators.Budget(ceiling))
    return len(indexes), exact and plan.exact


def _covering_indexes(separation: separators.Separation, registry: list[separators.Probe]) -> tuple[int, ...]:
    """The registry indexes covering one separating rival: a fence only where it fences, a narrowing anywhere it
    separates (the planner's own rule, separators._covering)."""
    fence_only = "fence" in separation.directions
    indexes: list[int] = []
    for position, probe in enumerate(separation.probes):
        if fence_only and separation.directions[position] != "fence":
            continue
        indexes.append(_register(registry, probe))
    if not indexes:
        raise ValueError(f"the separating rival {separation.rival_id} has no covering probe")
    return tuple(sorted(set(indexes)))


def _register(registry: list[separators.Probe], probe: separators.Probe) -> int:
    """The probe's index in the registry, added when new. Probes hold lists, so they are compared, not hashed."""
    if probe not in registry:
        registry.append(probe)
    return registry.index(probe)


@dataclass(frozen=True)
class Counters:
    construction: int = 0  # consecutive non-progress construction attempts
    reading: int = 0  # consecutive non-progress re-proposals
    form: int = 0  # consecutive non-progress form moves


def _bump(count: int, progressed: bool) -> int:
    return 0 if progressed else count + 1


def after_construction(counters: Counters, progressed: bool) -> Counters:
    """progressed: the transition step is rung_up, or any change is gained."""
    return replace(counters, construction=_bump(counters.construction, progressed))


def after_reading(counters: Counters, progressed: bool) -> Counters:
    """progressed: more spans are confirmed than before. Called for a re-read only: the first reading of a span is not counted,
    so a one-span brief gets one re-read, with its feedback, before its span goes to ask."""
    return replace(counters, reading=_bump(counters.reading, progressed))


def after_form(counters: Counters, progressed: bool) -> Counters:
    """progressed: the move's constructive verdict is no longer constructive."""
    return replace(counters, form=_bump(counters.form, progressed))


def _limit(remaining: int) -> int:
    if remaining < 0:
        raise ValueError(f"a remaining count is not negative: {remaining}")
    return max(remaining, 1)


def construction_exhausted(counters: Counters, sigma_remaining: int) -> bool:
    return counters.construction >= _limit(sigma_remaining)


def reading_exhausted(counters: Counters, unconfirmed_spans: int) -> bool:
    return counters.reading >= _limit(unconfirmed_spans)


def form_exhausted(counters: Counters, constructive_regions: int) -> bool:
    return counters.form >= _limit(constructive_regions)


def reply_allowance(slots_text: str) -> int:
    """One token per character of slots_text (the lead's decision, 2026-12-05: live, qwen3.5:4b explained first and was cut at about
    90 tokens on `price`; with room it wrote a correct def after about 160 tokens of explanation, so two tokens per three
    characters was too few). slots_text is the text of the opened slots and their checks only (BUILD_SPEC:
    in proportion to the open slots; not the context and not the exclusions). It is a function of that text alone, so a retry of the
    same slots gets the same allowance: nothing here grows it; reply_incomplete narrows the slot, and a narrower slot has a
    smaller text and so a smaller allowance."""
    return len(slots_text)

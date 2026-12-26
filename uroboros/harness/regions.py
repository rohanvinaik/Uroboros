"""uroboros.harness.regions — the region diagnosis of one two-sign converge (docs/BUILD.md §A4).

Each survivor of the A1 residual falls in one region of the SW nesting I ⊆ J ⊆ L ⊆ R ⊆ P (ARCHITECTURE §2; SW §10): a
killable survivor is a search shortfall (L∖J); a crash-only, history-dependent, step-budget-divergent or unclassified
survivor is an instrument gap (R∖L); a candidate-equivalent survivor needs new admissible evidence (P∖R); a
proven-equivalent survivor is counted apart. This module judges nothing it is not given and writes nothing.

Frozen interface (change only with the integrator):

Regions         @dataclass(frozen=True): universe: tuple[str, ...] (every dimension of the residual, proven-equivalent
                ones included); killed: tuple[str, ...] (J, the universe minus the survivors); search_shortfall:
                tuple[str, ...] (L∖J); instrument_gap: tuple[str, ...] (R∖L); needs_evidence: tuple[str, ...] (P∖R);
                proven_equivalent: tuple[str, ...]; initially_split: int (I, the count universe_size − initial_survivors
                of pre-existing pins).
_region_of      (verdict_class: str) -> str: "search_shortfall" for "killable"; "instrument_gap" for "crash_only",
                "history_dependent", "step_budget_divergent" and "unclassified"; "needs_evidence" for
                "candidate_equivalent"; "proven_equivalent" for "proven_equivalent". Any other class raises KeyError.
diagnose        (payload: dict, residual: TwoSignResidual) -> Regions. payload is the converge's --json record; residual
                is its A1 residual. An unparsed residual gives Regions((), (), (), (), (), (), 0).
decomposition   (r: Regions) -> dict: {"solve": |P∖I|, "ind": |L∖I|, "blocked": |R∖L|, "ext": |P∖R|}, where P is
                killed ⊎ search_shortfall ⊎ instrument_gap ⊎ needs_evidence (a proven equivalence is no obligation,
                SW §13), and solve == ind + blocked + ext (uniform weight: counts).
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros.harness.residual import TwoSignResidual


@dataclass(frozen=True)
class Regions:
    universe: tuple[str, ...]
    killed: tuple[str, ...]
    search_shortfall: tuple[str, ...]
    instrument_gap: tuple[str, ...]
    needs_evidence: tuple[str, ...]
    proven_equivalent: tuple[str, ...]
    initially_split: int


def _region_of(verdict_class: str) -> str:
    """The region a survivor of Detective class ``verdict_class`` occupies (docs/BUILD.md §A4, "The mapping"). A class
    outside the mapping raises KeyError."""
    if verdict_class == "killable":
        return "search_shortfall"
    if verdict_class in ("crash_only", "history_dependent", "step_budget_divergent", "unclassified"):
        return "instrument_gap"
    if verdict_class == "candidate_equivalent":
        return "needs_evidence"
    if verdict_class == "proven_equivalent":
        return "proven_equivalent"
    raise KeyError(verdict_class)


def diagnose(payload: dict, residual: TwoSignResidual) -> Regions:
    """The region diagnosis of one two-sign converge (docs/BUILD.md §A4). ``payload`` is the converge's --json
    record and ``residual`` its A1 residual. An unparsed residual gives Regions((), (), (), (), (), (), 0). Otherwise
    killed is the universe minus the survivor ids; each survivor, in residual order, goes to the region _region_of
    gives its class; and initially_split is universe_size - initial_survivors when the payload's initial_survivors is
    an int (not a bool), floored at 0, and 0 otherwise."""
    if residual.standing == "unparsed":
        return Regions((), (), (), (), (), (), 0)
    universe = residual.universe
    survivor_ids = {s.mutant_id for s in residual.survivors}
    killed = tuple(d for d in universe if d not in survivor_ids)
    buckets: dict[str, list[str]] = {
        "search_shortfall": [],
        "instrument_gap": [],
        "needs_evidence": [],
        "proven_equivalent": [],
    }
    for s in residual.survivors:
        buckets[_region_of(s.verdict_class)].append(s.mutant_id)
    initial = payload.get("initial_survivors")
    if isinstance(initial, int) and not isinstance(initial, bool):
        initially_split = max(0, len(universe) - initial)
    else:
        initially_split = 0
    return Regions(
        universe,
        killed,
        tuple(buckets["search_shortfall"]),
        tuple(buckets["instrument_gap"]),
        tuple(buckets["needs_evidence"]),
        tuple(buckets["proven_equivalent"]),
        initially_split,
    )


def decomposition(r: Regions) -> dict:
    """The I-relative decomposition of the regions (docs/BUILD.md §A4). The obligations are P = killed ⊎
    search_shortfall ⊎ instrument_gap ⊎ needs_evidence: a proven equivalence is no obligation (SW §13), so the
    proven-equivalent survivors are left out of solve. solve = len(universe) - len(proven_equivalent) - initially_split;
    ind = len(killed) + len(search_shortfall) - initially_split (L∖I); blocked = len(instrument_gap) (R∖L);
    ext = len(needs_evidence) (P∖R). ind is not solve - blocked - ext, which would absorb a proven survivor."""
    solve = len(r.universe) - len(r.proven_equivalent) - r.initially_split
    ind = len(r.killed) + len(r.search_shortfall) - r.initially_split
    blocked = len(r.instrument_gap)
    ext = len(r.needs_evidence)
    return {"solve": solve, "ind": ind, "blocked": blocked, "ext": ext}

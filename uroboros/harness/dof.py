"""uroboros.harness.dof — the DOF ternary and resolution status of one two-sign converge (docs/BUILD.md §A3).

A dimension's sign (+ or -) is settled only by an intent kill: a test whose origin is "intent" kills it. A
dimension that only characterization or unattributed tests kill pins the behavior, not intent, so it stays
unresolved. A dimension that no test kills is a survivor, also unresolved. This module judges nothing it is not given
and writes nothing.

Frozen interface (change only with the integrator):

Dof          @dataclass(frozen=True): dimension: str; polarity: str; pinned_by: str. For the unresolved region only.
             polarity is "positive" or "negative" (μ⁻, a dimension id starting ``OUTPUT_``); pinned_by is
             "characterization" (killed, but by no intent test: characterization or unattributed) or "none"
             (a survivor).
DofSplit     @dataclass(frozen=True): plus: tuple[str, ...]; minus: tuple[str, ...]; unresolved: tuple[Dof, ...].
             plus and minus are the intent-pinned dimension ids (resolved + and -); unresolved is everything a person
             must still settle.
_dof_class   (polarity: str, in_intent: bool, in_any: bool) -> str, returning "plus", "minus", "characterization" or
             "open".
classify     (payload: dict, residual: TwoSignResidual) -> DofSplit. ``payload`` is the converge's ``--json`` record;
             ``residual`` is its A1 residual. An unparsed residual gives DofSplit((), (), ()); otherwise every
             dimension of the residual's universe is placed, in universe order, by _dof_class.
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros.harness.residual import TwoSignResidual


@dataclass(frozen=True)
class Dof:
    dimension: str
    polarity: str
    pinned_by: str


@dataclass(frozen=True)
class DofSplit:
    plus: tuple[str, ...]
    minus: tuple[str, ...]
    unresolved: tuple[Dof, ...]


def _dof_class(polarity: str, in_intent: bool, in_any: bool) -> str:
    """The DOF class of one dimension: "plus" when an intent test kills it and its polarity is "positive"; "minus" when
    an intent test kills it and its polarity is "negative"; "characterization" when no intent test kills it but some test
    does; "open" otherwise."""
    if in_intent and polarity == "positive":
        return "plus"
    if in_intent and polarity == "negative":
        return "minus"
    if not in_intent and in_any:
        return "characterization"
    return "open"


def classify(payload: dict, residual: TwoSignResidual) -> DofSplit:
    """The DOF split of one two-sign converge (docs/BUILD.md §A3). Every dimension of the residual's universe, in
    universe order, is placed by _dof_class. A dimension an intent test kills is resolved: its polarity gives ``plus``
    or ``minus``. Every other dimension is unresolved: "characterization" when some test kills it, "none" when no test
    does (a survivor). An unparsed residual gives DofSplit((), (), ())."""
    if residual.standing == "unparsed":
        return DofSplit((), (), ())
    admitted = payload.get("function_basis", {}).get("admitted", [])
    intent_killed = {
        d for r in admitted if r.get("origin") == "intent" for d in r.get("discharged", {}).get("mutation_dims", [])
    }
    any_killed = {d for r in admitted for d in r.get("discharged", {}).get("mutation_dims", [])}
    plus: list[str] = []
    minus: list[str] = []
    unresolved: list[Dof] = []
    for d in residual.universe:
        polarity = "negative" if d.startswith("OUTPUT_") else "positive"
        code = _dof_class(polarity, d in intent_killed, d in any_killed)
        if code == "plus":
            plus.append(d)
        elif code == "minus":
            minus.append(d)
        elif code == "characterization":
            unresolved.append(Dof(d, polarity, "characterization"))
        elif code == "open":
            unresolved.append(Dof(d, polarity, "none"))
    return DofSplit(tuple(plus), tuple(minus), tuple(unresolved))

"""The form moves: the candidate moves the constructive verdicts name, listed only (docs/FORM.md, How a form move is carried
out; docs/BUILD_SPEC.md, L6). Rendering the writer requests is L7's.

Only a constructive verdict becomes a move (FORM.md, What taste may do before delivery). A destructive verdict blocks its
family and an ambiguous one is a named residual, so neither is listed here; a silent verdict is nothing. A family with no
mechanism here is a ValueError, never a silent skip.

Mechanisms:
    detective_transform: Detective's own deterministic transform (extract_function, through decompose --apply).
    linter_fix: a finding the pinned linter can fix itself, in a region the caller names.
    writer_request: a request rendered from the move for the writer; the transforms are the TEMPLATE_GRAMMAR moves, plus
        deduplicate and relocate, and lint and naming findings the linter cannot fix.

Frozen interface (L6, unit 2):
    Move(region, family, mechanism, gate, detail): gate names the proof gate.
    moves(verdicts, lint_fixable=frozenset()) -> tuple[Move, ...]: one Move per constructive verdict, in verdict order.

Standard library, Detective, and uroboros.form_controller for the Verdict type only.
"""

from dataclasses import dataclass

from Detective.templates import TEMPLATE_GRAMMAR

from uroboros.form_controller import Verdict

DETECTIVE_TRANSFORM = "detective_transform"
LINTER_FIX = "linter_fix"
WRITER_REQUEST = "writer_request"

DECOMPOSE_GATE = "Detective decompose --apply (its preservation proof)"
REQUEST_GATE = "Detective receipt + verify-rewrite"
BEHAVIOUR_GATE = "behaviour unchanged: the observer's tests and Detective's standing"
_TEMPLATE_GATES = {transform: f"Detective {gate}" for transform, gate in TEMPLATE_GRAMMAR.values()}
_REQUEST_FAMILIES = frozenset({"deduplicate", "relocate"})
_BEHAVIOUR_FAMILIES = frozenset({"lint_fix", "rename"})


@dataclass(frozen=True)
class Move:
    """One candidate form move, listed. Its gate is the proof gate that must pass before it is adopted."""

    region: tuple[str, ...]
    family: str
    mechanism: str
    gate: str
    detail: str


def moves(verdicts: tuple[Verdict, ...], lint_fixable: frozenset[tuple[str, ...]] = frozenset()) -> tuple[Move, ...]:
    """One Move per constructive verdict, in verdict order. Every family is checked for a mechanism, not only the
    constructive ones, so an unmapped family cannot pass unnoticed."""
    for verdict in verdicts:
        if verdict.family is not None:
            _mechanism_and_gate(verdict.family, verdict.region, lint_fixable)
    return tuple(_move(verdict, lint_fixable) for verdict in verdicts if verdict.code == "constructive")


def _move(verdict: Verdict, lint_fixable: frozenset[tuple[str, ...]]) -> Move:
    if verdict.family is None:
        raise ValueError("a constructive verdict must name its family; a silent verdict is never constructive")
    mechanism, gate = _mechanism_and_gate(verdict.family, verdict.region, lint_fixable)
    return Move(verdict.region, verdict.family, mechanism, gate, verdict.detail)


def _mechanism_and_gate(family: str, region: tuple[str, ...], lint_fixable: frozenset[tuple[str, ...]]) -> tuple[str, str]:
    if family == "extract_function":
        return DETECTIVE_TRANSFORM, DECOMPOSE_GATE
    if family == "lint_fix" and region in lint_fixable:
        return LINTER_FIX, BEHAVIOUR_GATE
    if family in _BEHAVIOUR_FAMILIES:
        return WRITER_REQUEST, BEHAVIOUR_GATE
    if family in _REQUEST_FAMILIES:
        return WRITER_REQUEST, REQUEST_GATE
    if family in _TEMPLATE_GATES:
        return WRITER_REQUEST, _TEMPLATE_GATES[family]
    raise ValueError(f"no move mechanism for family {family!r}")

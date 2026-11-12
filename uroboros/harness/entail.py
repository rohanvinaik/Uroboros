"""uroboros.harness.entail — exact entailment over a function's typed rules (docs/ARCHITECTURE.md, The build, item 7).

Ported from TrialLedger's layer two (``TrialLedger/layer2/assertions.py`` and ``entail.py`` at commit 4716ee6), with a
program vocabulary in place of the clinical one. It is a port, not a dependency: TrialLedger's engine owns clinical
entailment and is held at 96.5% mutant-complete; this one owns program-domain entailment and grows what a clinical
tool should not carry (integer types, comparisons between two inputs, outcome enumerations). Keep the lineage in this
docstring when the engines diverge.

Frozen shapes (change only with the integrator):

Literal     ``Literal(key, op, value)``: ``key`` is ``<qualname>.<parameter>`` or ``<qualname>.result``; ``op`` one of
            ``<``, ``<=``, ``>``, ``>=``, ``==``, ``!=``, ``in``, ``not_in``; ``value`` an int, float, str or bool, or for
            ``in``/``not_in`` a tuple of them. Integer-typed keys are compared as integers (``x <= 12`` is ``x < 13``).
Formula     a Literal, ``AllOf(parts)``, ``AnyOf(parts)`` or ``Not(part)``.
Premise     ``Premise(id, when, then, status)``: under ``when`` (a Formula, or None for always), ``then`` holds. A
            ``proposed`` premise is never used to decide; it only appears as a blocker.
Decision    ``Decision(result, proof, blockers)``: ``result`` one of RESULTS; ``proof`` the premise ids a decided result
            rests on (minimal, as TrialLedger computes it); ``blockers`` named reasons an undecided result is undecided
            (``undecided_by_constraints``, ``no_constraint_mentions_query``, ``proposed_refused:<id>``,
            ``resource_bound``, ``unspecified_boundary:<key>``).
Types       ``types``: ``{key: "int" | "float" | "str" | "bool" | ("enum", values)}``; an enumerated key is closed over
            its values; a result key over a function's declared outcomes.
"""

from __future__ import annotations

import dataclasses

ENTAILED = "ENTAILED"
REFUTED = "REFUTED"
UNDETERMINED = "UNDETERMINED"
INCONSISTENT = "INCONSISTENT"
UNSUPPORTED = "UNSUPPORTED"
RESULTS = (ENTAILED, REFUTED, UNDETERMINED, INCONSISTENT, UNSUPPORTED)
MAX_ASSIGNMENTS = 1 << 16


@dataclasses.dataclass(frozen=True)
class Literal:
    key: str
    op: str
    value: object


@dataclasses.dataclass(frozen=True)
class AllOf:
    parts: tuple


@dataclasses.dataclass(frozen=True)
class AnyOf:
    parts: tuple


@dataclasses.dataclass(frozen=True)
class Not:
    part: object


@dataclasses.dataclass(frozen=True)
class Premise:
    id: str
    when: object
    then: object
    status: str = "known"


@dataclasses.dataclass(frozen=True)
class Decision:
    result: str
    proof: tuple = ()
    blockers: tuple = ()


def decide(premises: list, query: object, types: dict, bound: int = MAX_ASSIGNMENTS) -> Decision:
    """Whether the known premises entail, refute or leave undecided the query, by exact finite enumeration over the
    keys the query's connected component depends on (TrialLedger's ``decide``). Satisfiability first: inconsistent
    premises entail nothing and answer INCONSISTENT with the conflicting ids as proof."""
    raise NotImplementedError


def cover(premises: list, keys: tuple, types: dict, outcome_key: str, bound: int = MAX_ASSIGNMENTS) -> dict:
    """Whether the known premises decide ``outcome_key`` at every value of ``keys`` (the authoring gate's coverage
    check), over a sample generated from the premises' own thresholds: each threshold k gives k-1, k and k+1, and one
    value beyond each end. ``{"covered": bool, "uncovered": [assignment, ...], "overlaps": [[id, id, assignment], ...]}``."""
    raise NotImplementedError

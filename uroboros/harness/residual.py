"""uroboros.harness.residual — the typed two-sign survivor residual of one Detective ``converge`` (docs/BUILD.md §A1).

A pure parser. It reads one settled two-sign ``converge`` payload (Detective's ``--json`` record: ``decision.state``,
``survivor_report``, ``function_basis``, ``policy_id``) and the function's entry in its certificate store
(``tests/detective/certificates.json``), and returns every surviving mutant with its polarity and its resolution status
as a typed object. It judges nothing and writes nothing. A3 (the DOF ternary) and Stage C (triage) consume it.

Frozen interface (change only with the integrator):

VERDICT_CLASSES   ("killable", "candidate_equivalent", "proven_equivalent", "crash_only", "history_dependent",
                  "step_budget_divergent", "unclassified"). The six names are the lists of Detective's
                  ``decision.state``; ``unclassified`` is the ids of ``survivor_report.unclassified``.
Survivor          frozen dataclass: mutant_id: str; polarity: str; verdict_class: str; witness: tuple | None;
                  resolution: str. Invariants: polarity is "positive" or "negative" (μ⁻, an id starting ``OUTPUT_``);
                  verdict_class is a member of VERDICT_CLASSES; resolution is always "unresolved".
TwoSignResidual   frozen dataclass: policy_id: str; universe: tuple[str, ...]; survivors: tuple[Survivor, ...];
                  standing: str.
residual          residual(payload: dict, certificates: dict, func_key: str) -> TwoSignResidual
"""

from __future__ import annotations

from dataclasses import dataclass

VERDICT_CLASSES = (
    "killable",
    "candidate_equivalent",
    "proven_equivalent",
    "crash_only",
    "history_dependent",
    "step_budget_divergent",
    "unclassified",
)

# The six lists of Detective's decision.state, in the order survivors are emitted.
_STATE_NAMES = (
    "killable",
    "candidate_equivalent",
    "proven_equivalent",
    "crash_only",
    "history_dependent",
    "step_budget_divergent",
)
_VERDICT_OF_STATE = {name: name for name in _STATE_NAMES}


@dataclass(frozen=True)
class Survivor:
    mutant_id: str
    polarity: str
    verdict_class: str
    witness: tuple | None
    resolution: str


@dataclass(frozen=True)
class TwoSignResidual:
    policy_id: str
    universe: tuple[str, ...]
    survivors: tuple[Survivor, ...]
    standing: str


def _polarity(mutant_id: str) -> str:
    """"negative" for a μ⁻ mutant (its id starts with ``OUTPUT_``), else "positive"."""
    return "negative" if mutant_id.startswith("OUTPUT_") else "positive"


def _verdict_class(state_key: str) -> str:
    """The VERDICT_CLASSES member of a decision.state list name, the identity over the six names. Any other key
    raises KeyError."""
    return _VERDICT_OF_STATE[state_key]


def residual(payload: dict, certificates: dict, func_key: str) -> TwoSignResidual:
    """The survivor residual of one two-sign converge ``payload``, qualified by the function's certificate.

    With no ``decision.state`` (not a settled two-sign run) the result has standing "unparsed" and no universe and no
    survivors. Otherwise the survivors come in this order: the six state lists in _STATE_NAMES order, each list's ids in
    payload order, then ``survivor_report.unclassified`` in its order. A killable survivor takes the witness of the
    first ``survivor_report.verdicts`` entry with its mutant_id, as a tuple, or None when there is no such entry or it
    has no witness; every other witness is None. Every resolution is "unresolved". The certificate's
    ``modulo.candidate_equivalent`` and ``modulo.crash_class`` must match the state's candidate_equivalent and
    crash_only lists as sets, or ValueError is raised.
    """
    state = payload.get("decision", {}).get("state")
    if not state:
        return TwoSignResidual(policy_id=payload.get("policy_id", ""), universe=(), survivors=(), standing="unparsed")
    report = payload["survivor_report"]
    survivors = []
    for name in _STATE_NAMES:
        for mutant_id in state.get(name, []):
            witness = None
            if name == "killable":
                entry = next((e for e in report["verdicts"] if e["mutant_id"] == mutant_id), None)
                if entry is not None and entry.get("witness") is not None:
                    witness = tuple(entry["witness"])
            survivors.append(Survivor(mutant_id, _polarity(mutant_id), _verdict_class(name), witness, "unresolved"))
    for mutant_id in report["unclassified"]:
        survivors.append(Survivor(mutant_id, _polarity(mutant_id), "unclassified", None, "unresolved"))
    certificate = certificates[func_key]
    modulo = certificate["modulo"]
    if set(modulo["candidate_equivalent"]) != set(state.get("candidate_equivalent", [])):
        raise ValueError(f"{func_key}: certificate modulo candidate_equivalent disagrees with decision.state")
    if set(modulo["crash_class"]) != set(state.get("crash_only", [])):
        raise ValueError(f"{func_key}: certificate modulo crash_class disagrees with decision.state crash_only")
    return TwoSignResidual(
        policy_id=payload["policy_id"],
        universe=tuple(payload["function_basis"]["obligations"]["mutation_dims"]),
        survivors=tuple(survivors),
        standing=certificate["standing"],
    )

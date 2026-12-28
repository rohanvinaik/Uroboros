"""uroboros.harness.residual — the typed two-sign survivor residual of one Detective ``converge`` (docs/BUILD.md §A1).

A pure parser. It reads one settled two-sign ``converge`` payload (Detective's ``--json`` record: ``decision.state``,
``survivor_report``, ``function_basis``, ``policy_id``) and the function's entry in its certificate store
(``tests/detective/certificates.json``), and returns every surviving mutant with its polarity and its resolution status
as a typed object. It judges nothing and writes nothing. A3 (the DOF ternary) and Stage C (triage) consume it.

Frozen interface (change only with the integrator):

VERDICT_CLASSES   ("killable", "candidate_equivalent", "proven_equivalent", "crash_only", "history_dependent",
                  "step_budget_divergent", "unclassified"). The six names are the lists of Detective's
                  ``decision.state``; ``unclassified`` is the sign records of ``survivor_report.unclassified_signs``, one
                  per id of ``survivor_report.unclassified``, in its order.
WitnessFact       frozen dataclass: args: tuple; original: str; mutant: str; state_pins: tuple | None. The distinguishing
                  fact of a killable survivor, as Detective declares it (survivor_report.verdicts[].witness): the input, its
                  two outcome reprs, and the receiver-state pins as a tuple of (attr, repr) pairs, or None. A witness that
                  is not a fact reads None (_is_witness_fact).
Survivor          frozen dataclass: mutant_id: str; polarity: str; verdict_class: str; witness: WitnessFact | None;
                  resolution: str; operator: str = ""; mode: str = "". Invariants: polarity, operator and mode are read
                  from the survivor's carrier, never from its id: a state-list survivor's from its
                  ``survivor_report.verdicts`` entry, an unclassified survivor's from its aligned sign record in
                  ``survivor_report.unclassified_signs``. polarity is "positive", "negative" (μ⁻) or "" when the carrier
                  names no entry or carries no polarity (an unknown sign, never a guess); operator and mode are the
                  carrier's, "" when absent; verdict_class is a member of VERDICT_CLASSES; resolution is always
                  "unresolved".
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
class WitnessFact:
    args: tuple
    original: str
    mutant: str
    state_pins: tuple | None


@dataclass(frozen=True)
class Survivor:
    mutant_id: str
    polarity: str
    verdict_class: str
    witness: WitnessFact | None
    resolution: str
    operator: str = ""
    mode: str = ""


@dataclass(frozen=True)
class TwoSignResidual:
    policy_id: str
    universe: tuple[str, ...]
    survivors: tuple[Survivor, ...]
    standing: str


def _verdict_class(state_key: str) -> str:
    """The VERDICT_CLASSES member of a decision.state list name, the identity over the six names. Any other key
    raises KeyError."""
    return _VERDICT_OF_STATE[state_key]


def _is_witness_fact(w: object) -> bool:
    """The shared predicate of the residual read-guard and the answer validator (``answer._question_ok``): True iff ``w``
    is None, or a dict whose ``args`` is a list or tuple and whose ``original`` and ``mutant`` are strings. Extra keys are
    ignored, and ``state_pins`` is not required."""
    return w is None or (
        isinstance(w, dict)
        and isinstance(w.get("args"), (list, tuple))
        and isinstance(w.get("original"), str)
        and isinstance(w.get("mutant"), str)
    )


def residual(payload: dict, certificates: dict, func_key: str) -> TwoSignResidual:
    """The survivor residual of one two-sign converge ``payload``, qualified by the function's certificate.

    With no ``decision.state`` (not a settled two-sign run) the result has standing "unparsed" and no universe and no
    survivors. Otherwise the survivors come in this order: the six state lists in _STATE_NAMES order, each list's ids in
    payload order, then the unclassified survivors in ``survivor_report.unclassified_signs`` order. Each state-list
    survivor is matched to the first ``survivor_report.verdicts`` entry with its mutant_id (a missing or non-list
    ``verdicts``, or a non-dict entry, matches nothing), and takes from that entry its ``polarity``, ``operator`` and
    ``mode`` (each "" when there is no such entry, the entry lacks it, or the value is not a string) and its witness as a
    WitnessFact (None when there is no such entry, when it has no witness, or when the witness is not a fact: see
    ``_is_witness_fact``; such a witness reads None and never raises, and its ``state_pins`` reads None unless it is a list
    of two-element lists or tuples). Each unclassified survivor has no
    verdict entry: its ``mutant_id``, ``polarity``, ``operator`` and ``mode`` are read from its sign record (each sign
    field "" when it is not a string), which sits at the same position in ``survivor_report.unclassified_signs`` as its id
    does in ``survivor_report.unclassified``, and its witness is None.
    There must be as many sign records as unclassified ids (an absent ``unclassified_signs`` counts as none), or
    ValueError is raised. Every resolution is "unresolved". The certificate's
    ``modulo.candidate_equivalent`` and ``modulo.crash_class`` must match the state's candidate_equivalent and
    crash_only lists as sets, or ValueError is raised.
    """
    state = payload.get("decision", {}).get("state")
    if not state:
        return TwoSignResidual(policy_id=payload.get("policy_id", ""), universe=(), survivors=(), standing="unparsed")
    report = payload["survivor_report"]
    listed = [(mutant_id, _verdict_class(name)) for name in _STATE_NAMES for mutant_id in state.get(name, [])]
    _verdicts = report.get("verdicts")
    _verdicts = _verdicts if isinstance(_verdicts, list) else []
    survivors = []
    for mutant_id, verdict_class in listed:
        entry = next((e for e in _verdicts if isinstance(e, dict) and e.get("mutant_id") == mutant_id), {})
        w = entry.get("witness")
        if _is_witness_fact(w) and isinstance(w, dict):
            sp = w.get("state_pins")
            state_pins = tuple(tuple(p) for p in sp) if isinstance(sp, list) and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in sp) else None
            witness = WitnessFact(tuple(w["args"]), w["original"], w["mutant"], state_pins)
        else:
            witness = None
        polarity, operator, mode = (
            value if isinstance(value, str) else ""
            for value in (entry.get("polarity", ""), entry.get("operator", ""), entry.get("mode", ""))
        )
        survivors.append(Survivor(mutant_id, polarity, verdict_class, witness, "unresolved", operator, mode))
    signs = report.get("unclassified_signs", [])
    if len(signs) != len(report["unclassified"]):
        raise ValueError(f"{func_key}: survivor_report.unclassified_signs is not aligned with survivor_report.unclassified")
    for sign in signs:
        polarity, operator, mode = (
            value if isinstance(value, str) else ""
            for value in (sign.get("polarity", ""), sign.get("operator", ""), sign.get("mode", ""))
        )
        survivors.append(Survivor(sign["mutant_id"], polarity, "unclassified", None, "unresolved", operator, mode))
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

"""Survivors as peers (docs/BUILD_SPEC.md, Phase 2L, unit 11; design item 6, `ask`; L-S8, L-S11).

Several survivors that a probe separates are put to the person by the existing separator and question machinery, ordered
by kappa, as peers: no survivor is "the brief's reading" (selection by order is what TrialLedger forbids). The answer is a
strict premise (`reading_premises.answer_premise`). Pure: no model, no clock.

Frozen interface:
    first_of(survivors) -> Candidate: the lowest key, ties by id (L-S11). "First" carries no preference.
    peer_obligation(candidate, first) -> Obligation | HistoryObligation: the candidate's obligation; for NONE, first's
        obligation with the sign "open" (it constrains nothing). ValueError when there is none to give.
    verdicts(survivors, snapshot, scope_known) -> (dict, bool): the separation code of each survivor but the first against
        the first ("separating", "agreeing", "no_probe", "bounded") and whether any is bounded. One separators.plan, the
        first taken known with the scope's known obligations; each other survivor a Generated of operator "reading", family
        "Reading". Where the first is NONE (it constrains nothing) the reference is the lowest other survivor's obligation
        with the sign "open".
    site_questions(closed, ending, snapshot, scope_known, span_text) -> tuple[Question, ...]: the questions of an ask,
        peers True, in kappa order (order_key).
    confirm_question(candidate, span_text, snapshot, scope_known) -> Question: the yes-or-no question of a lone proposal.
    choice_of(question, letter, closed) -> str: the candidate id the letter names.
    order_key(question, closed) -> tuple: (-kappa, -hypothesis_rank, site id), the order of the questions.
"""

import dataclasses

from uroboros import (
    reading_coordinates,
    reading_tellings,
    rival_state,
    resolvers,
    restatement,
    separators,
    questions,
)
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.operators import Generated, Rival
from uroboros.reading_endings import VERDICTS, Ending
from uroboros.reading_types import Candidate, Closed, Snapshot
from uroboros.terms import Lit

OPERATOR = "reading"
FAMILY = "Reading"
_SEPARATION_CODES = VERDICTS


def first_of(survivors: tuple[Candidate, ...]) -> Candidate:
    """The survivor of the lowest key, ties by id (L-S11). ValueError for none."""
    if not survivors:
        raise ValueError("there is no survivor to take the first of")
    return min(survivors, key=lambda c: (c.key, c.id))


def peer_obligation(candidate: Candidate, first: Candidate) -> Obligation | HistoryObligation:
    """The candidate's obligation; for NONE, first's with the sign "open", which constrains nothing."""
    if candidate.obligation is not None:
        return candidate.obligation
    if first.obligation is None:
        raise ValueError("neither the candidate nor the first has an obligation")
    return dataclasses.replace(first.obligation, sign="open")


def _brief(snapshot: Snapshot):
    if snapshot.brief is None:
        raise ValueError("the separation of readings reads the brief, and the snapshot has none")
    return snapshot.brief


def _channels(obligation, snapshot: Snapshot) -> tuple[str, ...]:
    """The channels a reading can move: the atoms of its channel coordinate."""
    return tuple(sorted(reading_coordinates.features_of(obligation, _brief(snapshot))["channel"]))


def _setup(survivors: tuple[Candidate, ...], snapshot: Snapshot, scope_known: tuple):
    """The first, the target taken known, the generated peers and the plan: one separators.plan."""
    if len(survivors) < 2:
        raise ValueError("peers need two survivors")
    first = first_of(survivors)
    others = tuple(sorted((c for c in survivors if c is not first), key=lambda c: (c.key, c.id)))
    reference = peer_obligation(first, others[0])
    target = dataclasses.replace(reference, id=first.id, status="known")
    generated = tuple(_generated(c, first, target, n, snapshot) for n, c in enumerate(others, 1))
    plan = separators.plan((target,) + tuple(scope_known), generated, _brief(snapshot), snapshot.ceiling)
    return first, others, target, generated, plan


def _generated(candidate: Candidate, first: Candidate, target, number: int, snapshot: Snapshot) -> Generated:
    peer = dataclasses.replace(peer_obligation(candidate, first), id=f"{target.id}~{number}", status="known")
    rival = Rival(id=candidate.id, operator=OPERATOR, family=FAMILY, obligation_id=target.id, site=candidate.id,
                  rival=peer, footprint=_channels(peer, snapshot), description=candidate.key)
    return Generated("generated", OPERATOR, target.id, rival, candidate.key)


def verdicts(survivors: tuple[Candidate, ...], snapshot: Snapshot, scope_known: tuple) -> tuple[dict[str, str], bool]:
    """The separation code of each survivor but the first, against the first, and whether any is bounded."""
    if len(survivors) < 2:
        return {}, False
    _first, _others, _target, _generated_, plan = _setup(tuple(survivors), snapshot, scope_known)
    found: dict[str, str] = {}
    for separation in plan.separations:
        if separation.code not in _SEPARATION_CODES:
            raise ValueError(f"not a separation code: {separation.code!r}")
        found[separation.rival_id] = separation.code
    return found, any(code == "bounded" for code in found.values())


def site_questions(closed: Closed, ending: Ending, snapshot: Snapshot, scope_known: tuple,
                   span_text: str) -> tuple[questions.Question, ...]:
    """The questions of an ask: one per separating probe, as peers, in kappa order (L-S11, rules 1 and 3)."""
    by_id = {c.id: c for c in closed.candidates}
    survivors = tuple(by_id[sid] for sid in ending.survivors)
    if len(survivors) < 2:
        return ()
    _first, _others, target, generated, plan = _setup(survivors, snapshot, scope_known)
    open_target = dataclasses.replace(target, sign="open")
    states = rival_state.states(plan, generated, (open_target,), target.scope.unit)
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    asked = questions.questions(plan, kappas, resolutions, generated, _brief(snapshot), (target,) + tuple(scope_known),
                                snapshot.ceiling)
    peers = tuple(dataclasses.replace(q, peers=True, sentence=span_text) for q in asked)
    return tuple(sorted(peers, key=lambda q: order_key(q, closed)))


def order_key(question: questions.Question, closed: Closed) -> tuple[int, int, str]:
    """kappa descending, then the hypothesis rank of the readings the question names (higher first), then the site id."""
    rank = max((reading_tellings.hypothesis_rank(rid, closed) for rid in question.rival_ids), default=0)
    return (-question.kappa, -rank, closed.site_id)


def confirm_question(candidate: Candidate, span_text: str, snapshot: Snapshot, scope_known: tuple) -> questions.Question:
    """A lone proposal-only survivor asked yes or no (L-S8): the candidate's restatement, then A yes and B no."""
    if candidate.obligation is None:
        raise ValueError("NONE is not asked as a proposal")
    probe = separators.Probe(tuple(candidate.obligation.scope.unit.path), (), "expression", ())
    readings = (questions.Reading("A", questions.PEER_YES), questions.Reading("B", questions.PEER_NO))
    return questions.Question(probe, 1, _restated(candidate.obligation, snapshot), "", readings, (candidate.id,),
                              (("B", (candidate.id,)),), True, span_text)


def _restated(obligation, snapshot: Snapshot) -> str:
    """The reading in words (restatement.words), with its applicability and its sign when they are not the plain ones."""
    brief = _brief(snapshot)
    result = restatement.result_role_of_scope(brief, tuple(obligation.scope.unit.path))
    if isinstance(obligation, HistoryObligation):
        return "; ".join(restatement.words(e.term, result) for e in obligation.history.expects if e.term is not None)
    body = restatement.words(obligation.body, result)
    where = "" if obligation.applicability == _TRUE else f"where {restatement.words(obligation.applicability, result)}, "
    return f"{where}{_SIGN_TEXT[obligation.sign]}{body}"


_TRUE = Lit(True)
_SIGN_TEXT = {"required": "", "forbidden": "it never holds that ", "permitted": "it may hold that ",
              "open": "it is left undecided that "}


def choice_of(question: questions.Question, letter: str, closed: Closed) -> str:
    """The candidate id the letter names: A is the first of the peers, another letter its first rival id."""
    if letter not in [reading.label for reading in question.readings]:
        raise ValueError(f"{letter} is not a reading of this question")
    if questions.is_confirmation(question):
        return question.rival_ids[0]
    if letter == "A":
        by_id = {c.id: c for c in closed.candidates}
        peers = closed.survivors if len(closed.survivors) >= 2 else closed.strict_survivors
        return first_of(tuple(by_id[sid] for sid in peers)).id
    return dict(question.letters)[letter][0]

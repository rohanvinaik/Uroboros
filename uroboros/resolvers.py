"""The resolvers, tried in order, and κ (docs/SEMANTIC_COMPUTER.md, Rival resolution; docs/BUILD_SPEC.md, L4, unit 3).

Frozen interface (L4, unit 3):
    Answer(rival_id, choice, authority): frozen dataclass. choice is "chosen" (this rival's reading was the one picked),
        "target" (the brief's reading was picked) or "other" (another rival's reading was picked). All three settle the
        rival as settled_by_teacher, with the answer kept.
        authority is "person" or "operator" only: a teacher's answer is never the brief's authority. ValueError for an unknown
        choice or authority.
    Resolution(rival_id, code, corpus, answer): frozen dataclass. code is one of codes.codes_of("resolvers"). corpus is
        "corpus_unmeasured" for a rival that reached the corpus resolver, else "". answer is the Answer that settled it, or None.
    resolve(states, answers=()) -> tuple[Resolution, ...]: per rival, in the resolvers' order.
        1. Structure (free): a state refuted_by_authority, observed, unreached or equivalent is settled_by_structure.
        2. Corpus: unbuilt (L8). An open_question rival reaches it and is recorded with corpus "corpus_unmeasured".
        3. Teacher: an open_question rival with an Answer is settled_by_teacher with that answer; without one it is
           pending_teacher.
        The resolvers answer which reading is intended, not what a state's consumer does next. So a fence at a settled site is
        settled by the brief's authority (structure) whether or not its separating history has been run, and the rival states
        observed and unreached (whose consumers are the transition comparator and repair_prerequisite, per BUILD_SPEC) are
        settled by structure as well.
        A state admissible (a narrowing rival at a settled site, never folded into L), no_separator, bounded or out_of_scope
        is settled by no resolver and has NO Resolution: report.py reports it apart (out_of_scope is kept for the unit whose
        scope it is, L8). An Answer for a rival that is
        not an open_question is a ValueError, as is a second Answer for one rival.
    kappa(plan, states, resolutions) -> tuple[tuple[separators.Probe, int], ...]: for each probe of the plan's separations,
        the number of rivals whose Resolution is pending_teacher that the probe separates, as (probe, κ) pairs in plan
        enumeration order. Probes with κ 0 are omitted. A Resolution for a rival with no state is a ValueError. Pairs, not a
        dict: a probe whose input is a list is unhashable.

Standard library only.
"""

from dataclasses import dataclass

from uroboros import codes, obligations, separators
from uroboros.rival_state import RivalState

SOURCE = "resolvers"
STRUCTURAL_STATES = ("refuted_by_authority", "observed", "unreached", "equivalent")
CHOICES = ("chosen", "target", "other")
CORPUS_UNMEASURED = "corpus_unmeasured"
ANSWER_AUTHORITIES = tuple(a for a in obligations.AUTHORITIES if a not in ("brief", obligations.FRAME_DEFAULT))


@dataclass(frozen=True)
class Answer:
    rival_id: str
    choice: str
    authority: str

    def __post_init__(self):
        if self.choice not in CHOICES:
            raise ValueError(f"unknown choice: {self.choice}")
        if self.authority not in ANSWER_AUTHORITIES:
            raise ValueError(f"unknown authority: {self.authority}")


@dataclass(frozen=True)
class Resolution:
    rival_id: str
    code: str
    corpus: str
    answer: Answer | None

    def __post_init__(self):
        if not codes.is_code(SOURCE, self.code):
            raise ValueError(f"unknown resolution: {self.code}")


def resolve(states: tuple[RivalState, ...], answers: tuple[Answer, ...] = ()) -> tuple[Resolution, ...]:
    by_rival = _answers_by_rival(answers)
    _check_answers_name_open_questions(states, by_rival)
    out: list[Resolution] = []
    for state in states:
        if state.code in STRUCTURAL_STATES:
            out.append(Resolution(state.rival_id, "settled_by_structure", "", None))
        elif state.code == "open_question":
            out.append(_teacher(state.rival_id, by_rival.get(state.rival_id)))
    return tuple(out)


def _answers_by_rival(answers: tuple[Answer, ...]) -> dict[str, Answer]:
    by_rival: dict[str, Answer] = {}
    for answer in answers:
        if answer.rival_id in by_rival:
            raise ValueError(f"a second answer for {answer.rival_id}")
        by_rival[answer.rival_id] = answer
    return by_rival


def _check_answers_name_open_questions(states: tuple[RivalState, ...], by_rival: dict[str, Answer]) -> None:
    open_ids = {state.rival_id for state in states if state.code == "open_question"}
    for rival_id in by_rival:
        if rival_id not in open_ids:
            raise ValueError(f"an answer for {rival_id}, which is not an open question")


def _teacher(rival_id: str, answer: Answer | None) -> Resolution:
    if answer is None:
        return Resolution(rival_id, "pending_teacher", CORPUS_UNMEASURED, None)
    return Resolution(rival_id, "settled_by_teacher", CORPUS_UNMEASURED, answer)


def kappa(plan: separators.Plan, states: tuple[RivalState, ...],
          resolutions: tuple[Resolution, ...]) -> tuple[tuple[separators.Probe, int], ...]:
    known = {state.rival_id for state in states}
    pending: set[str] = set()
    for resolution in resolutions:
        if resolution.rival_id not in known:
            raise ValueError(f"a resolution for {resolution.rival_id}, which has no state")
        if resolution.code == "pending_teacher":
            pending.add(resolution.rival_id)
    order: list[separators.Probe] = []
    counts: list[int] = []
    for separation in plan.separations:
        if separation.rival_id not in pending:
            continue
        for probe in separation.probes:
            if probe not in order:
                order.append(probe)
                counts.append(0)
            counts[order.index(probe)] += 1
    return tuple(zip(order, counts))

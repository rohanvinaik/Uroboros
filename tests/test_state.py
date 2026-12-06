"""The assembled state and its pure helpers (uroboros/state.py). Small States are built by hand."""

import dataclasses
from typing import Any

from uroboros import state
from uroboros.brief import Brief, Declarations, Span
from uroboros.budget import Ceiling, Counters
from uroboros.form_controller import Verdict
from uroboros.model_client import Reply
from uroboros.obligations import Obligation, Provenance
from uroboros.partition import Partition
from uroboros.questions import Question
from uroboros.reader import ReaderResult
from uroboros.review import ReviewResult
from uroboros.scope import Scope, Unit
from uroboros.separators import Probe
from uroboros.state import Candidate, SpanReading, State
from uroboros.terms import Lit
from uroboros.transition import Attempt


def _brief(*spans: Span) -> Brief:
    return Brief("text", spans, Declarations("docs", ()))


def _ob(oid: str, status: str, span: tuple[int, int] | None, sign: str = "required") -> Obligation:
    authority = "brief" if status == "known" and span is not None else "person"
    return Obligation(oid, sign, Lit(True), Scope(Unit("function", ("docs", "f"))), status, Provenance(authority, span))


def _reader(span_id: str, code: str) -> SpanReading:
    reply = Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)
    return SpanReading(span_id, ReaderResult(span_id, code, (), reply), (), (), None)


def _question(kappa: int, name: str) -> Question:
    return Question(Probe(("docs", name), (), "expression", ()), kappa, "", "", (), (name,), ())


def _candidate(*verdict_codes: str) -> Candidate:
    verdicts = tuple(Verdict(("docs", f"f{i}"), "taste", code, (), (), "") for i, code in enumerate(verdict_codes))
    return Candidate("def f(): ...", "digest", (), Attempt("admitted", ()), (), (), verdicts, ())


def _state(**overrides) -> State:
    fields: dict[str, Any] = dict(
        brief=_brief(),
        readings=(),
        obligations=(),
        generated=(),
        plan=None,
        rival_states=(),
        resolutions=(),
        kappas=(),
        questions=(),
        answers=(),
        answered=(),
        answer_log=(),
        form_plan=None,
        incumbent=None,
        candidate=None,
        writer_reply=None,
        transition=None,
        excluded=(),
        residuals=(),
        unsupported=(),
        authored=(),
        measurements=(),
        counters=Counters(),
        ceiling=Ceiling(10, "flag"),
        repeated=False,
        admission=None,
        last_move=None,
        survivors=(),
        partition=Partition((), ()),
        repairs=(),
    )
    fields.update(overrides)
    return State(**fields)


def test_state_has_no_defaults_so_every_field_is_set_by_the_caller():
    assert all(field.default is dataclasses.MISSING and field.default_factory is dataclasses.MISSING
               for field in dataclasses.fields(State))
    assert len(dataclasses.fields(State)) == 30


def test_state_is_frozen():
    value = _state()
    try:
        value.repeated = True  # type: ignore[misc]
    except dataclasses.FrozenInstanceError:
        return
    raise AssertionError("State was mutable")


def test_confirmed_keeps_known_and_interpolated_and_drops_proposed():
    known = _ob("a", "known", (0, 5))
    interpolated = _ob("b", "interpolated", None)
    proposed = _ob("c", "proposed", (6, 9))
    assert state.confirmed(_state(obligations=(known, interpolated, proposed))) == (known, interpolated)


def test_a_span_is_unconfirmed_until_a_confirmed_obligation_has_its_span():
    brief = _brief(Span("s1", 0, 5, "one."), Span("s2", 6, 9, "two."))
    assert state.unconfirmed_spans(_state(brief=brief)) == ("s1", "s2")
    confirmed_one = _state(brief=brief, obligations=(_ob("a", "known", (0, 5)),))
    assert state.unconfirmed_spans(confirmed_one) == ("s2",)


def test_a_proposed_obligation_does_not_confirm_its_span():
    brief = _brief(Span("s1", 0, 5, "one."))
    assert state.unconfirmed_spans(_state(brief=brief, obligations=(_ob("a", "proposed", (0, 5)),))) == ("s1",)


def _abstention(span_id: str, source: str, code: str) -> SpanReading:
    reading = _reader(span_id, "abstained")
    assert reading.reader is not None
    return dataclasses.replace(reading, abstention=ReviewResult(source, code, "why", reading.reader.reply))


def test_a_reader_abstention_the_reviewer_confirmed_takes_its_span_out_of_the_unconfirmed():
    brief = _brief(Span("s1", 0, 5, "one."), Span("s2", 6, 9, "two."))
    confirmed = _state(brief=brief, readings=(_abstention("s1", "reviewer", "confirmed"),))
    assert state.unconfirmed_spans(confirmed) == ("s2",)
    assert state.abstention_settled(confirmed.readings[0])


def test_a_reader_abstention_is_a_proposal_and_stays_unconfirmed_until_the_reviewer_confirms_it():
    brief = _brief(Span("s1", 0, 5, "one."), Span("s2", 6, 9, "two."))
    for reading in (_reader("s1", "abstained"), _abstention("s1", "reviewer", "dissent"),
                    _abstention("s1", "reviewer", "abstained"), _abstention("s1", "writer", "unavailable")):
        assert state.unconfirmed_spans(_state(brief=brief, readings=(reading,))) == ("s1", "s2")
        assert not state.abstention_settled(reading)


def test_a_confirmation_of_a_review_of_something_else_does_not_settle_an_abstention_that_was_not_made():
    brief = _brief(Span("s1", 0, 5, "one."))
    unread = _reader("s1", "proposed")
    assert unread.reader is not None
    proposed = dataclasses.replace(unread, abstention=ReviewResult("reviewer", "confirmed", "", unread.reader.reply))
    assert state.unconfirmed_spans(_state(brief=brief, readings=(proposed,))) == ("s1",)


def test_a_proposed_reading_is_still_unconfirmed():
    brief = _brief(Span("s1", 0, 5, "one."))
    assert state.unconfirmed_spans(_state(brief=brief, readings=(_reader("s1", "proposed"),))) == ("s1",)


def test_pending_questions_are_those_with_kappa_above_zero_highest_first_and_stable_on_ties():
    questions = (_question(0, "z"), _question(2, "a"), _question(5, "b"), _question(2, "c"))
    pending = state.pending_questions(_state(questions=questions))
    assert [q.rival_ids for q in pending] == [("b",), ("a",), ("c",)]


def test_no_questions_are_pending_when_every_kappa_is_zero():
    assert state.pending_questions(_state(questions=(_question(0, "z"),))) == ()


def test_constructive_regions_count_the_incumbent_verdicts_that_are_constructive():
    incumbent = _candidate("constructive", "silent", "constructive", "destructive")
    assert state.constructive_regions(_state(incumbent=incumbent)) == 2


def test_with_no_incumbent_there_are_no_constructive_regions():
    assert state.constructive_regions(_state()) == 0


def _rival_entry(target_id: str, rival_id: str):
    from uroboros.operators import Generated, Rival

    rival_ob = dataclasses.replace(_ob(target_id, "known", (0, 5)), id=rival_id)
    rival = Rival(rival_id, "hand", "test", target_id, "body", rival_ob, (), "by hand")
    return Generated("generated", "hand", target_id, rival, "by hand")


def _separation(rival_id: str, probes, directions, code: str = "separating"):
    from uroboros.separators import Separation

    direction = None if code != "separating" else ("fence" if "fence" in directions else "narrowing")
    return Separation(rival_id, code, direction, tuple(probes), (), (), (), "synthetic", tuple(directions))


def _incumbent(*observations) -> Candidate:
    from uroboros.observer import Observation

    built = [Observation(tid, "o1", code, (), "", "limit_set", ()) for tid, code in observations]
    return dataclasses.replace(_candidate(), observations=tuple(built))


def test_a_fence_rival_is_refuted_when_its_fencing_test_passed_on_the_incumbent():
    from uroboros import observer
    from uroboros.separators import Plan

    probe = Probe(("docs", "f"), (("n", 0),), "expression", ())
    plan = Plan((_separation("r1", (probe,), ("fence",)),), (probe,), 1, True)
    incumbent = _incumbent((observer.test_id(_ob("o1", "known", (0, 5)), probe), "passed"))
    value = _state(plan=plan, generated=(_rival_entry("o1", "r1"),), incumbent=incumbent, obligations=(_ob("o1", "known", (0, 5)),))
    assert state.refuted_on_incumbent(value) == frozenset({"r1"})
    failing = _state(plan=plan, generated=(_rival_entry("o1", "r1"),),
                     incumbent=_incumbent((observer.test_id(_ob("o1", "known", (0, 5)), probe), "contradicted")), obligations=(_ob("o1", "known", (0, 5)),))
    assert state.refuted_on_incumbent(failing) == frozenset()


def test_a_narrowing_rival_is_never_refuted_even_when_its_test_passed():
    from uroboros import observer
    from uroboros.separators import Plan

    probe = Probe(("docs", "f"), (("n", 0),), "expression", ())
    plan = Plan((_separation("r1", (probe,), ("narrowing",)),), (probe,), 1, True)
    value = _state(plan=plan, generated=(_rival_entry("o1", "r1"),),
                   incumbent=_incumbent((observer.test_id(_ob("o1", "known", (0, 5)), probe), "passed")),
                   obligations=(_ob("o1", "known", (0, 5)),))
    assert state.refuted_on_incumbent(value) == frozenset()


def test_without_an_incumbent_or_a_plan_nothing_is_refuted():
    assert state.refuted_on_incumbent(_state()) == frozenset()


def test_questions_with_equal_kappa_follow_the_order_of_kappas():
    a, c = _question(2, "a"), _question(2, "c")
    kappas = ((c.probe, 2), (a.probe, 2))
    pending = state.pending_questions(_state(questions=(a, c), kappas=kappas))
    assert [q.rival_ids for q in pending] == [("c",), ("a",)]

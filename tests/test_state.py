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
        confirmations=(),
        attributed=(),
    )
    fields.update(overrides)
    return State(**fields)


def test_state_has_no_defaults_so_every_field_is_set_by_the_caller():
    assert all(field.default is dataclasses.MISSING and field.default_factory is dataclasses.MISSING
               for field in dataclasses.fields(State))
    assert len(dataclasses.fields(State)) == 32
    assert dataclasses.fields(State)[-1].name == "attributed"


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


# 2C unit 20: the rung, the pending span and the unit due.

from uroboros import gse_code, restatement  # noqa: E402
from uroboros.brief import read_brief  # noqa: E402
from uroboros.clauses import ClausesResult  # noqa: E402
from uroboros.confirm import ConfirmResult  # noqa: E402
from uroboros.state import Confirmation, next_rung, pending_spans, reading_spans, unit_obligations, units_due  # noqa: E402
from uroboros.terms import Op, Role  # noqa: E402

M_BRIEF_TEXT = "f returns n. f never exceeds n."
M_DECLARATIONS = "def f(n: int) -> int: ...\ndef g(n: int) -> int: ...\n"
M_REPLY = Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)


def _mbrief() -> Brief:
    return read_brief(M_BRIEF_TEXT, "m", M_DECLARATIONS)


def _prose(oid: str, span: str, status: str = "proposed", unit: str = "f") -> Obligation:
    s = {s.id: s for s in _mbrief().spans}[span]
    body = Op("eq", (Role("result", "int"), Role("n", "int")))
    return Obligation(oid, "required", body, Scope(Unit("function", ("m", unit))), status, Provenance("brief", (s.start, s.end)))


def _code_reading(*obligations: Obligation, code: str = "read", rung: str = "reader", reread: bool = False, span: str = "s1") -> SpanReading:
    found = gse_code.Reading(code, tuple(obligations), (), (), (), {})
    return SpanReading(span, None, (), (), None, rung=rung, code_reading=found, reread=reread)


def _confirmation(unit: str, digest: str, code: str, spans: tuple[str, ...] = (), source: str = "confirmer") -> Confirmation:
    return Confirmation(unit, digest, ConfirmResult(source, code, "", None, None, None), spans)


def _digest(obligations: tuple, unit: str = "m.f") -> str:
    return restatement.restate(unit, obligations, _mbrief()).digest


def _both_read(**overrides) -> State:
    one, two = _prose("s1.1", "s1"), _prose("s2.1", "s2")
    fields: dict[str, Any] = dict(brief=_mbrief(), obligations=(one, two), readings=(_code_reading(one), _code_reading(two, span="s2")))
    fields.update(overrides)
    return _state(**fields)


def test_the_rungs_are_three_and_next_rung_never_lowers_one():
    assert state.RUNGS == ("reader", "clauses", "formula")
    assert [next_rung(rung) for rung in state.RUNGS] == ["clauses", "formula", "formula"]


def test_span_reading_built_as_before_gains_the_defaults():
    reading = _reader("s1", "proposed")
    assert (reading.rung, reading.code_reading, reading.clauses, reading.reread) == ("reader", None, None, False)


def test_a_confirmation_is_a_frozen_value_of_unit_digest_result_and_spans():
    value = _confirmation("m.f", "d", "confirmed", ("s1",))
    assert (value.unit, value.digest, value.result.code, value.spans) == ("m.f", "d", "confirmed", ("s1",))
    assert dataclasses.is_dataclass(value) and value.__dataclass_params__.frozen  # type: ignore[attr-defined]


def test_two_spans_neither_read_are_both_reading_spans_and_none_is_pending():
    current = _state(brief=_mbrief())
    assert reading_spans(current) == ("s1", "s2") and pending_spans(current) == () and units_due(current) == ()


def test_spans_read_at_rung_reader_with_a_proposed_obligation_are_pending_and_the_unit_is_due():
    current = _both_read()
    assert pending_spans(current) == ("s1", "s2") and reading_spans(current) == ()
    assert units_due(current) == ("m.f",)
    assert unit_obligations(current, "m.f") == current.obligations


def test_a_unit_whose_confirmation_is_current_and_confirmed_or_abstained_is_not_due():
    one, two = _prose("s1.1", "s1"), _prose("s2.1", "s2")
    digest = _digest((one, two))
    for code in ("confirmed", "abstained"):
        assert units_due(_both_read(confirmations=(_confirmation("m.f", digest, code),))) == ()


def test_a_dissent_or_an_unattested_verdict_at_the_current_digest_leaves_the_unit_due():
    one, two = _prose("s1.1", "s1"), _prose("s2.1", "s2")
    digest = _digest((one, two))
    assert units_due(_both_read(confirmations=(_confirmation("m.f", digest, "unattested"),))) == ("m.f",)
    assert units_due(_both_read(confirmations=(_confirmation("m.f", digest, "bounded", source="example_check"),))) == ("m.f",)


def test_a_dissent_that_marked_a_span_reread_makes_it_a_reading_span_and_no_unit_is_due_while_it_waits():
    one, two = _prose("s1.1", "s1"), _prose("s2.1", "s2")
    digest = _digest((one, two))
    current = _both_read(readings=(_code_reading(one, reread=True, rung="clauses"), _code_reading(two, span="s2")),
                         confirmations=(_confirmation("m.f", digest, "addition", ("s1",)),))
    assert reading_spans(current) == ("s1",) and pending_spans(current) == ("s2",)
    assert units_due(current) == ()


def test_a_confirmation_at_a_digest_the_restatement_no_longer_has_leaves_the_unit_due_again():
    assert units_due(_both_read(confirmations=(_confirmation("m.f", "stale", "confirmed"),))) == ("m.f",)


def test_a_unit_whose_obligations_are_known_and_confirmed_is_not_due_and_its_spans_are_not_pending():
    one, two = _prose("s1.1", "s1", "known"), _prose("s2.1", "s2", "known")
    current = _both_read(obligations=(one, two), readings=(_code_reading(one), _code_reading(two, span="s2")))
    assert pending_spans(current) == () and reading_spans(current) == () and units_due(current) == ()


def test_a_unit_with_no_prose_obligation_is_not_due_and_its_spans_settled_by_abstention_are_not_reading_spans():
    settled = [dataclasses.replace(_code_reading(code="non_bearing", span=sid), abstention=ReviewResult("reviewer", "confirmed", "", M_REPLY))
               for sid in ("s1", "s2")]
    current = _state(brief=_mbrief(), readings=tuple(settled))
    assert units_due(current) == () and reading_spans(current) == () and pending_spans(current) == ()


def test_units_are_in_first_appearance_order_and_a_unit_is_its_own_digest():
    f1, g1 = _prose("s1.1", "s1"), _prose("s2.1", "s2", unit="g")
    current = _state(brief=_mbrief(), obligations=(f1, g1), readings=(_code_reading(f1), _code_reading(g1, span="s2")))
    assert units_due(current) == ("m.f", "m.g")
    only = (_confirmation("m.f", _digest((f1,)), "confirmed"),)
    assert units_due(dataclasses.replace(current, confirmations=only)) == ("m.g",)


def test_unit_obligations_are_the_prose_ones_by_their_span_never_an_example_or_an_answer_without_one():
    one = _prose("s1.1", "s1")
    example = Obligation("x1.1", "required", Op("eq", (Role("result", "int"), Lit(1))), Scope(Unit("function", ("m", "f"))), "known",
                         Provenance("brief", (100, 120)))
    answer = Obligation("p1.1", "required", Op("eq", (Role("result", "int"), Lit(2))), Scope(Unit("function", ("m", "f"))), "known",
                        Provenance("person", None))
    current = _state(brief=_mbrief(), obligations=(one, example, answer), readings=(_code_reading(one),))
    assert unit_obligations(current, "m.f") == (one,)


def test_a_formula_span_is_pending_only_when_some_admitted_entry_was_confirmed_by_the_per_span_reviewer():
    from uroboros.checker import Checked

    one = _prose("s1.1", "s1")
    admitted = Checked("admitted", one, "")
    for verdict, pending in (("confirmed", ("s1",)), ("dissent", ()), ("abstained", ())):
        reading = SpanReading("s1", ReaderResult("reader", "proposed", (), M_REPLY), (admitted,),
                              (ReviewResult("reviewer", verdict, "", M_REPLY),), None)
        current = _state(brief=_mbrief(), obligations=(one,), readings=(reading,))
        assert pending_spans(current) == pending


def test_a_unit_is_due_when_its_own_spans_are_settled_whatever_another_unit_s_span_is_doing():
    g1, f2 = _prose("s2.1", "s2", unit="g"), _prose("s1.1", "s1")
    waiting = _state(brief=_mbrief(), obligations=(f2, g1), readings=(_code_reading(f2), _code_reading(g1, span="s2", reread=True)))
    assert reading_spans(waiting) == ("s2",)
    assert units_due(waiting) == ("m.f",), "m.g's span holds an obligation and waits to be read; m.f's own span does not"


def test_a_unit_is_not_due_while_a_span_attributed_to_it_is_unread_or_refused_or_its_abstention_unconfirmed():
    """The lead's decision, 2026-12-06, after the acceptance: a unit is due only when every span attributed to it has a reading or a
    confirmed abstention; a span with no obligation is attributed to the unit gse_code.chosen_callable picks (State.attributed)."""
    f1 = _prose("s1.1", "s1")
    to_f, to_g = (("s1", "m.f"), ("s2", "m.f")), (("s1", "m.f"), ("s2", "m.g"))
    unread = _state(brief=_mbrief(), obligations=(f1,), readings=(_code_reading(f1),), attributed=to_f)  # s2 is unread
    assert reading_spans(unread) == ("s2",) and units_due(unread) == ()
    refused = _state(brief=_mbrief(), obligations=(f1,), readings=(_code_reading(f1), _code_reading(code="refused", span="s2")), attributed=to_f)
    assert reading_spans(refused) == ("s2",) and units_due(refused) == ()
    unjudged = _state(brief=_mbrief(), obligations=(f1,), readings=(_code_reading(f1), _code_reading(code="non_bearing", span="s2")),
                      attributed=to_f)
    assert units_due(unjudged) == ()
    judged = dataclasses.replace(_code_reading(code="non_bearing", span="s2"), abstention=ReviewResult("reviewer", "confirmed", "", M_REPLY))
    settled = _state(brief=_mbrief(), obligations=(f1,), readings=(_code_reading(f1), judged), attributed=to_f)
    assert reading_spans(settled) == () and units_due(settled) == ("m.f",)


def test_an_unread_span_attributed_to_another_unit_does_not_hold_this_one_back_and_one_attributed_to_none_holds_every_unit_back():
    f1 = _prose("s1.1", "s1")
    elsewhere = _state(brief=_mbrief(), obligations=(f1,), readings=(_code_reading(f1),), attributed=(("s1", "m.f"), ("s2", "m.g")))
    assert reading_spans(elsewhere) == ("s2",) and units_due(elsewhere) == ("m.f",)
    nowhere = _state(brief=_mbrief(), obligations=(f1,), readings=(_code_reading(f1),), attributed=(("s1", "m.f"), ("s2", None)))
    assert units_due(nowhere) == ()
    assert units_due(_state(brief=_mbrief(), obligations=(f1,), readings=(_code_reading(f1),))) == (), "no attribution: held back"

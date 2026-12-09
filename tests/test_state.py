"""The assembled state and its pure helpers (uroboros/state.py). Small States are built by hand."""

import dataclasses
from typing import Any

import pytest

import state_fixtures as f
from uroboros import state
from uroboros.brief import Brief, Declarations, Span
from uroboros.budget import Ceiling, Counters
from uroboros.form_controller import Verdict
from uroboros.model_client import Reply
from uroboros.obligations import Obligation, Provenance
from uroboros.partition import Partition
from uroboros.questions import Question
from uroboros.scope import Scope, Unit
from uroboros.separators import Probe
from uroboros.state import Candidate, SiteReading, State
from uroboros.terms import Lit
from uroboros.transition import Attempt


def _brief(*spans: Span) -> Brief:
    return Brief("text", spans, Declarations("docs", ()))


def _ob(oid: str, status: str, span: tuple[int, int] | None, sign: str = "required") -> Obligation:
    authority = "brief" if status == "known" and span is not None else "person"
    return Obligation(oid, sign, Lit(True), Scope(Unit("function", ("docs", "f"))), status, Provenance(authority, span))


def _question(kappa: int, name: str) -> Question:
    return Question(Probe(("docs", name), (), "expression", ()), kappa, "", "", (), (name,), ())


def _candidate(*verdict_codes: str) -> Candidate:
    verdicts = tuple(Verdict(("docs", f"f{i}"), "taste", code, (), (), "") for i, code in enumerate(verdict_codes))
    return Candidate("def f(): ...", "digest", (), Attempt("admitted", ()), (), (), verdicts, ())


def _state(**overrides) -> State:
    fields: dict[str, Any] = dict(
        brief=_brief(),
        sites=(),
        facts_digest="",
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
    assert len(dataclasses.fields(State)) == 33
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


# Phase 2L, unit 14: the sites, decided, undecided_spans, units_due and site_obligations.

from uroboros import reading_closure, restatement  # noqa: E402
from uroboros.brief import read_brief  # noqa: E402
from uroboros.confirm import ConfirmResult  # noqa: E402
from uroboros.reading_conflict import Conflict  # noqa: E402
from uroboros.reading_endings import Ending  # noqa: E402
from uroboros.reading_neighborhood import Neighborhood, Site  # noqa: E402
from uroboros.reading_types import Candidate as ReadingCandidate, Snapshot, candidate_key, candidate_size  # noqa: E402
from uroboros.state import Confirmation, decided, site_obligations, undecided_spans, units_due, unit_obligations  # noqa: E402
from uroboros.terms import Op, Role  # noqa: E402

M_BRIEF_TEXT = "f returns n. f never exceeds n."
M_DECLARATIONS = "def f(n: int) -> int: ...\ndef g(n: int) -> int: ...\n"


def _mbrief() -> Brief:
    return read_brief(M_BRIEF_TEXT, "m", M_DECLARATIONS)


def _prose(oid: str, span: str, status: str = "known", unit: str = "f") -> Obligation:
    s = {s.id: s for s in _mbrief().spans}[span]
    body = Op("eq", (Role("result", "int"), Role("n", "int")))
    return Obligation(oid, "required", body, Scope(Unit("function", ("m", unit))), status, Provenance("brief", (s.start, s.end)))


def _site_reading(span_id: str, code: str = "resolved", *, unit: str = "f", route: str | None = None, none: bool = False) -> SiteReading:
    return f.site_reading(span_id, code, unit=unit, route=route, none=none, module="m")


def _confirmation(unit: str, digest: str, code: str, spans: tuple[str, ...] = (), source: str = "confirmer") -> Confirmation:
    return Confirmation(unit, digest, ConfirmResult(source, code, "", None, None, None), spans)


def _resolved_state(**overrides) -> State:
    one, two = _site_reading("s1"), _site_reading("s2")
    fields: dict[str, Any] = dict(brief=_mbrief(), sites=(one, two), attributed=(("s1", "m.f"), ("s2", "m.f")))
    fields.update(overrides)
    current = _state(**fields)
    return dataclasses.replace(current, obligations=site_obligations(current)) if "obligations" not in overrides else current


def test_the_state_has_sites_and_a_facts_digest_and_no_readings_and_no_rungs():
    names = [field.name for field in dataclasses.fields(State)]
    assert names[:3] == ["brief", "sites", "facts_digest"] and "readings" not in names
    assert not hasattr(state, "RUNGS") and not hasattr(state, "next_rung") and not hasattr(state, "SpanReading")
    assert not [name for name in ("abstained", "abstention_settled", "pending_spans", "reading_spans", "unconfirmed_spans") if hasattr(state, name)]


def test_a_site_reading_is_a_frozen_value_of_its_seven_fields():
    names = [field.name for field in dataclasses.fields(SiteReading)]
    assert names == ["site", "neighborhood", "closed", "ending", "proposals", "doubts", "conflict"]
    assert SiteReading.__dataclass_params__.frozen  # type: ignore[attr-defined]


def test_site_obligations_are_the_resolved_ones_in_site_order_numbered_by_span_at_their_status():
    current = _resolved_state()
    found = site_obligations(current)
    assert [(ob.id, ob.status, ob.provenance.authority) for ob in found] == [("s1.1", "known", "brief"), ("s2.1", "known", "brief")]
    both = _state(brief=_mbrief(), sites=(_site_reading("s1"), _site_reading("s1"), _site_reading("s2", "ask")))
    assert [ob.id for ob in site_obligations(both)] == ["s1.1", "s1.2"]


def test_a_resolved_none_counts_as_decided_and_gives_no_obligation():
    current = _state(brief=_mbrief(), sites=(_site_reading("s1", none=True), _site_reading("s2")))
    assert [ob.id for ob in site_obligations(current)] == ["s2.1"] and undecided_spans(current) == ()


def test_a_span_with_one_ask_site_is_undecided_and_a_span_never_read_is_undecided():
    current = _state(brief=_mbrief(), sites=(_site_reading("s1"), _site_reading("s2", "ask")))
    assert not decided(current, "s2") and decided(current, "s1") and undecided_spans(current) == ("s2",)
    assert undecided_spans(_state(brief=_mbrief())) == ("s1", "s2")


@pytest.mark.parametrize("code, route, expected", [("certified_none", "collision", True), ("certified_none", "ask", True),
                                                  ("certified_none", "hand_back", False), ("abstain", None, False), ("silent", None, False),
                                                  ("proposed_only", None, False), ("bounded", None, False)])
def test_a_certified_nothing_routed_to_collision_or_ask_is_decided_and_every_other_ending_but_resolved_is_not(code, route, expected):
    current = _state(brief=_mbrief(), sites=(_site_reading("s1", code, route=route), _site_reading("s2")))
    assert decided(current, "s1") is expected


def test_a_unit_with_decided_spans_and_no_confirmation_is_due_and_one_at_its_digest_is_not():
    current = _resolved_state()
    assert units_due(current) == ("m.f",) and unit_obligations(current, "m.f") == current.obligations
    digest = restatement.restate("m.f", current.obligations, current.brief).digest
    for code in ("confirmed", "abstained", "addition", "unattested"):  # a Confirmation of any code holds: one call, never a loop
        assert units_due(dataclasses.replace(current, confirmations=(_confirmation("m.f", digest, code),))) == ()
    assert units_due(dataclasses.replace(current, confirmations=(_confirmation("m.f", "stale", "confirmed"),))) == ("m.f",)
    finding = _confirmation("m.f", digest, "not_decidable", source="example_check")
    assert units_due(dataclasses.replace(current, confirmations=(finding,))) == ("m.f",), "an example check's finding is not the audit"


def test_a_unit_is_not_due_while_a_span_attributed_to_it_is_undecided_or_one_attributed_to_none_is():
    asking = _resolved_state(sites=(_site_reading("s1"), _site_reading("s2", "ask")))
    assert units_due(asking) == ()
    elsewhere = _resolved_state(sites=(_site_reading("s1"), _site_reading("s2", "ask", unit="g")), attributed=(("s1", "m.f"), ("s2", "m.g")))
    assert units_due(elsewhere) == ("m.f",)
    nowhere = _resolved_state(sites=(_site_reading("s1"), _site_reading("s2", "ask")), attributed=(("s1", "m.f"), ("s2", None)))
    assert units_due(nowhere) == ()


def test_units_are_in_first_appearance_order_and_a_unit_is_its_own_digest():
    f1, g1 = _site_reading("s1"), _site_reading("s2", unit="g")
    current = _state(brief=_mbrief(), sites=(f1, g1), attributed=(("s1", "m.f"), ("s2", "m.g")))
    current = dataclasses.replace(current, obligations=site_obligations(current))
    assert units_due(current) == ("m.f", "m.g")
    only = (_confirmation("m.f", restatement.restate("m.f", unit_obligations(current, "m.f"), current.brief).digest, "confirmed"),)
    assert units_due(dataclasses.replace(current, confirmations=only)) == ("m.g",)


def test_unit_obligations_are_the_prose_ones_by_their_span_never_an_example_or_an_answer_without_one():
    one = _prose("s1.1", "s1")
    example = Obligation("x1.1", "required", Op("eq", (Role("result", "int"), Lit(1))), Scope(Unit("function", ("m", "f"))), "known",
                         Provenance("brief", (100, 120)))
    answer = Obligation("p1.1", "required", Op("eq", (Role("result", "int"), Lit(2))), Scope(Unit("function", ("m", "f"))), "known",
                        Provenance("person", None))
    current = _state(brief=_mbrief(), obligations=(one, example, answer))
    assert unit_obligations(current, "m.f") == (one,)


def test_a_confirmation_is_a_frozen_value_of_unit_digest_result_and_spans():
    value = _confirmation("m.f", "d", "confirmed", ("s1",))
    assert (value.unit, value.digest, value.result.code, value.spans) == ("m.f", "d", "confirmed", ("s1",))
    assert dataclasses.is_dataclass(value) and value.__dataclass_params__.frozen  # type: ignore[attr-defined]


def test_a_value_the_brief_s_sentence_gave_is_the_reading_of_a_span_with_no_site():
    from uroboros.abstract_value import AbstractValue, StateRole

    brief = _mbrief()
    span = brief.spans[0]
    value = AbstractValue("s1.state", ("m", "f"), (StateRole("items", "set", ("int",)),), "known", Provenance("brief", (span.start, span.end)))
    current = _state(brief=dataclasses.replace(brief, abstract=(value,)))
    assert decided(current, "s1") and not decided(current, "s2") and undecided_spans(current) == ("s2",)

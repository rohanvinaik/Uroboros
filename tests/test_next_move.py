"""Tests for uroboros/next_move.py: the controller's one next move (L7). Each case builds a small State by hand, with one
trigger, and checks the move; then the order, accepts, tests_for and matched_step."""

import dataclasses
from typing import Any

import pytest

from operator_fixtures import brief as docstore_brief
from operator_fixtures import history_obligation
from uroboros import observer, separators
from uroboros.admission import Admission
from uroboros.bank_budget import AuthoredBound
from uroboros.brief import Span, read_brief
from uroboros.budget import Ceiling, Counters
from uroboros.checker import Checked
from uroboros.evaluate import UNLISTED
from uroboros.detective_adapter import Residual, Standing
from uroboros.form_controller import Verdict
from uroboros.form_moves import Move as FormMove
from uroboros.op_repair import Repair
from uroboros.partition import Partition, Region
from uroboros.form_plan import FormPlan, Procedure
from uroboros.histories import Call, Expect, History
from uroboros.model_client import Reply
from uroboros import next_move as next_move_module
from uroboros.next_move import Move, Step, accepts, eligibility, matched_step, next_move
from uroboros.next_move import tests_for as enrolled
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.operators import Generated, Rival
from uroboros.python_compiler import Compiled, Slot, realization_key
from uroboros.questions import Question
from uroboros.reader import ReaderResult
from uroboros.review import ReviewResult
from uroboros.rival_state import RivalState
from uroboros.rivals import generate
from uroboros.scope import Scope, Unit
from uroboros.separators import Plan, Prediction, Probe, Separation
from uroboros.state import Candidate, SpanReading, State
from uroboros.terms import Lit, Op, Role
from uroboros.transition import Attempt, Transition
from uroboros.writer import WriterReply

DECLARATIONS = "def f(n: int) -> int: ...\ndef g(n: int) -> int: ...\n"
F_HEADER = "def f(n: int) -> int: ..."
G_HEADER = "def g(n: int) -> int: ..."
F_SLOT = Slot(("docs", "f"), F_HEADER)
G_SLOT = Slot(("docs", "g"), G_HEADER)
SOURCE_V1 = "def f(n: int) -> int:\n    return n\n\n\ndef g(n: int) -> int:\n    return n * 2\n"
SOURCE_V2 = "def f(n: int) -> int:\n    return n + 1\n\n\ndef g(n: int) -> int:\n    return n * 2\n"
SPAN = (0, 10)
PROBE = Probe(("docs", "f"), (("n", 0),), "expression", ())
REPLY = Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)


def brief():
    return dataclasses.replace(read_brief("f returns n. g doubles.", "docs", DECLARATIONS), spans=(Span("s1", 0, 10, "f returns n."),))


def eq(left, right):
    return Op("eq", (left, right))


def target(oid="o1", sign="required"):
    return Obligation(oid, sign, eq(Role("result", "int"), Role("n", "int")), Scope(Unit("function", ("docs", "f"))),
                      "known", Provenance("brief", SPAN))


def rival_entry(rival_id="r1", target_id="o1"):
    rival_ob = dataclasses.replace(target(), id=f"{target_id}~1",
                                   body=eq(Role("result", "int"), Op("add", (Role("n", "int"), Lit(1)))))
    rival = Rival(rival_id, "hand", "test", target_id, "body", rival_ob, (), "the result is n + 1")
    return Generated("generated", "hand", target_id, rival, "by hand")


def fence(rival_id="r1", target_allows=(0,), rival_allows=(1,)):
    return Separation(rival_id, "separating", "fence", (PROBE,), (Prediction(target_allows, (), "allows"),),
                      (Prediction(rival_allows, (), "allows"),), (), "", ("fence",))


def settled_plan():
    return Plan((fence(),), (PROBE,), 1, True)


def f_test_id():
    return observer.test_id(target(), PROBE)


def observation(code, value=0, tid=None):
    events = (observer.Event("call", "return", value, True),)
    return observer.Observation(tid or f_test_id(), "o1", code, events, "", "limit_set", ())


def candidate(source=SOURCE_V1, observations=(), moves=(), verdicts=(), compiled=(), compile_code="admitted", standings=()):
    return Candidate(source, "digest", compiled, Attempt(compile_code, ()), observations, standings, verdicts, moves)


def reading(span_id="s1", reader_code="proposed", source="reader", reviews=(), checked=()):
    return SpanReading(span_id, ReaderResult(source, reader_code, (), REPLY), checked, reviews, None)


def review(code, source="reviewer"):
    return ReviewResult(source, code, "", REPLY)


def form_plan():
    return FormPlan((Procedure(F_SLOT, "callable", "entangled", (), ()), Procedure(G_SLOT, "callable", "independent", (), ())), ())


def base(**overrides) -> State:
    """A brief with one span, confirmed by o1, one settled rival and its test; nothing built yet."""
    fields: dict[str, Any] = dict(
        brief=brief(), readings=(), obligations=(target(),), generated=(rival_entry(),), plan=settled_plan(),
        rival_states=(RivalState("r1", "refuted_by_authority", False, ""),), resolutions=(), kappas=(), questions=(),
        answers=(), answered=(), answer_log=(), form_plan=form_plan(), incumbent=None, candidate=None, writer_reply=None, transition=None,
        excluded=(), residuals=(), unsupported=(), authored=(), measurements=(), counters=Counters(),
        ceiling=Ceiling(100, "flag"), repeated=False, admission=None, last_move=None, survivors=(),
        partition=Partition((), ()),
        repairs=(),
        confirmations=(),
        attributed=(),
    )
    fields.update(overrides)
    return State(**fields)


def passing(**overrides) -> State:
    """The incumbent passes the one enrolled test and admission is admitted: deliver is eligible."""
    fields: dict[str, Any] = dict(incumbent=candidate(observations=(observation("passed"),)), admission=Admission("admitted", "d", ()))
    fields.update(overrides)
    return base(**fields)


def transition(step=None, changes=(), rungs=(None, None)):
    return Transition(tuple(changes), step, frozenset(), rungs)


def kinds(state: State) -> str:
    return next_move(state).kind


# The value.

def test_a_move_names_a_controller_code_and_its_warrant_names_tabled_codes():
    with pytest.raises(ValueError):
        Move("nonsense", (), None, (), (), (), (), (), (), None, None, ())
    with pytest.raises(ValueError):
        Move("read", (("checker", "not_a_code"),), None, (), (), (), (), (), (), None, None, ())


def test_a_move_may_carry_detectives_own_code_in_its_warrant():
    assert Move("ask", (("detective", "survivor"),), None, (), (), (), (), (), (), None, None, ()).kind == "ask"


# 1. remeasure.

def test_an_unavailable_observation_is_remeasure_with_its_test():
    move = next_move(base(candidate=candidate(observations=(observation("unavailable"),))))
    assert move.kind == "remeasure" and move.warrant == (("observer", "unavailable"),)
    assert [t.id for t in move.tests] == [f_test_id()]


def test_an_unavailable_writer_reply_is_remeasure():
    reply = WriterReply("unavailable", "", (), (), REPLY)
    assert next_move(base(writer_reply=reply)).warrant == (("writer", "unavailable"),)


def test_a_reader_or_a_reviewer_fault_with_source_writer_is_remeasure_naming_the_span():
    assert next_move(base(readings=(reading(reader_code="unavailable", source="writer"),))).spans == ("s1",)
    faulted = reading(reviews=(review("confirmed"), review("unavailable", source="writer")))
    assert next_move(base(readings=(faulted,))).kind == "remeasure"


# 2. read.

def unconfirmed(**overrides):
    return base(obligations=(), plan=None, generated=(), rival_states=(), **overrides)


def test_a_span_with_no_reader_result_is_read():
    move = next_move(unconfirmed())
    assert (move.kind, move.spans, move.warrant) == ("read", ("s1",), ())


def test_an_abstained_reader_a_dissent_and_a_checker_refusal_are_each_read():
    assert next_move(unconfirmed(readings=(reading(reader_code="abstained"),))).warrant == (("reader", "abstained"),)
    assert next_move(unconfirmed(readings=(reading(reviews=(review("dissent"),)),))).warrant == (("reviewer", "dissent"),)
    refused = reading(checked=(Checked("unlifted", None, "no witness"),))
    assert next_move(unconfirmed(readings=(refused,))).warrant == (("checker", "unlifted"),)


def test_a_reader_reply_incomplete_is_read_again_for_that_span():
    move = next_move(unconfirmed(readings=(reading(reader_code="reply_incomplete", source="writer"),)))
    assert (move.kind, move.spans, move.warrant) == ("read", ("s1",), (("writer", "reply_incomplete"),))
    spent = unconfirmed(readings=(reading(reader_code="reply_incomplete", source="writer"),), counters=Counters(reading=1))
    assert next_move(spent).kind == "ask"


def test_a_span_with_a_confirmed_obligation_is_not_read():
    assert kinds(base(readings=())) != "read"


def test_when_the_reading_budget_is_exhausted_the_spans_go_to_ask():
    move = next_move(unconfirmed(readings=(reading(reader_code="abstained"),), counters=Counters(reading=1)))
    assert move.kind == "ask" and move.spans == ("s1",) and move.warrant == (("reader", "abstained"),)


# 3. ask.

def test_an_inconsistent_solver_is_ask_naming_the_histories_and_the_spans():
    plan = Plan((), (), 0, True, ((PROBE, ("o1",)),))
    move = next_move(base(plan=plan, rival_states=()))
    assert move.kind == "ask" and move.warrant == (("solver", "inconsistent"),) and move.spans == ("s1",)
    assert "docs.f(n=0)" in move.residuals[0] and "o1" in move.residuals[0]


def test_a_detective_residual_is_ask_carrying_detectives_own_meaning():
    residual = Residual(("docs", "f"), PROBE, "0", "1")
    standing = Standing(("docs", "f"), 3, "survivors", (), (), "")
    move = next_move(base(residuals=(residual,), incumbent=candidate(standings=(standing,))))
    assert move.kind == "ask" and move.warrant == (("detective", "survivors"),) and "docs.f(n=0)" in move.residuals[0]


def abstained_reading(code=None, source="reviewer"):
    """A span whose reader abstained, and whose abstention the reviewer judged as code (None: not yet judged)."""
    made = reading(reader_code="abstained")
    return made if code is None else dataclasses.replace(made, abstention=review(code, source))


def test_an_abstention_the_reviewer_confirmed_settles_its_span_and_is_not_read_again():
    settled = unconfirmed(readings=(abstained_reading("confirmed"),))
    assert next_move_module._spans_needing_reading(settled) == {}
    assert next_move(settled).kind not in ("read", "ask")


def test_an_abstention_the_reviewer_dissented_from_is_read_again_as_a_dissent():
    move = next_move(unconfirmed(readings=(abstained_reading("dissent"),)))
    assert (move.kind, move.spans, move.warrant) == ("read", ("s1",), (("reviewer", "dissent"),))
    spent = next_move(unconfirmed(readings=(abstained_reading("dissent"),), counters=Counters(reading=1)))
    assert spent.kind == "ask" and spent.warrant == (("reviewer", "dissent"),)


def test_an_abstention_the_reviewer_could_not_check_is_read_again_as_an_abstained_reader():
    unchecked = unconfirmed(readings=(abstained_reading("unavailable", "writer"),))
    assert next_move_module._spans_needing_reading(unchecked) == {"s1": (("reader", "abstained"),)}
    assert next_move(unchecked).kind == "remeasure"


def test_a_reviewer_abstaining_on_an_abstention_is_ask_and_the_span_stays_unsettled():
    move = next_move(unconfirmed(readings=(abstained_reading("abstained"),)))
    assert (move.kind, move.warrant, move.spans) == ("ask", (("reviewer", "abstained"),), ("s1",))
    assert "abstention" in move.residuals[0]


def test_a_reviewer_abstention_is_ask():
    move = next_move(unconfirmed(readings=(reading(reviews=(review("abstained"),)),)))
    assert (move.kind, move.warrant, move.spans) == ("ask", (("reviewer", "abstained"),), ("s1",))


def test_a_pending_question_is_ask_with_the_highest_kappa_first():
    low = Question(Probe(("docs", "f"), (("n", 1),), "expression", ()), 1, "", "", (), ("a",), ())
    high = Question(Probe(("docs", "f"), (("n", 2),), "expression", ()), 3, "", "", (), ("b",), ())
    move = next_move(base(questions=(low, high)))
    assert move.kind == "ask" and move.question is high and move.warrant == (("resolvers", "pending_teacher"),)


# 4. construct.

def test_the_first_request_is_construct_with_one_slot_per_procedure_and_the_settled_tests():
    move = next_move(base())
    assert move.kind == "construct" and move.slots == (F_SLOT, G_SLOT)
    assert move.warrant == (("form_planner", "entangled"), ("form_planner", "independent"))
    assert [t.id for t in move.tests] == [f_test_id()] and move.context == ()


def test_without_a_form_plan_the_first_request_has_nothing_to_construct():
    assert next_move(base(form_plan=None)).kind == "hand_back"


# 5. reconstruct.

def test_a_compiler_refusal_reconstructs_exactly_the_refused_slot_and_carries_why():
    refused = Compiled("declaration", None, None, "declaration differs", ("docs", "f"))
    admitted = Compiled("admitted", "def g(n: int) -> int:\n    return n", "key", "", ("docs", "g"))
    reply = WriterReply("replied", "", ((("docs", "f"), "def f(n): ..."), (("docs", "g"), "def g(n): ...")), (), REPLY)
    move = next_move(base(candidate=candidate(compiled=(refused, admitted)), writer_reply=reply))
    assert move.kind == "reconstruct" and move.warrant == (("compiler", "declaration"),)
    assert move.slots == (F_SLOT,) and move.refusals == ((("docs", "f"), "declaration", "declaration differs"),)


def test_a_refused_slot_and_a_missing_one_are_both_reopened():
    refused = Compiled("declaration", None, None, "declaration differs", ("docs", "f"))
    reply = WriterReply("replied", "", ((("docs", "f"), "def f(n): ..."),), (("docs", "g"),), REPLY)
    move = next_move(base(candidate=candidate(compiled=(refused,)), writer_reply=reply))
    assert move.slots == (F_SLOT, G_SLOT) and move.warrant == (("compiler", "declaration"), ("writer", "replied"))


def test_after_reply_incomplete_only_the_first_open_slot_is_reopened():
    reply = WriterReply("reply_incomplete", "", (), (("docs", "f"), ("docs", "g")), REPLY)
    move = next_move(base(writer_reply=reply))
    assert move.kind == "reconstruct" and move.slots == (F_SLOT,) and move.warrant == (("writer", "reply_incomplete"),)


def test_a_reply_with_missing_slots_reopens_only_the_missing_ones():
    reply = WriterReply("replied", "", ((("docs", "f"), "def f(n): ..."),), (("docs", "g"),), REPLY)
    move = next_move(base(writer_reply=reply))
    assert move.kind == "reconstruct" and move.slots == (G_SLOT,)


def test_a_reconstruct_shows_every_excluded_realization_as_the_def_text_the_state_holds():
    key = realization_key(__import__("ast").parse(SOURCE_V1).body[0])
    reply = WriterReply("reply_incomplete", "", (), (("docs", "f"),), REPLY)
    move = next_move(base(writer_reply=reply, incumbent=candidate(), excluded=((key, "def f(n: int) -> int:\n    return n"), ("other-key", "def h():\n    return 0"))))
    assert move.exclusions == ("def f(n: int) -> int:\n    return n", "def h():\n    return 0")
    assert move.context == ("def g(n: int) -> int:\n    return n * 2",)


# 6. repair_prerequisite.

def test_a_prerequisite_failure_or_an_unreached_test_is_repair_prerequisite_for_the_owning_slot():
    for code in ("prerequisite_failed", "unreached"):
        move = next_move(base(candidate=candidate(observations=(observation(code),))))
        assert move.kind == "repair_prerequisite" and move.warrant == (("observer", code),) and move.slots == (F_SLOT,)


def test_a_history_prerequisite_failure_opens_the_callables_its_history_calls_in_call_order():
    history = history_obligation()
    tid = observer.test_id(history_obligation(), separators.Probe(("history", "h1"), (), "history", ("e0", "e1", "e2", "e3", "e4")))
    seen = observer.Observation(tid, "h1", "unreached", (), "", "limit_set", ())
    slots = tuple(Slot(("docs", "DocStore", name), f"def {name}(self) -> int: ...") for name in ("restore", "now", "capture"))
    plan = FormPlan(tuple(Procedure(slot, "callable", "independent", (), ()) for slot in slots), ())
    spans = (Span("s1", 0, 5, "x"),)
    move = next_move(base(obligations=(history,), generated=(), plan=None, rival_states=(), form_plan=plan,
                          brief=dataclasses.replace(docstore_brief(), spans=spans), candidate=candidate(observations=(seen,))))
    assert move.kind == "repair_prerequisite"
    assert [slot.path[-1] for slot in move.slots] == ["capture", "now", "restore"]


# 7. isolate.

def test_gained_and_lost_together_is_isolate_on_the_changed_slots():
    changes = (("o1", "gained"), ("o2", "lost"))
    move = next_move(base(incumbent=candidate(), candidate=candidate(SOURCE_V2), transition=transition("same_rung", changes)))
    assert move.kind == "isolate" and move.slots == (F_SLOT,)
    assert move.warrant == (("comparator", "gained"), ("comparator", "lost"))


# 8. repair.

def contradicted(value):
    return candidate(SOURCE_V1, observations=(observation("contradicted", value),))


def test_a_contradiction_that_matches_a_rival_is_repair_naming_the_rival_s_step_and_opening_its_owner():
    move = next_move(base(incumbent=contradicted(1)))
    step = move.step
    assert move.kind == "repair" and isinstance(step, Step) and move.warrant == (("observer", "contradicted"),)
    assert (step.operator, step.site, step.rival_id, step.description) == ("hand", "body", "r1", "the result is n + 1")
    assert "n + 1" in step.rival and "n + 1" not in step.target
    assert move.slots == (F_SLOT,) and move.context == ("def g(n: int) -> int:\n    return n * 2",)
    assert [t.id for t in move.tests] == [f_test_id()]


def test_a_contradiction_that_matches_no_rival_falls_back_to_op_point_so_a_repair_names_a_step():
    move = next_move(base(incumbent=contradicted(5)))
    assert move.kind == "repair" and move.step is not None
    assert (move.step.operator, move.step.site) == ("point_outcome", "point/n=0")


def test_the_unlisted_clause_is_not_read_so_a_value_no_list_holds_is_never_matched():
    plan = Plan((fence(rival_allows=(1, UNLISTED)),), (PROBE,), 1, True)
    state = base(plan=plan, incumbent=contradicted(5))
    assert matched_step(state, observation("contradicted", 5)) is None


def rejected(**overrides):
    """The incumbent (v1) failing at rung 2; the candidate (v2) rejected by the ladder."""
    fields: dict[str, Any] = dict(incumbent=contradicted(1), candidate=candidate(SOURCE_V2, observations=(observation("contradicted", 1),)),
                  transition=transition("rung_down", (), (3, 2)))
    fields.update(overrides)
    return base(**fields)


def test_a_rejected_candidate_that_is_unreached_is_repaired_with_its_realization_excluded_not_repaired_as_a_prerequisite():
    unreached = candidate(SOURCE_V2, observations=(observation("unreached", 1),))
    move = next_move(rejected(candidate=unreached, transition=transition("rung_down", (), (2, 1))))
    assert move.kind == "repair" and ("comparator", "rung_down") in move.warrant
    assert any("return n + 1" in text for text in move.exclusions)


def test_a_rejected_unreached_candidate_with_nothing_new_to_exclude_is_hand_back():
    unreached = candidate(SOURCE_V2, observations=(observation("unreached", 1),))
    key = realization_key(__import__("ast").parse(SOURCE_V2).body[0])
    move = next_move(rejected(candidate=unreached, transition=transition("rung_down", (), (2, 1)),
                              excluded=((key, SOURCE_V2.split("\n\n\n")[0].strip()),)))
    assert move.kind == "hand_back" and move.residuals[0].startswith("nothing new can be excluded")


def test_an_unrejected_unreached_candidate_is_still_a_prerequisite_repair():
    unreached = candidate(SOURCE_V2, observations=(observation("unreached", 1),))
    assert kinds(base(incumbent=candidate(SOURCE_V1, observations=(observation("unreached", 1),)), candidate=unreached,
                      transition=transition("same_rung", (), (1, 1)))) == "repair_prerequisite"


def test_a_repeated_reconstruct_is_a_different_move_hand_back_naming_the_repeat():
    refused = (Compiled("syntax", None, None, "bad", ("docs", "f")),)
    stuck = base(candidate=candidate(SOURCE_V1, compiled=refused, compile_code="syntax"), repeated=True)
    assert kinds(dataclasses.replace(stuck, repeated=False)) == "reconstruct"
    move = next_move(stuck)
    assert move.kind == "hand_back" and ("run_record", "repeated_request") in move.warrant
    assert move.residuals[0] == "repeated request with nothing new to exclude"


def test_a_repeated_first_request_is_hand_back_too():
    move = next_move(base(repeated=True))
    assert move.kind == "hand_back" and move.residuals[0] == "repeated request with nothing new to exclude"


def test_a_repeated_request_over_a_contradicted_incumbent_is_a_repair_excluding_the_candidate_s_realization():
    move = next_move(rejected(transition=None, repeated=True))
    assert move.kind == "repair" and any("return n + 1" in text for text in move.exclusions)


def test_a_repair_carries_the_kept_def_of_each_opened_slot_and_context_stays_the_rest():
    move = next_move(base(incumbent=contradicted(1)))
    assert move.current == ((("docs", "f"), "def f(n: int) -> int:\n    return n"),)
    assert move.context == ("def g(n: int) -> int:\n    return n * 2",)


def test_a_rejected_candidate_s_repair_carries_the_incumbent_s_def_not_the_candidate_s():
    move = next_move(rejected())
    assert move.current == ((("docs", "f"), "def f(n: int) -> int:\n    return n"),)


def test_the_first_request_has_no_current_text():
    assert next_move(base()).current == ()


def test_a_reconstruct_carries_the_kept_def_of_a_slot_the_incumbent_defines():
    reply = WriterReply("reply_incomplete", "", (), (("docs", "f"),), REPLY)
    move = next_move(base(writer_reply=reply, incumbent=candidate()))
    assert move.current == ((("docs", "f"), "def f(n: int) -> int:\n    return n"),)


def test_rung_down_keeps_the_incumbent_and_excludes_the_candidate_s_realization():
    move = next_move(rejected())
    assert move.kind == "repair" and ("comparator", "rung_down") in move.warrant
    assert any("return n + 1" in text for text in move.exclusions)
    assert move.context == ("def g(n: int) -> int:\n    return n * 2",)


def test_lost_without_gained_is_a_repair_with_the_realization_excluded_and_lost_with_gained_is_not():
    lost = transition("same_rung", (("o1", "lost"),), (2, 2))
    move = next_move(rejected(transition=lost))
    assert move.kind == "repair" and ("comparator", "lost") in move.warrant and move.exclusions
    both = transition("same_rung", (("o1", "lost"), ("o2", "gained")), (2, 2))
    assert kinds(rejected(transition=both)) == "isolate"


def test_a_repeated_request_forces_a_repair_with_the_previous_realization_excluded():
    move = next_move(rejected(transition=None, repeated=True))
    assert move.kind == "repair" and ("run_record", "repeated_request") in move.warrant
    assert any("return n + 1" in text for text in move.exclusions)


def test_nothing_new_to_exclude_is_hand_back():
    key = realization_key(__import__("ast").parse(SOURCE_V2).body[0])
    move = next_move(rejected(excluded=((key, SOURCE_V2.split("\n\n\n")[0].strip()),)))
    assert move.kind == "hand_back" and ("comparator", "rung_down") in move.warrant
    assert move.residuals[0].startswith("nothing new can be excluded")


def test_same_rung_after_a_repair_excludes_the_previous_realization_and_without_one_it_does_not():
    same = transition("same_rung", (("o1", "still_open"),), (2, 2))
    move = next_move(rejected(transition=same, last_move="repair"))
    assert move.kind == "repair" and ("comparator", "same_rung") in move.warrant
    assert any("return n + 1" in text for text in move.exclusions)
    plain = next_move(rejected(transition=same, last_move="construct"))
    assert plain.kind == "repair" and ("comparator", "same_rung") not in plain.warrant and not plain.exclusions


def test_same_rung_alone_is_not_a_trigger_because_the_state_holds_no_previous_move():
    # The consequence: a passing form move is same_rung at rung 3, and must stay a form_move, not a repair.
    move_ = FormMove(("docs", "f"), "rename", "writer_request", "gate", "detail")
    state = passing(incumbent=candidate(observations=(observation("passed"),), moves=(move_,)),
                    candidate=candidate(SOURCE_V2, observations=(observation("passed"),)),
                    transition=transition("same_rung", (("o1", "preserved"),), (3, 3)))
    assert kinds(state) == "form_move"


# 9. form_move.

def test_a_passing_incumbent_with_a_form_move_is_form_move_with_the_first_one():
    first = FormMove(("docs", "f"), "rename", "writer_request", "gate", "one")
    second = FormMove(("docs", "g"), "deduplicate", "writer_request", "gate", "two")
    move = next_move(passing(incumbent=candidate(observations=(observation("passed"),), moves=(first, second))))
    assert move.kind == "form_move" and move.form_move is first and move.slots == (F_SLOT,)
    assert move.warrant == (("form_controller", "constructive"),)


def test_an_exhausted_form_budget_delivers_with_the_move_as_a_named_residual():
    moves = (FormMove(("docs", "f"), "rename", "writer_request", "gate", "one"),)
    verdict = Verdict(("docs", "f"), "rename", "constructive", (), (), "")
    incumbent = candidate(observations=(observation("passed"),), moves=moves, verdicts=(verdict,))
    move = next_move(passing(incumbent=incumbent, counters=Counters(form=1)))
    assert move.kind == "deliver"
    assert any(text.startswith("form move not carried out") for text in move.residuals)


# 10. deliver.

def test_deliver_when_every_condition_holds_with_the_ambiguous_verdict_as_a_residual():
    verdict = Verdict(("docs", "f"), "rename", "ambiguous", (), (), "two banks disagree")
    incumbent = candidate(observations=(observation("passed"),), verdicts=(verdict,))
    move = next_move(passing(incumbent=incumbent))
    assert move.kind == "deliver" and move.warrant == (("admission", "admitted"),)
    assert move.residuals == ("form: rename at docs.f is ambiguous: two banks disagree",)


def test_deliver_is_not_the_move_when_any_one_condition_fails():
    unmeasured = AuthoredBound(("docs", "f"), "linear")
    question = Question(Probe(("docs", "f"), (("n", 9),), "expression", ()), 1, "", "", (), ("z",), ())
    cases = {
        "a test is unobserved": passing(incumbent=candidate()),
        "a test failed": passing(incumbent=candidate(observations=(observation("contradicted", 1),))),
        "a question is pending": passing(questions=(question,)),
        "an authored bound is unmeasured": passing(authored=(unmeasured,)),
        "an authored bound is exceeded": passing(authored=(unmeasured,), measurements=(("exceeds_bound", ""),)),
        "admission is absent": passing(admission=None),
        "admission is withheld": passing(admission=Admission("withheld", "d", ("changed bytes",))),
    }
    for name, state in cases.items():
        assert kinds(state) != "deliver", name
    met = passing(authored=(unmeasured,), measurements=(("within_bound", ""),))
    assert kinds(met) == "deliver"


# Authored bounds.

BOUND = AuthoredBound(("docs", "f"), "linear")


def test_an_unmeasured_authored_bound_is_remeasure_and_still_unmeasured_after_one_is_hand_back():
    move = next_move(passing(authored=(BOUND,)))
    assert move.kind == "remeasure" and move.warrant == (("budget_measurement", "unmeasured"),)
    assert "docs.f" in move.residuals[0] and "linear" in move.residuals[0]
    later = next_move(passing(authored=(BOUND,), measurements=(("unmeasured", "no count"),), last_move="remeasure"))
    assert later.kind == "hand_back" and "unmeasured after a remeasure" in later.residuals[0]
    assert kinds(passing(authored=(BOUND,), measurements=(("unmeasured", "no count"),), last_move="remeasure")) != "deliver"


def test_an_exceeded_authored_bound_is_a_repair_naming_the_bound_as_its_step():
    move = next_move(passing(authored=(BOUND,), measurements=(("exceeds_bound", "n^2"),)))
    assert move.kind == "repair" and move.warrant == (("budget_measurement", "exceeds_bound"),)
    step = move.step
    assert step is not None and (step.operator, step.site) == ("authored_bound", "docs.f")
    assert "linear" in step.target and "n^2" in step.rival
    assert move.slots == (F_SLOT,) and move.context == ("def g(n: int) -> int:\n    return n * 2",)


# 11. hand_back.

def test_an_admission_withheld_is_hand_back_with_the_reason():
    move = next_move(passing(admission=Admission("withheld", "d", ("the bytes changed",))))
    assert move.kind == "hand_back" and move.warrant == (("admission", "withheld"),)
    assert "admission withheld: the bytes changed" in move.residuals


def test_an_exhausted_construction_budget_is_named_when_nothing_else_is_eligible():
    move = next_move(base(incumbent=candidate(), counters=Counters(construction=1)))
    assert move.kind == "hand_back"
    assert "construction is exhausted: 1 consecutive non-progress attempts" in move.residuals


def test_an_exhausted_construction_budget_preempts_every_construction_phase_move():
    spent = Counters(construction=1)
    refused = Compiled("syntax", None, None, "x", ("docs", "f"))
    cases = {
        "reconstruct": base(candidate=candidate(compiled=(refused,)), counters=spent),
        "repair_prerequisite": base(candidate=candidate(observations=(observation("unreached"),)), counters=spent),
        "isolate": base(incumbent=candidate(), candidate=candidate(SOURCE_V2),
                        transition=transition("same_rung", (("o1", "gained"), ("o2", "lost")), (2, 2)), counters=spent),
        "repair": base(incumbent=contradicted(1), counters=spent),
    }
    for name, state in cases.items():
        move = next_move(state)
        assert move.kind == "hand_back", name
        assert "construction is exhausted: 1 consecutive non-progress attempts" in move.residuals, name
        assert next_move(dataclasses.replace(state, counters=Counters())).kind == name, name


def test_an_exhausted_construction_budget_does_not_preempt_read_ask_or_deliver():
    spent = Counters(construction=1)
    assert kinds(unconfirmed(counters=spent)) == "read"
    assert kinds(passing(counters=spent)) == "deliver"


def test_with_nothing_eligible_the_hand_back_says_so():
    move = next_move(base(incumbent=candidate(), plan=None))
    assert move.kind == "hand_back" and "an enrolled test has not passed on the incumbent" in move.residuals


# The order.

def test_two_triggers_at_once_the_earlier_wins():
    unavailable = candidate(observations=(observation("unavailable"),))
    assert kinds(unconfirmed(candidate=unavailable)) == "remeasure"
    question = Question(PROBE, 2, "", "", (), ("a",), ())
    assert kinds(unconfirmed(questions=(question,))) == "read"
    assert kinds(base(questions=(question,))) == "ask"
    assert kinds(base(residuals=(Residual(("docs", "f"), PROBE, "0", "1"),), questions=(question,))) == "ask"
    refused = Compiled("syntax", None, None, "x", ("docs", "f"))
    both = base(candidate=candidate(compiled=(refused,), observations=(observation("prerequisite_failed"),)))
    assert kinds(both) == "reconstruct"
    mixed = base(candidate=candidate(observations=(observation("prerequisite_failed"), observation("contradicted", 1))))
    assert kinds(mixed) == "repair_prerequisite"
    gained_and_contradicted = base(incumbent=contradicted(1), candidate=candidate(SOURCE_V2),
                                   transition=transition("same_rung", (("o1", "gained"), ("o2", "lost")), (2, 2)))
    assert kinds(gained_and_contradicted) == "isolate"


# accepts.

def test_accepts_rejects_a_lost_obligation_a_rung_down_and_a_same_rung_after_a_repair_and_nothing_else():
    assert not accepts(transition("rung_up", (("o1", "lost"), ("o2", "gained"))), None)
    assert not accepts(transition("rung_down", (("o1", "still_open"),)), None)
    assert not accepts(transition("same_rung", (("o1", "still_open"),)), "repair")
    assert accepts(transition("same_rung", (("o1", "still_open"),)), "construct")
    assert accepts(transition("same_rung", (("o1", "preserved"),)), None)
    assert accepts(transition("rung_up", (("o1", "gained"),)), "repair")
    assert accepts(transition(None, (("o1", "gained"),)), None)


# tests_for.

def test_tests_for_takes_the_fence_probes_of_settled_rivals_only_and_deduplicates():
    other = Probe(("docs", "f"), (("n", 7),), "expression", ())
    two = Separation("r1", "separating", "fence", (PROBE, other), (), (), (), "", ("fence", "narrowing"))
    open_rival = Separation("r2", "separating", "fence", (other,), (), (), (), "", ("fence",))
    again = dataclasses.replace(two, rival_id="r3")
    plan = Plan((two, open_rival, again), (PROBE,), 1, True)
    states = (RivalState("r1", "refuted_by_authority", False, ""), RivalState("r2", "open_question", True, ""),
              RivalState("r3", "observed", False, ""))
    generated = (rival_entry("r1"), rival_entry("r2"), rival_entry("r3"))
    tests = enrolled(base(plan=plan, rival_states=states, generated=generated))
    assert [t.id for t in tests] == [f_test_id()]
    assert tests[0].obligation.id == "o1" and tests[0].probe == PROBE


def test_tests_for_enrols_only_the_probes_of_the_plan_s_cover_where_a_rival_fences():
    other = Probe(("docs", "f"), (("n", 7),), "expression", ())
    both = Separation("r1", "separating", "fence", (PROBE, other), (), (), (), "", ("fence", "fence"))
    plan = Plan((both,), (PROBE,), 1, True)
    tests = enrolled(base(plan=plan, rival_states=(RivalState("r1", "refuted_by_authority", False, ""),),
                          generated=(rival_entry("r1"),)))
    assert [t.probe for t in tests] == [PROBE]


def test_the_witness_test_of_a_history_obligation_has_the_probe_the_planner_makes_first():
    history = history_obligation()
    brief_ = dataclasses.replace(docstore_brief(), spans=(Span("s1", 0, 5, "x"),))
    entries = [g for g in generate((history,), brief_) if g.operator == "substitute_role" and g.code == "generated"]
    planned = separators.plan((history,), tuple(entries[:1]), brief_, 5000)
    tests = enrolled(base(brief=brief_, obligations=(history,), generated=(), plan=None, rival_states=()))
    assert len(tests) == 1 and tests[0].probe == planned.separations[0].probes[0]
    assert tests[0].id == observer.test_id(history, planned.separations[0].probes[0])


def test_a_permitted_or_open_history_has_no_witness_test():
    history = dataclasses.replace(history_obligation(), sign="permitted")
    assert enrolled(base(obligations=(history,), generated=(), plan=None, rival_states=())) == ()


def example_brief():
    text = "f returns n.\n\n>>> f(3)\n3\n\n>>> f(-1)\nTraceback (most recent call last):\nValueError\n"
    return read_brief(text, "docs", DECLARATIONS)


def test_every_compiled_point_example_is_a_test_at_its_own_grounding_whether_or_not_it_separates_a_rival():
    """The lead's decision, 2026-12-06: each compiled example is enrolled as a test at its own grounding."""
    from uroboros import example_compiler
    brief_ = example_brief()
    compiled = example_compiler.compile_all(brief_)
    examples = tuple(c.obligation for c in compiled if c.obligation is not None)
    tests = enrolled(base(brief=brief_, obligations=examples, generated=(), plan=None, rival_states=()))
    assert [t.obligation.id for t in tests] == ["x1", "x2"]
    assert [t.probe for t in tests] == [Probe(("docs", "f"), (("n", 3),), "expression", ()),
                                        Probe(("docs", "f"), (("n", -1),), "expression", ())]
    assert [t.id for t in tests] == [observer.test_id(t.obligation, t.probe) for t in tests]


def test_a_point_example_that_a_rival_fences_at_the_same_probe_is_one_test():
    from uroboros import example_compiler
    brief_ = example_brief()
    x1 = example_compiler.compile_all(brief_)[0].obligation
    assert x1 is not None
    probe = Probe(("docs", "f"), (("n", 3),), "expression", ())
    sep = Separation("r1", "separating", "fence", (probe,), (), (), (), "", ("fence",))
    entry = rival_entry("r1", "x1")
    tests = enrolled(base(brief=brief_, obligations=(x1,), generated=(entry,), plan=Plan((sep,), (probe,), 1, True)))
    assert [t.id for t in tests] == [observer.test_id(x1, probe)]


def input_condition():
    return dataclasses.replace(target(), body=Op("ge", (Role("n", "int"), Lit(0))))


def test_an_input_condition_generates_no_test_whether_its_rival_is_settled_or_the_history_was_answered():
    """n >= 0 narrows the declared inputs, so it is no obligation on the code: neither a fence of a settled rival of it
    nor a question answered for it is a test (Rohan, 2026-12-05, "Agreed")."""
    condition = input_condition()
    assert enrolled(base(obligations=(condition,))) == ()
    asked = Probe(("docs", "f"), (("n", 7),), "expression", ())
    assert enrolled(base(obligations=(condition,), plan=None, rival_states=(), generated=(), answered=(("o1", asked),))) == ()
    other = dataclasses.replace(target(), id="o2")
    kept = enrolled(base(obligations=(condition, other), plan=None, rival_states=(), generated=(),
                         answered=(("o1", asked), ("o2", asked))))
    assert [t.obligation.id for t in kept] == ["o2"]


def two_sentence_brief():
    return dataclasses.replace(brief(), spans=(Span("s1", 0, 10, "f returns n."), Span("s2", 10, 20, "n is never negative.")))


def test_an_obligation_ruled_out_by_a_precondition_is_a_conflict_handed_back_with_the_brief_s_sentences():
    condition = dataclasses.replace(target("o2"), body=Op("ge", (Role("n", "int"), Lit(0))),
                                    provenance=Provenance("brief", (10, 20)))
    plan = dataclasses.replace(settled_plan(), ruled_out=(("o1", "o2"),))
    move = next_move(base(brief=two_sentence_brief(), obligations=(target(), condition), plan=plan))
    assert move.kind == "ask" and ("solver", "inconsistent") in move.warrant
    assert move.residuals == ('"f returns n." [o1] applies only where "n is never negative." [o2] says f is never called',)
    assert move.spans == ("s1", "s2")


def test_a_ruled_out_check_the_ceiling_cut_is_a_named_residual_not_silence():
    plan = dataclasses.replace(settled_plan(), ruled_out_undecided=("o1",))
    move = next_move(passing(plan=plan))
    assert move.kind == "deliver"
    assert ('not decided whether "f returns n." [o1] is ruled out: the probe enumeration was cut by the ceiling'
            in move.residuals)


def test_an_inexpressible_witness_is_a_named_residual_carried_by_deliver_and_hand_back():
    from uroboros.detective_adapter import Fate

    fates = (Fate(("docs", "f"), "m0", "BOUNDARY", None, "witness_inexpressible", "([1, 2],)"),
             Fate(("docs", "f"), "m1", "BOUNDARY", None, "no_witness", None))
    text = "survivor docs.f m0: Detective gave a witness the declarations cannot express"
    delivered = next_move(passing(survivors=fates))
    assert delivered.kind == "deliver" and text in delivered.residuals
    assert not any("m1" in residual for residual in delivered.residuals)
    handed = next_move(passing(survivors=fates, admission=Admission("withheld", "d", ("no",))))
    assert handed.kind == "hand_back" and text in handed.residuals


def conflict_probes(count, ids=("o1", "o2")):
    return tuple((Probe(("docs", "f"), (("n", n),), "expression", ()), ids) for n in range(count))


def test_the_conflict_hand_back_is_one_line_per_set_of_obligations_with_one_example_and_a_count():
    other = dataclasses.replace(target("o2"), provenance=Provenance("brief", (10, 20)))
    plan = dataclasses.replace(settled_plan(), empty_target=conflict_probes(20))
    move = next_move(base(brief=two_sentence_brief(), obligations=(target(), other), plan=plan))
    assert move.kind == "ask" and ("solver", "inconsistent") in move.warrant
    assert move.residuals == ('the brief conflicts: the obligations "f returns n." [o1], "n is never negative." [o2] '
                              "allow no outcome at docs.f(n=0) and 19 other inputs",)
    assert move.spans == ("s1", "s2")


def test_a_conflict_at_one_input_has_no_count_and_each_set_of_obligations_is_its_own_line():
    plan = dataclasses.replace(settled_plan(), empty_target=conflict_probes(1) + conflict_probes(2, ("o1",))[1:])
    move = next_move(base(plan=plan))
    assert len(move.residuals) == 2
    assert move.residuals[0].endswith("allow no outcome at docs.f(n=0)")
    assert move.residuals[1].endswith("allow no outcome at docs.f(n=1)")


# matched_step.

def kv_history():
    calls = (Call("e0", None, "KV", (), (), "store"), Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
             Call("e2", "store", "get", (Lit("k"),), (), "v"))
    return HistoryObligation("h1", "required", History(calls, (Expect("e2", "assert", term=eq(Role("v", "int"), Lit(1))),)),
                             (), (), Scope(Unit("function", ("docs", "f"))), "known", Provenance("brief", SPAN))


def kv_state():
    history = kv_history()
    calls = history.history.calls
    rival_history = History(calls, (Expect("e2", "assert", term=eq(Role("v", "int"), Lit(2))),))
    rival_ob = dataclasses.replace(history, id="h1~1", history=rival_history)
    rival = Rival("hr", "hand", "test", "h1", "e2", rival_ob, (), "the get returns 2")
    probe = Probe(("history", "h1"), (), "history", ("e0", "e1", "e2"))
    separation = Separation("hr", "separating", "fence", (probe,), (Prediction((), history.history.expects, "allows"),),
                            (Prediction((), rival_history.expects, "allows"),), (), "", ("fence",))
    state = base(obligations=(history,), generated=(Generated("generated", "hand", "h1", rival, ""),),
                 plan=Plan((separation,), (probe,), 1, True), rival_states=(RivalState("hr", "refuted_by_authority", False, ""),))
    return state, probe


def history_observation(probe, value):
    events = (observer.Event("e0", "return", None, False), observer.Event("e1", "return", None, True),
              observer.Event("e2", "return", value, True))
    return observer.Observation(observer.test_id(kv_history(), probe), "h1", "contradicted", events, "", "limit_set", ())


def test_a_history_observation_matches_the_rival_whose_expectations_hold_on_the_events():
    state, probe = kv_state()
    step = matched_step(state, history_observation(probe, 2))
    assert step is not None and (step.rival_id, step.description) == ("hr", "the get returns 2")
    assert matched_step(state, history_observation(probe, 3)) is None


def test_a_contradicted_history_is_repaired_in_the_callables_it_calls_never_handed_back_for_its_class_scope():
    state, probe = kv_state()
    slots = tuple(Slot(("docs", "KV", name), f"def {name}(self) -> int: ...") for name in ("get", "put"))
    plan = FormPlan(tuple(Procedure(slot, "callable", "independent", (), ()) for slot in slots), ())
    state = dataclasses.replace(state, form_plan=plan, incumbent=candidate(observations=(history_observation(probe, 2),)))
    move = next_move(state)
    assert move.kind == "repair" and move.step is not None and move.step.rival_id == "hr"
    assert [slot.path[-1] for slot in move.slots] == ["put", "get"]


def test_a_history_no_rival_matches_falls_back_to_the_point_rival_at_the_first_violated_expectation():
    state, probe = kv_state()
    seen = dataclasses.replace(history_observation(probe, 3), violated=(0,))
    slots = tuple(Slot(("docs", "KV", name), f"def {name}(self) -> int: ...") for name in ("get", "put"))
    plan = FormPlan(tuple(Procedure(slot, "callable", "independent", (), ()) for slot in slots), ())
    state = dataclasses.replace(state, form_plan=plan, incumbent=candidate(observations=(seen,)))
    assert matched_step(state, seen) is None
    move = next_move(state)
    assert move.step is not None and (move.step.operator, move.step.site) == ("point_outcome", "point/e2/0")
    unsaid = dataclasses.replace(seen, violated=())
    assert next_move(dataclasses.replace(state, incumbent=candidate(observations=(unsaid,)))).kind == "hand_back"


def test_an_observation_of_no_enrolled_test_matches_nothing():
    assert matched_step(base(), observation("contradicted", 1, tid="other@000")) is None


def test_tests_for_enrols_only_required_and_forbidden_targets():
    permitted = dataclasses.replace(target(), sign="permitted")
    assert enrolled(base(obligations=(permitted,))) == ()
    assert len(enrolled(base(obligations=(target(),)))) == 1


def test_an_obligation_void_for_unsupported_query_has_its_span_read_again():
    move = next_move(passing(unsupported=("o1",)))
    assert move.kind == "read" and move.spans == ("s1",) and ("solver", "unsupported_query") in move.warrant


def test_after_the_reading_budget_an_unsupported_obligation_is_a_named_residual_not_a_read():
    exhausted = passing(unsupported=("o1",), counters=Counters(0, 1, 0))
    move = next_move(exhausted)
    assert move.kind == "deliver" and "unsupported_query: o1" in move.residuals


def test_an_answered_question_s_history_is_a_test_of_the_chosen_obligation_at_the_question_s_probe():
    asked = Probe(("docs", "f"), (("n", 7),), "expression", ())
    tests = enrolled(base(plan=None, rival_states=(), generated=(), answered=(("o1", asked),)))
    assert [(t.obligation.id, t.probe) for t in tests] == [("o1", asked)]
    assert tests[0].id == observer.test_id(target(), asked)


def test_an_answer_enrols_nothing_for_an_obligation_that_constrains_nothing_or_is_not_confirmed():
    asked = Probe(("docs", "f"), (("n", 7),), "expression", ())
    permitted = dataclasses.replace(target(), sign="permitted")
    assert enrolled(base(obligations=(permitted,), plan=None, rival_states=(), generated=(), answered=(("o1", asked),))) == ()
    assert enrolled(base(obligations=(target(),), plan=None, rival_states=(), generated=(), answered=(("zz", asked),))) == ()


def class_plan():
    slots = (Slot(("docs", "Stack", "__init__"), "def __init__(self) -> None: ..."),
             Slot(("docs", "Stack", "push"), "def push(self, item: int) -> None: ..."),
             Slot(("docs", "Stack", "pop"), "def pop(self) -> int: ..."))
    return slots, FormPlan(tuple(Procedure(slot, "callable", "no_structure", (), ()) for slot in slots), ())


def test_narrowing_a_class_s_slots_never_opens_its_init_alone_but_with_the_first_method_of_its_class():
    slots, plan = class_plan()
    reply = WriterReply("reply_incomplete", "", (), tuple(slot.path for slot in slots), REPLY)
    move = next_move(base(form_plan=plan, writer_reply=reply))
    assert move.kind == "reconstruct" and [slot.path[-1] for slot in move.slots] == ["__init__", "push"]


def test_narrowing_to_a_method_or_a_function_opens_just_that_one():
    slots, plan = class_plan()
    reply = WriterReply("reply_incomplete", "", (), tuple(slot.path for slot in slots[1:]), REPLY)
    move = next_move(base(form_plan=plan, writer_reply=reply))
    assert [slot.path[-1] for slot in move.slots] == ["push"]


def test_a_reconstruct_after_a_compiler_refusal_never_opens_an_init_alone_either():
    slots, plan = class_plan()
    refused = (Compiled("declaration", None, None, "wrong signature", slots[0].path),)
    move = next_move(base(form_plan=plan, candidate=candidate(SOURCE_V1, compiled=refused, compile_code="declaration")))
    assert move.kind == "reconstruct" and [slot.path[-1] for slot in move.slots] == ["__init__", "push"]
    both = (refused[0], Compiled("syntax", None, None, "bad", slots[2].path))
    again = next_move(base(form_plan=plan, candidate=candidate(SOURCE_V1, compiled=both, compile_code="declaration")))
    assert [slot.path[-1] for slot in again.slots] == ["__init__", "pop"]


# The eligibility trace: every rule of the fixed order, each with whether it holds on the state and why.

RULE_NAMES = ("remeasure", "repeat", "read", "ask", "construct", "construction_stop", "reconstruct", "rejection",
              "repair_prerequisite", "isolate", "repair", "form_move", "deliver", "hand_back")


def test_the_trace_names_every_rule_of_the_fixed_order_in_order():
    trace = eligibility(base())
    assert tuple(entry.rule for entry in trace) == RULE_NAMES
    assert all(isinstance(entry.eligible, bool) and isinstance(entry.reason, str) and entry.reason for entry in trace)


def test_the_first_eligible_rule_of_the_trace_is_the_rule_whose_move_next_move_returns():
    state = base(candidate=candidate(observations=(observation("unavailable"),)))
    trace = eligibility(state)
    first = next(entry for entry in trace if entry.eligible)
    assert first.rule == "remeasure" == next_move(state).kind
    assert "observer unavailable" in first.reason


def test_a_rule_whose_condition_does_not_hold_is_not_eligible_and_says_so():
    trace = {entry.rule: entry for entry in eligibility(passing())}
    assert trace["remeasure"].eligible is False and trace["remeasure"].reason.startswith("no instrument faulted")
    assert trace["deliver"].eligible is True and trace["hand_back"].eligible is False


def test_hand_back_is_eligible_only_when_no_rule_before_it_is():
    nothing = {entry.rule: entry.eligible for entry in eligibility(passing(admission=None))}
    assert nothing["hand_back"] is True and not any(eligible for rule, eligible in nothing.items() if rule != "hand_back")
    assert next_move(passing(admission=None)).kind == "hand_back"


def test_a_rule_after_the_first_eligible_is_still_judged_on_its_own():
    state = base(candidate=candidate(observations=(observation("unavailable"),)))
    trace = {entry.rule: entry for entry in eligibility(state)}
    assert trace["remeasure"].eligible and trace["construct"].eligible is False


def test_next_move_equals_the_first_eligible_rule_s_move_on_every_state_a_real_run_reads(monkeypatch, tmp_path):
    from test_episode import all_states

    states = all_states(monkeypatch, tmp_path)
    assert len(states) >= 12
    for current in states:
        considered = next_move_module.considered(current)
        assert tuple(name for name, _, _ in considered) == RULE_NAMES
        first = next(move for _, move, _ in considered if move is not None)
        assert first == next_move(current)
        trace = eligibility(current)
        assert [entry.eligible for entry in trace] == [move is not None for _, move, _ in considered]


GENERIC = ("does not hold",)


def test_every_ineligible_rule_of_every_real_state_names_the_fact_that_failed(monkeypatch, tmp_path):
    from test_episode import all_states

    seen = set()
    for current in all_states(monkeypatch, tmp_path):
        for entry in eligibility(current):
            assert entry.reason and not any(word in entry.reason for word in GENERIC), entry
            if not entry.eligible:
                assert len(entry.reason) > 10
                seen.add(entry.rule)
    assert {"remeasure", "repeat", "read", "ask", "construct", "reconstruct", "repair", "form_move", "deliver"} <= seen


def reasons(state: State) -> dict:
    return {entry.rule: entry.reason for entry in eligibility(state)}


def test_the_reasons_name_the_facts_each_rule_read():
    done = reasons(passing())
    assert "every span is confirmed" in done["read"] and "1 of 1 spans confirmed" in done["read"]
    assert "no question has kappa > 0" in done["ask"] and "no Detective residual" in done["ask"]
    assert done["construct"] == "an incumbent exists"
    assert "nothing calls for a repair" in done["repair"] and "no observation contradicted (1 observations)" in done["repair"]
    assert "construction budget is not exhausted" in done["construction_stop"] and "sigma remaining" in done["construction_stop"]
    assert "no candidate was compared" in done["rejection"]
    assert "there is no incumbent and rejected candidate" in done["isolate"]
    assert done["deliver"].startswith("deliver:")
    fresh = reasons(base())
    assert fresh["form_move"] == "there is no incumbent"
    assert "an enrolled test has not passed on the incumbent (there is no incumbent)" in fresh["deliver"]
    waiting = reasons(passing(admission=Admission("withheld", "d", ("two defs share a name",))))
    assert "admission withheld: two defs share a name" in waiting["deliver"]
    failing = reasons(passing(incumbent=candidate(observations=(observation("contradicted"),))))
    assert f"test {f_test_id()} has not passed on the incumbent (contradicted)" in failing["deliver"]


def test_an_exhausted_reading_budget_is_named_with_its_count():
    state = unconfirmed(counters=Counters(reading=3))
    assert "the reading budget is exhausted (3 non-progress re-reads" in reasons(state)["read"]


# Phase 2S, unit 6: a collision is asked with its repair question; DOF⁰ is never asked; a negative residual is named as one.

def _repair(witness=PROBE, group=("o1",)):
    return Repair(group, group[0], eq(Role("n", "int"), Lit(0)), eq(Role("result", "int"), Lit(1)), witness, 1, (), ())


def _collision_plan():
    return Plan((), (), 0, True, ((PROBE, ("o1",)),))


def test_a_collision_with_a_repair_is_ask_with_the_repair_question_and_no_hand_back():
    move = next_move(base(plan=_collision_plan(), rival_states=(), repairs=(_repair(),)))
    assert (move.kind, move.warrant, move.spans) == ("ask", (("partition", "collision"),), ("s1",))
    assert move.question is not None and move.question.probe == PROBE and move.question.rival_ids == ()
    assert move.question.calls == "docs.f(n=0)"
    assert 'A: the brief as written, "f returns n." [o1], allows no outcome for these calls' in questions_render(move.question)


def test_a_collision_with_no_repair_stays_the_conflict_ask_with_no_question():
    move = next_move(base(plan=_collision_plan(), rival_states=(), repairs=()))
    assert move.kind == "ask" and move.warrant == (("solver", "inconsistent"),)
    assert move.question is None and "docs.f(n=0)" in move.residuals[0]


def test_two_repairs_the_first_is_asked():
    first = _repair(PROBE)
    second = _repair(Probe(("docs", "f"), (("n", 1),), "expression", ()), ("o1",))
    move = next_move(base(plan=_collision_plan(), rival_states=(), repairs=(first, second)))
    assert move.question is not None and move.question.probe == first.witness


def test_a_repair_is_eligible_and_its_reason_names_partition_collision():
    rules = {entry.rule: entry for entry in eligibility(base(plan=_collision_plan(), rival_states=(), repairs=(_repair(),)))}
    assert rules["ask"].eligible and rules["ask"].reason == "ask: partition collision"


def test_a_partition_of_dof_zero_regions_and_no_pending_question_is_never_asked():
    dof_zero = Region(PROBE, "dof_zero", (0, 1), (0, 1), (), (), (), "no premise speaks of the result here")
    move = next_move(base(partition=Partition((dof_zero,), ())))
    assert move.kind != "ask"
    assert not {entry.rule: entry for entry in eligibility(base(partition=Partition((dof_zero,), ())))}["ask"].eligible


def test_a_negative_residual_is_named_as_a_perturbed_output_and_a_positive_one_is_unchanged():
    negative = Residual(("docs", "f"), PROBE, "0", "1", "negative")
    positive = Residual(("docs", "f"), PROBE, "0", "1")
    assert next_move(base(residuals=(negative,))).residuals == (
        "no obligation speaks at docs.f(n=0): the original gives 0, a perturbed output gives 1",)
    assert next_move(base(residuals=(positive,))).residuals == ("no obligation speaks at docs.f(n=0): the original gives 0, a mutant gives 1",)


def test_a_bounded_region_is_a_named_residual_of_a_hand_back_and_does_not_block_deliver():
    bounded = Region(PROBE, "bounded", (0,), (0, 1), (), ("o1",), (), "two premises name outcomes")
    state = base(partition=Partition((bounded,), ()), admission=Admission("withheld", "d", ()))
    hand_back = next_move_module._hand_back(state)
    assert "partition: bounded at docs.f(n=0) (two premises name outcomes)" in hand_back.residuals
    assert next_move(passing(partition=Partition((bounded,), ()))).kind == "deliver"


def test_a_negative_residual_is_asked_its_triage_question_and_a_positive_one_is_not():
    from uroboros import questions
    negative = Residual(("docs", "f"), PROBE, "0", "1", "negative")
    second = Residual(("docs", "f"), PROBE, "2", "3", "negative")
    move = next_move(base(residuals=(negative, second)))
    assert move.kind == "ask"
    assert move.question is not None and questions.render(move.question) == "docs.f(n=0)\nA: only 0\nB: 1 is also acceptable\nWhich do you want: A or B?"
    assert next_move(base(residuals=(Residual(("docs", "f"), PROBE, "0", "1"),))).question is None


def questions_render(question) -> str:
    from uroboros import questions
    return questions.render(question)



# 2C unit 20: the ladder's rung, the pending span and the unit due. Two spans of one brief, both about docs.f.

from uroboros import gse_code, restatement  # noqa: E402
from uroboros.clauses import ClausesResult  # noqa: E402
from uroboros.confirm import ConfirmResult, Dissent  # noqa: E402
from uroboros.confirm import Attested  # noqa: E402
from uroboros.restatement import Line  # noqa: E402
from uroboros.state import Confirmation, next_rung, pending_spans, reading_spans, units_due  # noqa: E402

TWO = read_brief("f returns n. f never exceeds n.", "docs", DECLARATIONS)


def prose(oid, span_id):
    span = {s.id: s for s in TWO.spans}[span_id]
    return Obligation(oid, "required", eq(Role("result", "int"), Role("n", "int")), Scope(Unit("function", ("docs", "f"))), "proposed",
                      Provenance("brief", (span.start, span.end)))


def code_reading(ob, span_id, *, rung="reader", reread=False):
    found = gse_code.Reading("read", (ob,), (), (), (), {})
    return SpanReading(span_id, None, (), (), None, rung=rung, code_reading=found, reread=reread)


def digest_of(*obs):
    return restatement.restate("docs.f", obs, TWO).digest


def verdict(unit, digest, code, spans=(), source="confirmer", dissent=None, attested=None, reason=""):
    return Confirmation(unit, digest, ConfirmResult(source, code, reason, dissent, attested, None), spans)


def two_read(**overrides):
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    fields = dict(brief=TWO, obligations=(one, two), readings=(code_reading(one, "s1"), code_reading(two, "s2")), plan=None, generated=(),
                  rival_states=())
    fields.update(overrides)
    return base(**fields)


def test_two_spans_neither_read_are_both_read():
    move = next_move(base(brief=TWO, obligations=(), plan=None, generated=(), rival_states=()))
    assert (move.kind, move.spans, move.units) == ("read", ("s1", "s2"), ())


def test_both_read_at_rung_reader_with_proposed_obligations_the_unit_is_due_and_read_is_the_move_with_both_spans():
    current = two_read()
    assert pending_spans(current) == ("s1", "s2") and reading_spans(current) == () and units_due(current) == ("docs.f",)
    move = next_move(current)
    assert (move.kind, move.units, move.spans) == ("read", ("docs.f",), ("s1", "s2"))


def test_a_confirmed_unit_at_the_current_digest_with_its_obligations_known_is_no_read():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    known = (dataclasses.replace(one, status="known"), dataclasses.replace(two, status="known"))
    current = two_read(obligations=known, confirmations=(verdict("docs.f", digest_of(*known), "confirmed"),))
    assert next_move(current).kind != "read"


def test_a_confirmation_of_a_class_marks_the_span_reread_and_the_move_reads_just_that_span_with_the_confirmer_s_code():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    current = two_read(readings=(code_reading(one, "s1", rung="clauses", reread=True), code_reading(two, "s2")),
                       confirmations=(verdict("docs.f", digest_of(one, two), "addition", ("s1",)),))
    assert reading_spans(current) == ("s1",)
    move = next_move(current)
    assert (move.kind, move.spans, move.units, move.warrant) == ("read", ("s1",), (), (("confirmer", "addition"),))


def test_an_unattested_verdict_at_the_current_digest_repeats_the_confirmation_with_its_code_in_the_warrant():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    move = next_move(two_read(confirmations=(verdict("docs.f", digest_of(one, two), "unattested"),)))
    assert (move.kind, move.units, move.warrant) == ("read", ("docs.f",), (("confirmer", "unattested"),))


def test_a_stale_confirmation_leaves_the_unit_due_again():
    move = next_move(two_read(confirmations=(verdict("docs.f", "stale", "confirmed"),)))
    assert (move.kind, move.units) == ("read", ("docs.f",))


def test_a_confirmer_that_abstained_is_ask_with_no_question_the_text_of_the_rule_and_its_warrant():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    move = next_move(two_read(confirmations=(verdict("docs.f", digest_of(one, two), "abstained"),)))
    assert (move.kind, move.question, move.warrant) == ("ask", None, (("confirmer", "abstained"),))
    assert move.residuals == ("the confirmer could not decide whether the reading of docs.f says what the brief says",)
    assert move.spans == ("s1", "s2")


def dissent_on(line_obligation, brief_quote="f returns n."):
    line = Line("L1", (line_obligation,), 0, 10)
    return ConfirmResult("confirmer", "contradiction", "why", Dissent("contradiction", brief_quote, "r", "why"),
                         Attested(("s1",), (), (line,)), None)


def test_a_dissent_the_reading_budget_ended_on_is_ask_carrying_the_acts_text_and_the_confirmer_s_code():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    result = dissent_on("s2.1", "f never exceeds n.")
    result = dataclasses.replace(result, attested=Attested(("s2",), (), result.attested.lines if result.attested else ()))
    done = Confirmation("docs.f", digest_of(one, two), result, ("s1", "s2"))
    current = two_read(readings=(code_reading(one, "s1", rung="clauses", reread=True), code_reading(two, "s2", rung="clauses", reread=True)),
                       confirmations=(done,), counters=Counters(reading=2))
    move = next_move(current)
    assert move.kind == "ask" and move.question is None and ("confirmer", "contradiction") in move.warrant
    assert any(text.startswith("the confirmer found a statement that contradicts the brief (s2.1)") for text in move.residuals), move.residuals


def test_an_unattested_verdict_after_the_reading_budget_is_ask_naming_the_unit():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    current = two_read(confirmations=(verdict("docs.f", digest_of(one, two), "unattested"),), counters=Counters(reading=2))
    move = next_move(current)
    assert move.kind == "ask" and move.warrant == (("confirmer", "unattested"),)
    assert move.residuals == ("unit docs.f: not confirmed within the reading budget",)


def test_an_example_check_left_undecided_is_an_ask_carrying_its_detail_after_the_reading_budget():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    left = verdict("docs.f", digest_of(one, two), "bounded", source="example_check", reason="the solver's bounded: the example at brief line 3 is not checked")
    move = next_move(two_read(confirmations=(left,), counters=Counters(reading=2)))
    assert move.kind == "ask" and move.warrant == (("example_check", "bounded"),)
    assert move.residuals == ("unit docs.f: the solver's bounded: the example at brief line 3 is not checked",)


def test_a_confirmer_that_faulted_as_the_writer_is_remeasure_naming_the_unit():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    faulted = verdict("docs.f", digest_of(one, two), "unavailable", source="writer")
    move = next_move(two_read(confirmations=(faulted,)))
    assert (move.kind, move.units, move.warrant) == ("remeasure", ("docs.f",), (("writer", "unavailable"),))


def test_a_clauses_call_the_writer_left_unavailable_is_remeasure_and_one_left_incomplete_is_read_again():
    one = prose("s1.1", "s1")
    refused = gse_code.Reading("refused", (), (), (), (), {})
    for code, kind, warrant in (("unavailable", "remeasure", (("writer", "unavailable"),)),
                                ("reply_incomplete", "read", (("code_reader", "refused"), ("writer", "reply_incomplete")))):
        stuck = SpanReading("s1", None, (), (), None, rung="clauses", code_reading=refused, clauses=ClausesResult("writer", code, (), REPLY))
        move = next_move(base(brief=TWO, obligations=(), plan=None, generated=(), rival_states=(), readings=(stuck,)))
        assert (move.kind, move.warrant) == (kind, warrant) and move.spans[0] == "s1"
    assert one.id == "s1.1"


def test_a_clauses_abstention_the_reviewer_dissented_from_is_read_again_one_rung_down_as_a_dissent():
    abstained = SpanReading("s1", None, (), (), None, rung="formula", reread=True, clauses=ClausesResult("clauses", "abstained", (), REPLY),
                            code_reading=gse_code.Reading("refused", (), (), (), (), {}), abstention=review("dissent"))
    move = next_move(base(brief=TWO, obligations=(), plan=None, generated=(), rival_states=(), readings=(abstained,)))
    assert (move.kind, move.spans, move.warrant) == ("read", ("s1", "s2"), (("reviewer", "dissent"),))


def test_the_warrant_of_a_move_names_only_codes_in_the_table_and_a_move_carries_its_units():
    assert Move("read", (("confirmer", "addition"), ("code_reader", "refused"), ("example_check", "contradicts_example")), None, (), (), (),
                (), (), (), None, None, (), (), ("docs.f",)).units == ("docs.f",)
    with pytest.raises(ValueError):
        Move("read", (("confirmer", "not_a_code"),), None, (), (), (), (), (), (), None, None, ())
    assert Move("ask", (), None, (), (), (), (), (), (), None, None, ()).units == ()


def test_next_rung_is_exported_for_the_run():
    assert next_rung("reader") == "clauses"


def test_a_span_marked_reread_is_read_again_though_a_confirmed_obligation_holds_its_span():
    one, two = prose("s1.1", "s1"), prose("s2.1", "s2")
    held = dataclasses.replace(two, status="known")
    current = two_read(obligations=(one, held), readings=(code_reading(one, "s1"), code_reading(held, "s2", rung="clauses", reread=True)))
    move = next_move(current)
    assert (move.kind, move.spans) == ("read", ("s2",))


# The lead's ruling of 2026-12-06 on unit 20: the old behaviours the literal read rule would have dropped are kept, each shown.

def formula_span(ob, span_id, reviews, *, reread=False):
    from uroboros.checker import Checked

    return SpanReading(span_id, ReaderResult("reader", "proposed", (), REPLY), (Checked("admitted", ob, ""),), reviews, None, reread=reread)


def test_a_span_whose_abstention_check_abstained_goes_to_ask_before_any_unit_is_confirmed():
    one = prose("s1.1", "s1")
    abstained = dataclasses.replace(SpanReading("s2", None, (), (), None, code_reading=gse_code.Reading("non_bearing", (), (), (), (), {})),
                                    abstention=review("abstained"))
    both = two_read(obligations=(one,), readings=(code_reading(one, "s1"), abstained))
    move = next_move(both)
    assert (move.kind, move.warrant) == ("ask", (("reviewer", "abstained"),)) and move.spans == ("s2",), \
        "an abstention the abstention check did not settle is an unsettled span: no unit is confirmed before it (2026-12-06, after the acceptance)"
    assert units_due(both) == ()


def test_a_span_of_a_known_obligation_void_for_unsupported_query_is_still_read_again():
    one = dataclasses.replace(prose("s1.1", "s1"), status="known")
    move = next_move(two_read(obligations=(one,), readings=(code_reading(one, "s1"),), unsupported=("s1.1",)))
    assert move.kind == "read" and move.spans[0] == "s1" and ("solver", "unsupported_query") in move.warrant


def test_a_formula_span_the_reviewer_dissented_from_is_read_again_once_marked_reread_and_a_confirmed_sibling_settles_it_otherwise():
    one = prose("s1.1", "s1")
    dissented = formula_span(one, "s1", (review("dissent"),), reread=True)
    move = next_move(two_read(obligations=(one,), readings=(dissented,)))
    assert move.kind == "read" and move.spans == ("s1", "s2") and move.warrant == (("reviewer", "dissent"),)
    mixed = formula_span(one, "s1", (review("confirmed"),))
    assert pending_spans(two_read(obligations=(one,), readings=(mixed,))) == ("s1",)


def test_a_formula_span_with_an_unconfirmed_reviewer_verdict_is_not_pending_and_its_unit_is_not_due():
    one = prose("s1.1", "s1")
    for verdict_code in ("abstained", "dissent"):
        held = two_read(obligations=(one,), readings=(formula_span(one, "s1", (review(verdict_code),)),))
        assert pending_spans(held) == () and units_due(held) == ()


# A probe of kind state (Phase 2M, unit 12): the enrolled test is the history the model predicts.

def test_tests_for_enrols_a_state_probe_as_a_derived_history_test_with_a_history_probe():
    import state_fixtures as f
    store = dataclasses.replace(f.store_brief(), spans=(Span("s1", 0, 10, "put stores."),))
    probe = Probe(f.STORE + ("put",), (("key", "a"), ("value", 1), ("values@before", {})), "state", ("e1",))
    rival_ob = dataclasses.replace(f.P, id="P~1", body=f.eq(f.AFTER, f.BEFORE))
    rival = Generated("generated", "hand", "P", Rival("r1", "hand", "test", "P", "body", rival_ob, (), "stores nothing"), "by hand")
    separation = Separation("r1", "separating", "fence", (probe,), (), (), (), "", ("fence",))
    state = base(brief=store, obligations=f.NAMED, generated=(rival,), plan=Plan((separation,), (probe,), 1, True),
                 rival_states=(RivalState("r1", "refuted_by_authority", False, ""),), ceiling=Ceiling(300, "flag"))
    (test,) = enrolled(state)
    assert test.probe.kind == "history" and test.probe.unit[0] == "history"
    assert isinstance(test.obligation, HistoryObligation) and test.obligation.id.startswith("state:m.Store.put:")
    assert [call.name for call in test.obligation.history.calls] == ["Store", "put", "get"]
    assert test.id == observer.test_id(test.obligation, test.probe)


# An effect stated with known authority that no test can check blocks deliver (Phase 2M, unit 16, rule 4; the lead's decision, 2026-12-08).

def _stash_state(known_status="known", observed=False):
    import state_fixtures as f
    from uroboros.abstract_value import AbstractValue, StateRole
    from uroboros.terms import AtEvent
    declarations = "class Stash:\n    def add(self, x: int) -> None: ...\n    def count(self) -> int: ...\n"
    stash = ("m", "Stash")
    value = AbstractValue("av", stash, (StateRole("items", "sequence", ("int",)), StateRole("log", "sequence", ("int",))), "known", f.SPAN)
    brief_ = dataclasses.replace(read_brief("A.", "m", declarations), abstract=(value,), spans=(Span("s1", 0, 10, "A."),))
    items_b, items_a, log_b, log_a = AtEvent("items", "before"), AtEvent("items", "after"), AtEvent("log", "before"), AtEvent("log", "after")
    x = Role("x", "int")
    effects = (f.ob("A1", stash, "add", f.eq(items_a, Op("append", (items_b, x)))), f.ob("L", stash, "add", f.eq(log_a, Op("append", (log_b, x)))))
    effects = tuple(dataclasses.replace(ob, status=known_status, provenance=Provenance("person", None)) if ob.id == "L" else ob for ob in effects)
    reads = (f.ob("K", stash, "count", f.eq(Role("result", "int"), Op("len", (items_b,)))),)
    if observed:
        reads += (f.ob("K2", stash, "count", f.eq(Role("result", "int"), Op("add", (Op("len", (log_b,)), Lit(0))))),)
    return passing(brief=brief_, obligations=effects + reads, generated=(), plan=Plan((), (), 0, True), rival_states=())


def test_an_effect_stated_with_known_authority_that_no_observer_reads_blocks_deliver_and_is_named():
    blockers = next_move_module._delivery_blockers(_stash_state())
    assert any("unobserved: add changes log" in blocker for blocker in blockers)


def test_an_effect_that_an_observer_reads_or_that_is_only_interpolated_blocks_nothing():
    assert not any("unobserved" in b for b in next_move_module._delivery_blockers(_stash_state(observed=True)))
    assert not any("unobserved" in b for b in next_move_module._delivery_blockers(_stash_state(known_status="interpolated")))


def test_the_slots_that_own_a_derived_state_test_are_the_methods_its_calls_name():
    import state_fixtures as f
    store = dataclasses.replace(f.store_brief(), spans=(Span("s1", 0, 10, "put stores."),))
    probe = Probe(f.STORE + ("put",), (("key", "a"), ("value", 1), ("values@before", {})), "state", ("e1",))
    rival_ob = dataclasses.replace(f.P, id="P~1", body=f.eq(f.AFTER, f.BEFORE))
    rival = Generated("generated", "hand", "P", Rival("r1", "hand", "test", "P", "body", rival_ob, (), "stores nothing"), "by hand")
    separation = Separation("r1", "separating", "fence", (probe,), (), (), (), "", ("fence",))
    current = base(brief=store, obligations=f.NAMED, generated=(rival,), plan=Plan((separation,), (probe,), 1, True),
                   rival_states=(RivalState("r1", "refuted_by_authority", False, ""),), ceiling=Ceiling(300, "flag"),
                   form_plan=FormPlan(tuple(Procedure(Slot(("m", "Store", name), f"def {name}(): ..."), "callable", "independent", (), ())
                                            for name in ("put", "get", "size")), ()))
    (test,) = enrolled(current)
    slots = next_move_module._owning_slots(current, (test.obligation.id,))
    assert {slot.path for slot in slots} >= {("m", "Store", "put"), ("m", "Store", "get")}

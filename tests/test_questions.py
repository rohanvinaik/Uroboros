"""Tests for uroboros/questions.py: a question's calls, observed values, readings (every reading, A then one letter per
distinct rival prediction), its letters, its render, and the answers the person's choice gives (L4, unit 4)."""

import dataclasses

import pytest

from operator_fixtures import brief as docstore_brief
from operator_fixtures import history_obligation, relation_term
from uroboros import detective_adapter, histories, op_repair, partition, questions, rival_state, rivals, resolvers, separators
from uroboros.brief import read_brief
from uroboros.obligations import Obligation, Provenance
from uroboros.proposal_expr import render_term
from uroboros.scope import Scope, Unit
from uroboros.evaluate import UNLISTED
from uroboros.histories import Expect
from uroboros.operators import Generated, Rival
from uroboros.rival_state import RivalState
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

INT = "int"
DOCSTORE_EVENTS = ("e0", "e1", "e2", "e3", "e4")
KV_DECLARATIONS = '''
class KV:
    def __init__(self) -> None: ...
    def get(self, key: str) -> int: ...

def size(n: int) -> int: ...
'''


def kv_brief():
    return read_brief("A key-value store.", "docs", KV_DECLARATIONS)


def prediction(allowed=(), expects=(), kind="allows"):
    return separators.Prediction(tuple(allowed), tuple(expects), kind)


def fn_probe(n, extra=()):
    return separators.Probe(("docs", "size"), (("n", n),) + tuple(extra), "expression", ())


def history_probe(events=DOCSTORE_EVENTS):
    return separators.Probe(("history", "h1"), (), "history", events)


def history_generated(rival_id, rival_ob):
    rival = Rival(rival_id, "hand", "test", rival_ob.id, "expect/0", rival_ob, (), "by hand")
    return Generated("generated", "hand", rival_ob.id, rival, "by hand")


def expression_question(rivals, witness=(("n", 3), ("result", 9))):
    """One expression question: rivals is (rival_id, target prediction, rival prediction) for each rival of the probe."""
    probe = fn_probe(3)
    seps = [separators.Separation(rid, "separating", "narrowing", (probe,), (target,), (rival,), (witness,), "")
            for rid, target, rival in rivals]
    return _ask(seps, probe, (), kv_brief(), ())


def _ask(seps, probe, generated, brief, obligations):
    plan = separators.Plan(tuple(seps), (), 0, True)
    states = tuple(RivalState(s.rival_id, "open_question", True, "") for s in seps)
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    return questions.questions(plan, kappas, resolutions, generated, brief, obligations)


# The calls.

def test_a_function_call_is_the_module_dot_name_with_the_probe_inputs():
    assert questions.calls_text(fn_probe(3), None, kv_brief()) == "docs.size(n=3)"


def test_a_method_call_names_its_receiver_in_a_comment_and_invents_no_constructor():
    probe = separators.Probe(("docs", "KV", "get"), (("key", "k"),), "expression", ())
    assert questions.calls_text(probe, None, kv_brief()) == "# obj: an instance of docs.KV\nobj.get(key='k')"


def test_a_history_probe_renders_its_sequence_with_the_params_replaced_and_each_line_naming_its_event():
    ob = history_obligation(assertion=Lit(True))
    text = questions.calls_text(history_probe(), ob.history.calls, docstore_brief())
    assert text.splitlines() == [
        "store = DocStore()  # e0",
        "expiry_e1 = store.capture('k')  # e1",
        "now_e2 = store.now()  # e2",
        "now_e3 = store.now()  # e3",
        "r = store.restore('k')  # e4",
    ]


def test_a_history_probe_with_no_sequence_is_a_value_error():
    with pytest.raises(ValueError):
        questions.calls_text(history_probe(), None, docstore_brief())


# The observed values of an expression question.

def test_an_expression_units_return_role_is_not_an_observed_call_result_but_another_witness_name_is():
    probe = fn_probe(3)
    sep = separators.Separation("a", "separating", "narrowing", (probe,), (), (), ((("n", 3), ("result", 7),
                                                                                  ("helper", 4)),), "")
    assert questions.observed_text(sep, 0, frozenset({"result"})) == "helper = 4"


def test_a_value_nothing_names_is_said_so_in_observed():
    sep = separators.Separation("a", "separating", "narrowing", (fn_probe(3),), (), (), ((("helper", UNLISTED),),), "")
    assert questions.observed_text(sep, 0) == "helper = a value the brief never names"


# The readings of an expression question, by prediction kind.

def test_a_single_rival_gives_the_readings_a_and_b_and_the_letter_b_for_it():
    [q] = expression_question([("a", prediction(allowed=(1, 2)), prediction(allowed=(5,)))])
    assert [(r.label, r.outcome) for r in q.readings] == [("A", "returns one of 1, 2"), ("B", "returns 5")]
    assert q.letters == (("B", ("a",)),)
    assert questions.render(q).endswith("Which do you want: A or B?")


def test_each_prediction_kind_reads_differently():
    outcomes = []
    for kind, allowed in [("allows", (1,)), ("allows_nothing", ()), ("no_return", ())]:
        [q] = expression_question([("a", prediction(allowed=allowed, kind=kind), prediction(allowed=(2,)))])
        outcomes.append(q.readings[0].outcome)
    assert outcomes == ["returns 1", "allows no outcome for these calls",
                        "returns nothing (the call declares no return value)"]


def test_an_allows_prediction_that_names_no_value_is_a_value_error():
    with pytest.raises(ValueError):
        expression_question([("a", prediction(allowed=()), prediction(allowed=(2,)))])


def test_every_distinct_rival_prediction_gets_its_own_letter_in_plan_order():
    rivals = [("a", prediction(allowed=(1,)), prediction(allowed=(2,))),
              ("b", prediction(allowed=(1,)), prediction(allowed=(3,))),
              ("c", prediction(allowed=(1,)), prediction(allowed=(4,)))]
    [q] = expression_question(rivals)
    assert [(r.label, r.outcome) for r in q.readings] == [
        ("A", "returns 1"), ("B", "returns 2"), ("C", "returns 3"), ("D", "returns 4")]
    assert q.letters == (("B", ("a",)), ("C", ("b",)), ("D", ("c",)))
    assert questions.render(q).endswith("Which do you want: A, B, C or D?")


def test_rivals_with_the_same_prediction_share_a_letter():
    same = prediction(allowed=(2,))
    rivals = [("a", prediction(allowed=(1,)), same), ("b", prediction(allowed=(1,)), same)]
    [q] = expression_question(rivals)
    assert q.letters == (("B", ("a", "b")),)
    assert q.rival_ids == ("a", "b")
    assert questions.render(q).endswith("Which do you want: A or B?")


def test_a_question_renders_its_calls_observed_values_and_readings():
    [q] = expression_question([("a", prediction(allowed=(1,)), prediction(allowed=(2,)))],
                              witness=(("n", 3), ("result", 9), ("helper", 4)))
    assert questions.render(q) == ("docs.size(n=3)\nIf the calls return:\nhelper = 4\nA: returns 1\nB: returns 2\n"
                                   "Which do you want: A or B?")


# The answers the person gives.

def test_picking_the_brief_gives_every_rival_the_target_choice():
    rivals = [("a", prediction(allowed=(1,)), prediction(allowed=(2,))),
              ("b", prediction(allowed=(1,)), prediction(allowed=(3,)))]
    [q] = expression_question(rivals)
    answers = questions.answers_for(q, "A", "person")
    assert [(a.rival_id, a.choice) for a in answers] == [("a", "target"), ("b", "target")]


def test_picking_a_rival_letter_chooses_its_rivals_and_marks_the_others_other():
    rivals = [("a", prediction(allowed=(1,)), prediction(allowed=(2,))),
              ("b", prediction(allowed=(1,)), prediction(allowed=(3,))),
              ("c", prediction(allowed=(1,)), prediction(allowed=(3,)))]
    [q] = expression_question(rivals)
    answers = questions.answers_for(q, "C", "person")
    assert [(a.rival_id, a.choice) for a in answers] == [("a", "other"), ("b", "chosen"), ("c", "chosen")]


def test_the_answers_settle_each_rival_as_settled_by_the_teacher_with_its_answer():
    rivals = [("a", prediction(allowed=(1,)), prediction(allowed=(2,))),
              ("b", prediction(allowed=(1,)), prediction(allowed=(3,)))]
    [q] = expression_question(rivals)
    states = tuple(RivalState(rid, "open_question", True, "") for rid in ("a", "b"))
    resolutions = resolvers.resolve(states, questions.answers_for(q, "B", "person"))
    assert [(r.rival_id, r.code) for r in resolutions] == [("a", "settled_by_teacher"), ("b", "settled_by_teacher")]


def test_a_letter_that_is_not_a_reading_of_the_question_is_a_value_error():
    [q] = expression_question([("a", prediction(allowed=(1,)), prediction(allowed=(2,)))])
    with pytest.raises(ValueError):
        questions.answers_for(q, "Z", "person")


# The history questions.

def relation_rival(term):
    return Expect("e4", "assert", term=term)


def docstore_target():
    return history_obligation(assertion=relation_term())


RIVAL_TERM = Op("eq", (Role("r", INT), Op("add", (Role("now_e3", INT),
                                                  Op("sub", (Role("now_e2", INT), Role("expiry_e1", INT)))))))
WITNESS = (("expiry_e1", 5), ("now_e2", 2), ("now_e3", 3), ("r", 99))


def with_rival(target, term, rival_id="h"):
    calls = target.history.calls
    rival_ob = dataclasses.replace(target, id=rival_id, history=histories.History(calls, (relation_rival(term),)))
    return rival_ob


def test_a_history_question_states_the_readings_by_their_equations_at_the_observed_values():
    target = docstore_target()
    rival = with_rival(target, RIVAL_TERM)
    [q] = _ask([separators.Separation("h", "separating", "narrowing", (history_probe(),),
                                      (prediction(expects=(relation_rival(relation_term()),)),),
                                      (prediction(expects=(relation_rival(RIVAL_TERM),)),), (WITNESS,), "")],
               history_probe(), (history_generated("h", rival),), docstore_brief(), (target,))
    assert [(r.label, r.outcome) for r in q.readings] == [("A", "r == 6"), ("B", "r == 0")]
    assert q.observed == "expiry_e1 = 5\nnow_e2 = 2\nnow_e3 = 3"
    assert q.letters == (("B", ("h",)),)
    assert q.calls.splitlines()[-1] == "r = store.restore('k')  # e4"
    assert questions.render(q).endswith("Which do you want: A or B?")


def test_a_history_question_with_two_distinct_rivals_gives_two_letters():
    target = docstore_target()
    rival_b = with_rival(target, RIVAL_TERM, "h1")
    rival_c = with_rival(target, Lit(True), "h2")
    seps = [separators.Separation(rid, "separating", "narrowing", (history_probe(),),
                                  (prediction(expects=(relation_rival(relation_term()),)),),
                                  (prediction(expects=(relation_rival(term),)),), (WITNESS,), "")
            for rid, term in (("h1", RIVAL_TERM), ("h2", Lit(True)))]
    generated = (history_generated("h1", rival_b), history_generated("h2", rival_c))
    [q] = _ask(seps, history_probe(), generated, docstore_brief(), (target,))
    assert [r.label for r in q.readings] == ["A", "B", "C"]
    assert [r.outcome for r in q.readings][1:] == ["r == 0", "states nothing about r"]
    assert q.letters == (("B", ("h1",)), ("C", ("h2",)))


def test_a_raise_on_one_reading_and_no_expectation_on_the_other_render_as_such():
    target = dataclasses.replace(docstore_target(), history=histories.History(
        docstore_target().history.calls, (Expect("e2", "raise", exception="KeyError"),)))
    rival = dataclasses.replace(target, id="h", history=histories.History(target.history.calls, ()))
    seps = [separators.Separation("h", "separating", "narrowing", (history_probe(),),
                                  (prediction(expects=(Expect("e2", "raise", exception="KeyError"),)),),
                                  (prediction(expects=()),), (WITNESS,), "")]
    [q] = _ask(seps, history_probe(), (history_generated("h", rival),), docstore_brief(), (target,))
    assert [r.outcome for r in q.readings] == ["raises KeyError at e2", "no expectation"]


def test_a_reordered_rival_on_its_own_sequence_asks_in_its_order_and_the_target_states_nothing_for_it():
    target = docstore_target()
    calls = target.history.calls
    reordered_calls = (calls[0], calls[1], calls[3], calls[2], calls[4])
    rival = dataclasses.replace(target, id="h", history=histories.History(reordered_calls, target.history.expects))
    probe = history_probe(events=("e0", "e1", "e3", "e2", "e4"))
    expects = (relation_rival(relation_term()),)
    sep = separators.Separation("h", "separating", "narrowing", (probe,), (prediction(expects=expects),),
                                (prediction(expects=expects),), (WITNESS,), "")
    [q] = _ask([sep], probe, (history_generated("h", rival),), docstore_brief(), (target,))
    assert q.calls.splitlines() == [
        "store = DocStore()  # e0",
        "expiry_e1 = store.capture('k')  # e1",
        "now_e3 = store.now()  # e3",
        "now_e2 = store.now()  # e2",
        "r = store.restore('k')  # e4",
    ]
    assert [r.outcome for r in q.readings] == ["states nothing for the calls in this order", "r == 6"]
    assert q.observed == "expiry_e1 = 5\nnow_e2 = 2\nnow_e3 = 3"


def test_a_reordered_rival_on_the_target_sequence_is_stated_as_nothing_on_it():
    target = docstore_target()
    calls = target.history.calls
    rival = dataclasses.replace(target, id="h", history=histories.History(
        (calls[0], calls[1], calls[3], calls[2], calls[4]), target.history.expects))
    expects = (relation_rival(relation_term()),)
    sep = separators.Separation("h", "separating", "narrowing", (history_probe(),), (prediction(expects=expects),),
                                (prediction(expects=expects),), (WITNESS,), "")
    [q] = _ask([sep], history_probe(), (history_generated("h", rival),), docstore_brief(), (target,))
    assert [r.outcome for r in q.readings] == ["r == 6", "states nothing for the calls in this order"]


def test_a_history_probe_whose_events_match_no_sequence_is_a_value_error():
    target = docstore_target()
    probe = history_probe(events=("e0", "e9"))
    sep = separators.Separation("h", "separating", "narrowing", (probe,), (prediction(),), (prediction(),), ((),), "")
    with pytest.raises(ValueError):
        _ask([sep], probe, (history_generated("h", with_rival(target, Lit(True))),), docstore_brief(), (target,))


def test_a_history_probe_without_its_history_obligation_is_a_value_error():
    seps = [separators.Separation("h", "separating", "narrowing", (history_probe(),), (prediction(),), (prediction(),),
                                  ((),), "")]
    with pytest.raises(ValueError):
        _ask(seps, history_probe(), (), docstore_brief(), ())


def test_a_probe_is_a_history_by_its_kind_and_not_by_its_unit_path():
    """An expression probe whose unit path begins with "history" is an expression question: the kind decides."""
    brief = read_brief("A history module.", "history", "def size(n: int) -> int: ...\n")
    probe = separators.Probe(("history", "size"), (("n", 3),), "expression", ())
    sep = separators.Separation("a", "separating", "narrowing", (probe,), (prediction(allowed=(1,)),),
                                (prediction(allowed=(2,)),), ((),), "")
    [q] = _ask([sep], probe, (), brief, ())
    assert q.calls == "history.size(n=3)"
    assert [r.outcome for r in q.readings] == ["returns 1", "returns 2"]


def test_a_kappa_that_disagrees_with_the_pending_rivals_is_a_value_error():
    probe = fn_probe(3)
    sep = separators.Separation("a", "separating", "narrowing", (probe,), (prediction(allowed=(1,)),),
                                (prediction(allowed=(2,)),), ((),), "")
    plan = separators.Plan((sep,), (), 0, True)
    with pytest.raises(ValueError):
        questions.questions(plan, ((probe, 2),), (), (), kv_brief(), ())


# Grouping by what the person sees, and closed readings.

def history_question_with(rival_terms, rival_ids=None):
    target = docstore_target()
    ids = rival_ids or [f"h{n}" for n in range(len(rival_terms))]
    seps, generated = [], []
    for rid, term in zip(ids, rival_terms):
        rival = with_rival(target, term, rid)
        generated.append(history_generated(rid, rival))
        seps.append(separators.Separation(rid, "separating", "narrowing", (history_probe(),),
                                          (prediction(expects=(relation_rival(relation_term()),)),),
                                          (prediction(expects=(relation_rival(term),)),), (WITNESS,), ""))
    [q] = _ask(seps, history_probe(), tuple(generated), docstore_brief(), (target,))
    return q


def test_rivals_whose_readings_render_the_same_share_a_letter_even_when_their_terms_differ():
    q = history_question_with([Lit(True), Op("eq", (Lit(1), Lit(1)))])
    assert [r.outcome for r in q.readings] == ["r == 6", "states nothing about r"]
    assert q.letters == (("B", ("h0", "h1")),)


def test_a_rival_that_renders_as_the_brief_reading_joins_no_letter_but_stays_a_rival():
    q = history_question_with([relation_term(), RIVAL_TERM])
    assert q.rival_ids == ("h0", "h1")
    assert q.letters == (("B", ("h1",)),)
    assert [r.label for r in q.readings] == ["A", "B"]


def test_a_closed_false_expectation_allows_no_outcome_for_these_calls():
    q = history_question_with([Op("eq", (Lit(0), Lit(1)))])
    assert q.readings[1].outcome == "allows no outcome for these calls"


def test_a_closed_undefined_expectation_is_rendered_as_its_term():
    term = Op("eq", (Op("getitem", (Lit((1,)), Lit(5))), Lit(1)))
    q = history_question_with([term])
    assert q.readings[1].outcome == "((1,)[5] == 1)"


def test_a_residual_is_a_question_with_the_candidate_s_outcome_as_a_and_the_mutant_s_as_b():
    from uroboros import detective_adapter
    from operator_fixtures import brief

    probe = separators.Probe(("docs", "size"), (("n", 7),), "expression", ())
    text = questions.render(questions.residual_question(detective_adapter.Residual(("docs", "size"), probe, "8", "9"), brief()))
    assert text == "docs.size(n=7)\nA: 8\nB: 9\nWhich do you want: A or B?"


# A call question: an input condition and its rival differ only in whether the function is ever called.

def call_question_run(rival_bodies):
    from uroboros import rival_state
    from uroboros.obligations import Obligation, Provenance
    from uroboros.scope import Scope, Unit

    brief = read_brief("pick takes a and b.", "docs", "def pick(a: int, b: int) -> int: ...\n")
    target = Obligation("c1", "required", Op("le", (Role("a", INT), Role("b", INT))), Scope(Unit("function", ("docs", "pick"))),
                        "known", __import__("uroboros.obligations", fromlist=["x"]).Provenance("brief", (0, 5)))
    generated = []
    for number, body in enumerate(rival_bodies, start=1):
        rival_ob = dataclasses.replace(target, id=f"c1~{number}", body=body)
        rival = Rival(f"hand:{number}", "hand", "t", "c1", "body", rival_ob, (), "by hand")
        generated.append(Generated("generated", "hand", "c1", rival, "by hand"))
    plan = separators.plan((target,), tuple(generated), brief, 5000)
    states = rival_state.states(plan, tuple(generated), (target,), Unit("function", ("docs", "pick")))
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    return questions.questions(plan, kappas, resolutions, tuple(generated), brief, (target,))


def test_a_call_question_asks_whether_the_function_is_ever_called_with_the_readings_in_brackets():
    asked = call_question_run([Op("lt", (Role("a", INT), Role("b", INT)))])
    assert len(asked) == 2  # a == b at (0, 0) and at (1, 1): each a question
    q = asked[0]
    assert questions.render(q) == ("Is docs.pick ever called with a=0, b=0?\nA: yes (a <= b)\nB: no (a < b)\n"
                                   "Which do you want: A or B?")
    assert q.observed == "" and q.rival_ids == ("hand:1",)


def test_the_call_question_answers_are_the_ordinary_answers():
    q = call_question_run([Op("lt", (Role("a", INT), Role("b", INT)))])[0]
    assert [(a.rival_id, a.choice) for a in questions.answers_for(q, "A", "person")] == [("hand:1", "target")]
    assert [(a.rival_id, a.choice) for a in questions.answers_for(q, "B", "operator")] == [("hand:1", "chosen")]


def test_a_probe_separated_by_a_call_rival_and_an_outcome_rival_gives_two_questions_the_call_first():
    probe = fn_probe(3)
    call = separators.Separation("c", "separating", "call_question", (probe,), (prediction(kind="allows"),),
                                 (prediction(kind="allows_nothing"),), ((),), "", ("call_question",))
    outcome = separators.Separation("o", "separating", "narrowing", (probe,), (prediction(allowed=(1,)),),
                                    (prediction(allowed=(2,)),), ((("n", 3), ("result", 9)),), "", ("narrowing",))
    from uroboros.obligations import Obligation, Provenance
    from uroboros.scope import Scope, Unit

    target = Obligation("t", "required", Op("ge", (Role("n", INT), Lit(0))), Scope(Unit("function", ("docs", "size"))), "known",
                        Provenance("brief", (0, 5)))
    rival_ob = dataclasses.replace(target, id="t~1", body=Op("gt", (Role("n", INT), Lit(0))))
    generated = (Generated("generated", "hand", "t", Rival("c", "hand", "t", "t", "body", rival_ob, (), "d"), "d"),)
    asked = _ask([outcome, call], probe, generated, kv_brief(), (target,))
    assert [q.rival_ids for q in asked] == [("c",), ("o",)]
    assert [q.kappa for q in asked] == [1, 1]
    assert questions.render(asked[0]).startswith("Is docs.size ever called with n=3?")
    assert questions.render(asked[1]).startswith("docs.size(n=3)")


def test_a_call_question_reading_shows_its_sign_when_it_is_not_required():
    from uroboros import rival_state
    from uroboros.obligations import Obligation, Provenance
    from uroboros.scope import Scope, Unit

    brief = read_brief("pick takes a and b.", "docs", "def pick(a: int, b: int) -> int: ...\n")
    unit = Unit("function", ("docs", "pick"))
    target = Obligation("c1", "required", Op("le", (Role("a", INT), Role("b", INT))), Scope(unit), "known", Provenance("brief", (0, 5)))
    rivals = [dataclasses.replace(target, id=f"c1~{n}", sign=sign) for n, sign in ((1, "forbidden"), (2, "permitted"))]
    generated = tuple(Generated("generated", "hand", "c1", Rival(f"r{n}", "hand", "t", "c1", "sign", ob, (), "d"), "d")
                      for n, ob in enumerate(rivals, start=1))
    plan = separators.plan((target,), generated, brief, 5000)
    states = rival_state.states(plan, generated, (target,), unit)
    resolutions = resolvers.resolve(states)
    asked = questions.questions(plan, resolvers.kappa(plan, states, resolutions), resolutions, generated, brief, (target,))
    text = "\n".join(questions.render(q) for q in asked)
    assert "B: no (not (a <= b))" in text
    assert "(a <= b may or may not hold)" in text
    first = next(q for q in asked if any(r.outcome.endswith("(not (a <= b))") for r in q.readings))
    assert len({r.outcome for r in first.readings}) == len(first.readings)  # no two letters render alike


# The collision's repair question and the triage question (Phase 2S, unit 5). The collision is unit 4's contract: a1
# requires result == n - 5 and a2 requires result >= 0, over the brief's two sentences.

REPAIR_TEXT = "A is n minus five.\nA is never negative."
REPAIR_DECLARATIONS = "def f(n: int) -> int: ...\n"


def _repair_obligation(oid, body, span, status="known", authority="brief"):
    return Obligation(oid, "required", body, Scope(Unit("function", ("m", "f"))), status, Provenance(authority, span))


def _repair_fixture(a2_in_brief: bool = True):
    brief = read_brief(REPAIR_TEXT, "m", REPAIR_DECLARATIONS)
    first, second = brief.spans[0], brief.spans[1]
    a2 = (
        _repair_obligation("a2", Op("ge", (Role("result", "int"), Lit(0))), (second.start, second.end))
        if a2_in_brief
        else _repair_obligation("a2", Op("ge", (Role("result", "int"), Lit(0))), None, "interpolated", "person")
    )
    obligations = (
        _repair_obligation("a1", Op("eq", (Role("result", "int"), Op("sub", (Role("n", "int"), Lit(5))))), (first.start, first.end)),
        a2,
    )
    generated = rivals.generate(obligations, brief)
    plan = separators.plan(obligations, generated, brief, 5000)
    states = rival_state.states(plan, generated, obligations, Unit("function", ("m", "f")))
    resolutions = resolvers.resolve(states)
    outcomes = separators.outcomes_at(obligations, generated, brief, 5000)
    split = partition.partition(outcomes, plan, resolutions)
    repairs = op_repair.repair_rivals(obligations, split.collisions, brief, 5000)
    assert len(repairs) == 1
    return brief, obligations, repairs[0]


def test_the_repair_question_renders_the_collision_as_the_table_of_readings():
    brief, obligations, repair = _repair_fixture()
    lines = questions.render(questions.repair_question(repair, brief, obligations)).split("\n")
    assert lines[0] == "m.f(n=0)"
    assert lines[1] == (
        'A: the brief as written, "A is n minus five." [a1], "A is never negative." [a2], allows no outcome for these calls'
    )
    assert lines[2].startswith('B: "A is n minus five." [a1] does not apply where ')
    assert lines[2].endswith("; any value the other sentences allow (the writer chooses)")
    assert lines[3].startswith('C: "A is n minus five." [a1] gives way to the nearest value the other sentences allow where ')
    assert lines[3].endswith("; returns 0")
    assert lines[4].startswith('D: "A is never negative." [a2] does not apply where ')
    assert lines[4].endswith("; returns -5")
    assert lines[5].startswith("E: ")
    assert lines[5].endswith(" always holds, so these calls are never made")
    assert lines[6] == "Which do you want: A, B, C, D or E?"
    assert len(lines) == 7


def test_the_repair_question_letters_rival_ids_and_kappa_follow_the_rivals_in_their_order():
    brief, obligations, repair = _repair_fixture()
    question = questions.repair_question(repair, brief, obligations)
    ids = [generated.rival.id for generated in repair.rivals if generated.rival is not None]
    assert question.letters == (("B", (ids[0],)), ("C", (ids[1],)), ("D", (ids[2],)), ("E", (ids[3],)))
    assert question.rival_ids == tuple(ids)
    assert question.kappa == repair.kappa
    assert question.observed == ""


def test_a_premise_with_no_span_is_shown_as_its_body_and_its_id_and_the_question_renders():
    brief, obligations, repair = _repair_fixture(a2_in_brief=False)
    text = questions.render(questions.repair_question(repair, brief, obligations))
    assert text.split("\n")[1] == (
        'A: the brief as written, "A is n minus five." [a1], (result >= 0) [a2], allows no outcome for these calls'
    )


def test_a_premise_with_an_applicability_is_shown_as_its_claim_and_one_without_as_its_body_or_its_negation():
    brief = read_brief(REPAIR_TEXT, "m", REPAIR_DECLARATIONS)
    scope = Scope(Unit("function", ("m", "f")))
    applies = Op("gt", (Role("n", "int"), Lit(3)))
    required = Obligation("a3", "required", Op("ge", (Role("result", "int"), Lit(0))), scope, "interpolated",
                          Provenance("person", None), applies)
    forbidden = Obligation("a4", "forbidden", Op("ge", (Role("result", "int"), Lit(0))), scope, "interpolated",
                           Provenance("person", None), applies)
    assert questions._premise_text(required, brief) == "((not (n > 3)) or (result >= 0)) [a3]"
    assert questions._premise_text(forbidden, brief) == "((not (n > 3)) or (not (result >= 0))) [a4]"
    plain_required = dataclasses.replace(required, applicability=Lit(True))
    plain_forbidden = dataclasses.replace(forbidden, applicability=Lit(True))
    assert questions._premise_text(plain_required, brief) == "(result >= 0) [a3]"
    assert questions._premise_text(plain_forbidden, brief) == "(not (result >= 0)) [a4]"


def test_a_repair_region_shows_no_true_implication_wrapper_and_an_implication_with_a_real_antecedent_is_kept():
    n_gt = Op("gt", (Role("n", "int"), Lit(3)))
    wrapped = Op("not", (Op("or", (Op("not", (Lit(True),)), n_gt)),))
    assert render_term(questions._person_term(wrapped)) == "(not (n > 3))"
    kept = Op("or", (Op("not", (n_gt,)), Op("ge", (Role("result", "int"), Lit(0)))))
    assert render_term(questions._person_term(kept)) == "((not (n > 3)) or (result >= 0))"


def test_the_triage_question_asks_only_the_original_or_the_mutant_is_also_acceptable():
    brief, _obligations, repair = _repair_fixture()
    residual = detective_adapter.Residual(("m", "f"), repair.witness, "15", "None")
    question = questions.triage_question(residual, brief)
    assert questions.render(question) == "m.f(n=0)\nA: only 15\nB: None is also acceptable\nWhich do you want: A or B?"
    assert question.letters == (("B", ()),)
    assert question.rival_ids == ()
    assert question.kappa == 1


def test_a_rival_question_over_a_required_obligation_with_no_applicability_shows_its_body_and_no_not_true_wrapper():
    from uroboros import rival_state
    from uroboros.obligations import Obligation, Provenance
    from uroboros.scope import Scope, Unit

    brief = read_brief("pick takes a and b.", "docs", "def pick(a: int, b: int) -> int: ...\n")
    unit = Unit("function", ("docs", "pick"))
    target = Obligation("c1", "required", Op("le", (Role("a", INT), Role("b", INT))), Scope(unit), "known", Provenance("brief", (0, 5)))
    rival_ob = dataclasses.replace(target, id="c1~1", sign="forbidden")
    generated = (Generated("generated", "hand", "c1", Rival("r1", "hand", "t", "c1", "sign", rival_ob, (), "d"), "d"),)
    plan = separators.plan((target,), generated, brief, 5000)
    states = rival_state.states(plan, generated, (target,), unit)
    resolutions = resolvers.resolve(states)
    asked = questions.questions(plan, resolvers.kappa(plan, states, resolutions), resolutions, generated, brief, (target,))
    text = "\n".join(questions.render(q) for q in asked)
    assert "(not True)" not in text
    assert "(a <= b)" in text


# 2C unit 0c: a raise is shown as "raises E", never by repr.

def test_a_reading_that_predicts_a_raise_says_raises_e_and_the_other_says_its_value():
    [q] = expression_question([("a", prediction(allowed=(Raised("ValueError"),)), prediction(allowed=(0,)))])
    assert [(r.label, r.outcome) for r in q.readings] == [("A", "returns raises ValueError"), ("B", "returns 0")]
    assert "Raised(" not in questions.render(q) and "exception=" not in questions.render(q)


def test_a_reading_that_allows_a_raise_among_others_names_each():
    [q] = expression_question([("a", prediction(allowed=(Raised("E"), 0, UNLISTED)), prediction(allowed=(5,)))])
    assert q.readings[0].outcome == "returns one of raises E, 0, a value the brief never names"


def test_an_observed_raise_is_shown_as_raises_e_in_the_calls_results():
    probe = fn_probe(3)
    separation = separators.Separation("a", "separating", "narrowing", (probe,), (prediction(allowed=(1,)),),
                                       (prediction(allowed=(2,)),), ((("n", 3), ("other", Raised("E"))),), "")
    assert questions.observed_text(separation, 0) == "other = raises E"


def test_a_claim_shown_to_the_person_says_raises_e_while_render_term_keeps_raises_parenthesised():
    brief = read_brief(REPAIR_TEXT, "m", REPAIR_DECLARATIONS)
    scope = Scope(Unit("function", ("m", "f")))
    body = Op("eq", (Role("result", "int"), Lit(Raised("ValueError"))))
    required = Obligation("a3", "required", body, scope, "interpolated", Provenance("person", None), Op("gt", (Role("n", "int"), Lit(3))))
    assert render_term(body) == "(result == raises(ValueError))"
    assert questions._premise_text(required, brief) == "((not (n > 3)) or (result == raises ValueError)) [a3]"
    plain = dataclasses.replace(required, applicability=Lit(True))
    assert questions._premise_text(plain, brief) == "(result == raises ValueError) [a3]"


def _premise_of(body):
    brief = read_brief(REPAIR_TEXT, "m", REPAIR_DECLARATIONS)
    scope = Scope(Unit("function", ("m", "f")))
    return questions._premise_text(Obligation("a3", "required", body, scope, "interpolated", Provenance("person", None)), brief)


def test_a_string_literal_that_reads_like_a_raise_is_left_unchanged():
    assert _premise_of(Op("eq", (Role("name", "str"), Lit("raises(X)")))) == "(name == 'raises(X)') [a3]"


def test_a_raise_inside_a_container_literal_reads_raises_e_and_never_by_repr():
    text = _premise_of(Op("in", (Role("result", "int"), Lit((Raised("E"), 5)))))
    assert text == "(result in (raises E, 5)) [a3]"
    assert render_term(Lit((Raised("E"), 5))) == "(raises(E), 5)"


# A region over a state probe (Phase 2M, unit 12): the derived history, and each reading's predicted outcome.

def _state_question(ceiling: int | None = 300):
    import state_fixtures as f
    brief = f.store_brief()
    rival_ob = dataclasses.replace(f.P, id="P~1", body=f.eq(f.AFTER, f.BEFORE))
    entry = Generated("generated", "hand", "P", Rival("hand:P:1", "hand", "t", "P", "body", rival_ob, (), "by hand"), "by hand")
    plan = separators.plan(f.NAMED, (entry,), brief, 300)
    states = (RivalState("hand:P:1", "open_question", True, ""),)
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    return questions.questions(plan, kappas, resolutions, (entry,), brief, f.NAMED, ceiling=ceiling), kappas


def test_a_question_over_an_open_state_region_shows_the_derived_history_and_each_readings_outcome():
    asked, _kappas = _state_question()
    question = asked[0]
    assert question.probe.kind == "state"
    assert "obj = Store()" in question.calls and "obj.put(" in question.calls and "obj.get(" in question.calls
    assert [r.label for r in question.readings] == ["A", "B"]
    assert "the values after the call is" in question.readings[0].outcome
    assert question.readings[0].outcome != question.readings[1].outcome


def test_a_question_over_a_state_probe_needs_the_ceiling():
    with pytest.raises(ValueError, match="ceiling"):
        _state_question(ceiling=None)


def test_a_state_probe_needs_the_calls_of_its_derived_history_to_be_shown():
    probe = separators.Probe(("m", "Store", "put"), (), "state", ("e1",))
    with pytest.raises(ValueError):
        questions.calls_text(probe, None, kv_brief())


# Peer questions (Phase 2L, unit 11).

def _plain_question():
    probe = separators.Probe(("m", "f"), (("n", 1),), "expression", ())
    return questions.Question(probe, 1, "m.f(n=1)", "", (questions.Reading("A", "returns 1"), questions.Reading("B", "returns 2")),
                              ("r1",), (("B", ("r1",)),))


def test_a_question_is_not_a_peer_question_by_default():
    q = _plain_question()
    assert q.peers is False and q.sentence == ""


def test_render_of_a_non_peer_question_is_unchanged():
    assert questions.render(_plain_question()) == "m.f(n=1)\nA: returns 1\nB: returns 2\nWhich do you want: A or B?"


def test_render_of_a_peer_question_has_a_first_line_that_names_no_brief_reading():
    q = dataclasses.replace(_plain_question(), peers=True, sentence="f returns n.")
    lines = questions.render(q).split("\n")
    assert lines[0] == 'The sentence "f returns n." can mean:'
    assert lines[1:] == ["m.f(n=1)", "A: returns 1", "B: returns 2", "Which do you want: A or B?"]
    assert "brief" not in questions.render(q)


def test_answers_for_a_peer_question_is_a_value_error():
    q = dataclasses.replace(_plain_question(), peers=True, sentence="s")
    with pytest.raises(ValueError):
        questions.answers_for(q, "A", "person")

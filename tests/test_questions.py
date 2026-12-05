"""Tests for uroboros/questions.py: the parts of a question (L4, unit 4). The calls are Python on the brief's declarations;
the observed values and the readings come from a separation's witness and predictions at a probe index."""

import dataclasses

import pytest

from operator_fixtures import brief as docstore_brief
from operator_fixtures import history_obligation, relation_term
from uroboros import histories, questions, resolvers, separators
from uroboros.operators import Generated, Rival
from uroboros.rival_state import RivalState
from uroboros.brief import read_brief
from uroboros.evaluate import UNLISTED
from uroboros.histories import Expect
from uroboros.terms import Lit, Op, Role

DECLARATIONS = '''
class KV:
    def __init__(self) -> None: ...
    def get(self, key: str) -> int: ...

def size(n: int) -> int: ...
'''
INT = "int"


def kv_brief():
    return read_brief("A key-value store.", "docs", DECLARATIONS)


def separation(probes, witnesses=(), target=(), rival=()):
    return separators.Separation("r1", "separating", "narrowing", tuple(probes), tuple(target), tuple(rival),
                                 tuple(witnesses), "")


def prediction(allowed=(), expects=(), kind="allows"):
    return separators.Prediction(tuple(allowed), tuple(expects), kind)


def test_a_function_call_is_the_module_dot_name_with_the_probe_inputs():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    assert questions.calls_text(probe, None, kv_brief()) == "docs.size(n=3)"


def test_a_method_call_names_its_receiver_in_a_comment_and_invents_no_constructor():
    probe = separators.Probe(("docs", "KV", "get"), (("key", "k"),), "expression", ())
    assert questions.calls_text(probe, None, kv_brief()) == "# obj: an instance of docs.KV\nobj.get(key='k')"


def test_a_history_calls_are_its_calls_with_the_params_replaced_and_no_expectations():
    ob = history_obligation(assertion=Op("eq", (Role("r", INT), Lit(4))))
    probe = separators.Probe(("history", "h1"), (), "history", ())
    text = questions.calls_text(probe, ob, docstore_brief())
    assert "expect" not in text and "assert" not in text
    assert text.splitlines()[0] == "store = DocStore()  # e0"
    assert text.splitlines()[-1] == "r = store.restore('k')  # e4"


def test_observed_values_are_the_result_roles_of_the_witness_and_not_the_inputs_or_event_keys():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    sep = separation([probe], witnesses=((("n", 3), ("result", 7), ("result@e1", 2)),))
    assert questions.observed_text(sep, 0) == "result = 7"


def test_an_observed_value_nothing_names_is_said_so():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    sep = separation([probe], witnesses=((("result", UNLISTED),),))
    assert questions.observed_text(sep, 0) == "result = a value the brief never names"


def test_no_witness_gives_no_observed_values():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    assert questions.observed_text(separation([probe], witnesses=()), 0) == ""


def test_an_expression_reading_lists_the_allowed_returns_or_says_one_or_none():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    sep = separation([probe], target=[prediction(allowed=(1, 2))], rival=[prediction(allowed=(5,))])
    a, b = questions.expression_readings(sep, 0)
    assert (a.label, a.outcome) == ("A", "returns one of 1, 2")
    assert (b.label, b.outcome) == ("B", "returns 5")


def test_an_expression_reading_that_allows_nothing_and_one_that_allows_an_unnamed_value():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    sep = separation([probe], target=[prediction(kind="allows_nothing")], rival=[prediction(allowed=(4, UNLISTED))])
    a, b = questions.expression_readings(sep, 0)
    assert a.outcome == "allows no outcome for these calls"
    assert b.outcome == "returns one of 4, a value the brief never names"


def test_a_history_reading_at_the_first_disagreeing_event_is_a_raise_or_no_expectation():
    ob = history_obligation(assertion=None)
    probe = separators.Probe(("history", "h1"), (), "history", ())
    expects_a = (Expect("e2", "raise", exception="KeyError"), Expect("e4", "assert", term=Lit(True)))
    sep = separation([probe], target=[prediction(expects=expects_a, kind="allows")],
                     rival=[prediction(expects=(), kind="allows")])
    a, b = questions.history_readings(sep, 0, ob)
    assert (a.outcome, b.outcome) == ("raises KeyError at e2", "no expectation")


def test_history_readings_evaluate_the_equation_at_the_observed_earlier_values():
    """r == now_e3 + (expiry_e1 - now_e2) against r == now_e3 + (now_e2 - expiry_e1); r is bound at e4, the event in
    question, so its value is not observed and not shown."""
    ob = history_obligation(assertion=relation_term())
    probe = separators.Probe(("history", "h1"), (), "history", ())
    rival_term = Op("eq", (Role("r", INT), Op("add", (Role("now_e3", INT),
                                                   Op("sub", (Role("now_e2", INT), Role("expiry_e1", INT)))))))
    sep = separation([probe], witnesses=((("expiry_e1", 5), ("now_e2", 2), ("now_e3", 3), ("r", 99)),),
                     target=[prediction(expects=(Expect("e4", "assert", term=relation_term()),), kind="allows")],
                     rival=[prediction(expects=(Expect("e4", "assert", term=rival_term),), kind="allows")])
    a, b = questions.history_readings(sep, 0, ob)
    assert (a.outcome, b.outcome) == ("r == 6", "r == 0")
    assert questions.history_observed(sep, 0, ob) == "expiry_e1 = 5\nnow_e2 = 2\nnow_e3 = 3"


def test_a_history_equation_with_no_observed_values_is_rendered_as_its_term():
    ob = history_obligation(assertion=relation_term())
    probe = separators.Probe(("history", "h1"), (), "history", ())
    sep = separation([probe], target=[prediction(expects=(Expect("e4", "assert", term=relation_term()),), kind="allows")],
                     rival=[prediction(expects=(), kind="allows")])
    a, _b = questions.history_readings(sep, 0, ob)
    assert a.outcome.startswith("(r == (now_e3 + (expiry_e1 - now_e2)))")


def test_render_gives_the_calls_then_the_observed_values_then_the_readings_and_the_one_question():
    question = questions.Question(
        probe=separators.Probe(("docs", "size"), (("n", 3),), "expression", ()),
        kappa=2,
        calls="docs.size(n=3)",
        observed="result = 7",
        readings=(questions.Reading("A", "returns 6"), questions.Reading("B", "returns 7")),
        rival_ids=("r1",),
    )
    assert questions.render(question) == (
        "docs.size(n=3)\nIf the calls return:\nresult = 7\nA: returns 6\nB: returns 7\nWhich do you want: A or B?"
    )


def test_render_without_observed_values_has_no_return_heading():
    question = questions.Question(separators.Probe(("docs", "size"), (), "expression", ()), 1, "docs.size()", "",
                                  (questions.Reading("A", "returns 1"), questions.Reading("B", "returns 2")), ("r1",))
    assert questions.render(question) == "docs.size()\nA: returns 1\nB: returns 2\nWhich do you want: A or B?"


# questions(): the ordering, the rival set and the readings, from a plan and its resolutions.

FN = ("docs", "size")


def fn_probe(n):
    return separators.Probe(FN, (("n", n),), "expression", ())


def pending_separation(rival_id, probes, first_allowed=(1,), second_allowed=(2,)):
    target = [prediction(allowed=first_allowed) for _ in probes]
    rival = [prediction(allowed=second_allowed) for _ in probes]
    return separators.Separation(rival_id, "separating", "narrowing", tuple(probes), tuple(target), tuple(rival),
                                 tuple(((("result", 9),)) for _ in probes), "")


def run(separations, open_ids, answers=()):
    plan = separators.Plan(tuple(separations), (), 0, True)
    states = tuple(RivalState(s.rival_id, "open_question", True, "") for s in separations if s.rival_id in open_ids)
    resolutions = resolvers.resolve(states, tuple(answers))
    kappas = resolvers.kappa(plan, states, resolutions)
    return questions.questions(plan, kappas, resolutions, (), kv_brief(), ()), plan


def test_questions_are_ordered_by_kappa_descending_and_ties_keep_the_enumeration_order():
    p1, p2, p3 = fn_probe(1), fn_probe(2), fn_probe(3)
    seps = [pending_separation("a", (p1, p2)), pending_separation("b", (p2, p3)), pending_separation("c", (p3,))]
    out, _plan = run(seps, {"a", "b", "c"})
    assert [q.probe for q in out] == [p2, p3, p1]
    assert [q.kappa for q in out] == [2, 2, 1]


def test_a_probe_with_kappa_zero_gets_no_question():
    p1 = fn_probe(1)
    out, _plan = run([pending_separation("a", (p1,))], set())
    assert out == ()


def test_rival_ids_are_the_pending_rivals_the_probe_separates_in_plan_order_and_the_readings_are_the_first():
    p1, p2 = fn_probe(1), fn_probe(2)
    first = pending_separation("a", (p2,), first_allowed=(5,), second_allowed=(6,))
    second = pending_separation("b", (p1, p2), first_allowed=(7,), second_allowed=(8,))
    out, _plan = run([first, second], {"a", "b"})
    two = next(q for q in out if q.probe == p2)
    assert two.rival_ids == ("a", "b")
    assert [(r.label, r.outcome) for r in two.readings] == [("A", "returns 5"), ("B", "returns 6")]


def test_an_answered_rival_is_not_a_rival_of_the_question():
    p1 = fn_probe(1)
    answer = resolvers.Answer("a", "target", "person")
    out, _plan = run([pending_separation("a", (p1,)), pending_separation("b", (p1,))], {"a", "b"}, [answer])
    assert out[0].rival_ids == ("b",)
    assert out[0].kappa == 1


def test_a_question_renders_its_calls_observed_values_and_readings():
    p1 = fn_probe(1)
    out, _plan = run([pending_separation("a", (p1,))], {"a"})
    assert questions.render(out[0]) == "docs.size(n=1)\nA: returns 1\nB: returns 2\nWhich do you want: A or B?"


def test_an_expression_units_return_role_is_not_an_observed_call_result():
    p1 = fn_probe(1)
    out, _plan = run([pending_separation("a", (p1,))], {"a"})
    assert out[0].observed == ""
    assert "If the calls return:" not in questions.render(out[0])


def test_a_history_units_call_result_is_observed_when_it_disagrees():
    probe = separators.Probe(("history", "h1"), (), "history", ())
    sep = separators.Separation("h", "separating", "narrowing", (probe,), (prediction(),), (prediction(),),
                                ((("now_e2", 7), ("r", 3)),), "")
    assert questions.observed_text(sep, 0, frozenset()) == "now_e2 = 7\nr = 3"


def test_a_history_question_uses_its_history_obligation_for_the_calls():
    ob = history_obligation(assertion=Lit(True))
    probe = separators.Probe(("history", "h1"), (), "history", ())
    sep = separators.Separation("h", "separating", "narrowing", (probe,),
                                (prediction(expects=(Expect("e4", "assert", term=Lit(True)),)),),
                                (prediction(expects=()),), ((),), "")
    plan = separators.Plan((sep,), (), 0, True)
    states = (RivalState("h", "open_question", True, ""),)
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    rival_ob = dataclasses.replace(ob, history=histories.History(ob.history.calls, ()))
    generated = (history_generated("h", rival_ob),)
    [question] = questions.questions(plan, kappas, resolutions, generated, docstore_brief(), (ob,))
    assert question.calls.splitlines()[0] == "store = DocStore()  # e0"
    assert question.observed == ""
    assert [r.outcome for r in question.readings] == ["True", "no expectation"]


def test_a_history_probe_with_no_history_obligation_is_a_value_error():
    probe = separators.Probe(("history", "h1"), (), "history", ())
    sep = separators.Separation("h", "separating", "narrowing", (probe,), (prediction(),), (prediction(),), ((),), "")
    plan = separators.Plan((sep,), (), 0, True)
    states = (RivalState("h", "open_question", True, ""),)
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    with pytest.raises(ValueError):
        questions.questions(plan, kappas, resolutions, (), docstore_brief(), ())


def test_a_probe_is_a_history_by_its_kind_and_not_by_its_unit_path():
    """An expression probe whose unit path begins with "history" is an expression question: the kind decides."""
    brief = read_brief("A history module.", "history", "def size(n: int) -> int: ...\n")
    probe = separators.Probe(("history", "size"), (("n", 3),), "expression", ())
    target = prediction(allowed=(1,))
    rival = prediction(allowed=(2,))
    sep = separators.Separation("a", "separating", "narrowing", (probe,), (target,), (rival,), ((),), "")
    plan = separators.Plan((sep,), (), 0, True)
    states = (RivalState("a", "open_question", True, ""),)
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    [question] = questions.questions(plan, kappas, resolutions, (), brief, ())
    assert question.calls == "history.size(n=3)"
    assert [r.outcome for r in question.readings] == ["returns 1", "returns 2"]


def test_a_no_return_prediction_says_the_call_declares_no_return_value():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    sep = separation([probe], target=[prediction(kind="no_return")], rival=[prediction(allowed=(2,))])
    a, _b = questions.expression_readings(sep, 0)
    assert a.outcome == "returns nothing (the call declares no return value)"


def test_the_three_prediction_kinds_read_differently_in_one_question():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    outcomes = []
    for kind, allowed in [("allows", (1,)), ("allows_nothing", ()), ("no_return", ())]:
        sep = separation([probe], target=[prediction(allowed=allowed, kind=kind)], rival=[prediction(allowed=(2,))])
        outcomes.append(questions.expression_readings(sep, 0)[0].outcome)
    assert len(set(outcomes)) == 3


def test_an_allows_prediction_that_names_no_value_is_a_value_error():
    probe = separators.Probe(("docs", "size"), (("n", 3),), "expression", ())
    sep = separation([probe], target=[prediction(allowed=())], rival=[prediction(allowed=(2,))])
    with pytest.raises(ValueError):
        questions.expression_readings(sep, 0)


def test_each_history_call_line_names_its_event():
    ob = history_obligation(assertion=Lit(True))
    probe = separators.Probe(("history", "h1"), (), "history", ())
    lines = questions.calls_text(probe, ob, docstore_brief()).splitlines()
    assert [line.rsplit("  # ", 1)[1] for line in lines] == ["e0", "e1", "e2", "e3", "e4"]


def history_generated(rival_id, rival_ob):
    """The generated entry of a history rival, as the plan was made from it."""
    rival = Rival(rival_id, "hand", "test", rival_ob.id, "expect/0", rival_ob, (), "by hand")
    return Generated("generated", "hand", rival_ob.id, rival, "by hand")


def test_a_reordered_rival_asks_in_its_own_call_order_and_states_nothing_for_the_target_calls():
    """A rival with other calls (reorder_effect): the calls are the rival's sequence, A states nothing for them, and B
    is the rival's first expectation with the values observed before its event. No ValueError."""
    target = history_obligation(assertion=relation_term())
    reordered = dataclasses.replace(target, history=histories.History(
        (target.history.calls[0], target.history.calls[1], target.history.calls[3], target.history.calls[2],
         target.history.calls[4]),
        target.history.expects))
    probe = separators.Probe(("history", "h1"), (), "history", ())
    expects = (Expect("e4", "assert", term=relation_term()),)
    sep = separators.Separation("h", "separating", "narrowing", (probe,),
                                (prediction(expects=expects, kind="allows"),),
                                (prediction(expects=expects, kind="allows"),),
                                ((("expiry_e1", 5), ("now_e2", 2), ("now_e3", 3), ("r", 99)),), "")
    plan = separators.Plan((sep,), (), 0, True)
    states = (RivalState("h", "open_question", True, ""),)
    resolutions = resolvers.resolve(states)
    kappas = resolvers.kappa(plan, states, resolutions)
    generated = (history_generated("h", reordered),)
    [question] = questions.questions(plan, kappas, resolutions, generated, docstore_brief(), (target,))
    assert question.calls.splitlines() == [
        "store = DocStore()  # e0",
        "expiry_e1 = store.capture('k')  # e1",
        "now_e3 = store.now()  # e3",
        "now_e2 = store.now()  # e2",
        "r = store.restore('k')  # e4",
    ]
    assert [r.outcome for r in question.readings] == ["states nothing for the calls in this order", "r == 6"]
    assert question.observed == "expiry_e1 = 5\nnow_e2 = 2\nnow_e3 = 3"

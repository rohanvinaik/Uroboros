"""Tests for uroboros/checker.py: one proposed entry checked into an obligation, or refused with its code."""

from typing import cast

from uroboros import codes, histories, proposal_expr
from uroboros.brief import read_brief, roles_for
from uroboros.checker import Entry, check
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

SOURCE = '''
class DocStore:
    def __init__(self, capacity: int = 8) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def size(self) -> int: ...
    def get(self, key: str) -> int: ...
    def remove(self, key: str) -> None: ...


def total(xs: list) -> float: ...
'''

TEXT = "The store keeps each key. Its size never goes below zero."


def _brief():
    return read_brief(TEXT, "store", SOURCE)


def _entry(**changes) -> Entry:
    fields = {"span_id": "s1", "sign": "required", "scope": "store.DocStore.get", "event": None,
              "form": "expr", "body": "len(key) > 0", "when": None}
    fields.update(changes)
    return Entry(**fields)


def test_admitted_expression_at_a_method_becomes_an_obligation():
    brief = _brief()
    span = brief.spans[0]
    result = check(_entry(), brief, 1)
    assert result.code == "admitted" and result.detail == ""
    assert isinstance(result.obligation, Obligation)
    assert cast(Obligation, result.obligation).id == "s1.1"
    assert cast(Obligation, result.obligation).sign == "required"
    assert cast(Obligation, result.obligation).status == "proposed"
    assert cast(Obligation, result.obligation).scope == Scope(Unit("method", ("store", "DocStore", "get")), None)
    assert cast(Obligation, result.obligation).provenance == Provenance("brief", (span.start, span.end))
    assert cast(Obligation, result.obligation).body == Op("gt", (Op("len", (Role("key", "str"),)), Lit(0)))


def test_expression_at_a_function_sees_its_parameters_and_result():
    brief = _brief()
    result = check(_entry(scope="store.total", body="result >= 0 and len(xs) > 0"), brief, 2)
    assert result.code == "admitted"
    assert cast(Obligation, result.obligation).id == "s1.2"
    assert cast(Obligation, result.obligation).scope.unit == Unit("function", ("store", "total"))


def test_class_scope_expression_sees_no_roles():
    result = check(_entry(scope="store.DocStore", body="key == key"), _brief(), 1)
    assert result.code == "undeclared_call"
    assert "key" in result.detail
    assert result.obligation is None


def test_module_scope_expression_sees_no_roles_and_may_be_closed():
    brief = _brief()
    result = check(_entry(scope="store", body="1 == 1"), brief, 1)
    assert result.code == "admitted"
    assert cast(Obligation, result.obligation).scope.unit == Unit("module", ("store",))
    refused = check(_entry(scope="store", body="xs"), brief, 1)
    assert refused.code == "undeclared_call"


def test_class_scope_unit_kind_is_class():
    result = check(_entry(scope="store.DocStore", body="1 == 1"), _brief(), 1)
    assert result.code == "admitted"
    assert cast(Obligation, result.obligation).scope.unit == Unit("class", ("store", "DocStore"))


def test_unknown_span_is_unsupported_form():
    result = check(_entry(span_id="s9"), _brief(), 1)
    assert result.code == "unsupported_form"
    assert "s9" in result.detail


def test_sign_outside_the_four_is_unsupported_form():
    result = check(_entry(sign="maybe"), _brief(), 1)
    assert result.code == "unsupported_form"
    assert "maybe" in result.detail


def test_form_outside_the_two_is_unsupported_form():
    result = check(_entry(form="prose"), _brief(), 1)
    assert result.code == "unsupported_form"


def test_undeclared_scope_is_undeclared_call():
    result = check(_entry(scope="store.DocStore.drop"), _brief(), 1)
    assert result.code == "undeclared_call"
    assert "store.DocStore.drop" in result.detail


def test_expression_naming_an_undeclared_name_is_undeclared_call():
    result = check(_entry(body="missing > 0"), _brief(), 1)
    assert result.code == "undeclared_call"
    assert result.detail == "missing"


def test_expression_syntax_error_is_syntax():
    result = check(_entry(body="key >"), _brief(), 1)
    assert result.code == "syntax"


def test_expression_outside_the_subset_is_unsupported_form():
    result = check(_entry(body="[x for x in xs]"), _brief(), 1)
    assert result.code == "unsupported_form"


def test_expression_type_mismatch_passes_through():
    result = check(_entry(body="key == 1"), _brief(), 1)
    assert result.code == "type_mismatch"


_HISTORY = (
    's.put("k", 7)\n'
    "n = s.size()\n"
    's.remove("k")\n'
    'with raises(KeyError): s.get("k")\n'
    "assert s.size() == n - 1\n"
)


def test_approved_history_becomes_a_history_obligation_with_grounding():
    brief = _brief()
    result = check(_entry(scope="store.DocStore", form="history", body=_HISTORY), brief, 4)
    assert result.code == "admitted", result.detail
    made = result.obligation
    assert isinstance(made, HistoryObligation)
    assert made.id == "s1.4"
    assert made.scope == Scope(Unit("class", ("store", "DocStore")), None)
    assert made.params == (("key_e1", "str"), ("value_e1", "int"))
    assert made.grounding == (("key_e1", "k"), ("value_e1", 7))
    assert isinstance(made.history, histories.History)


def test_history_at_a_method_scope_is_admitted_with_the_event_kept():
    body = 's = DocStore()\ns.put("k", 1)\nassert s.size() == 1\n'
    result = check(_entry(scope="store.DocStore.put", event="e2", form="history", body=body), _brief(), 1)
    assert result.code == "admitted", result.detail
    assert cast(Obligation, result.obligation).scope == Scope(Unit("method", ("store", "DocStore", "put")), "e2")


def test_history_with_an_undeclared_callee_is_undeclared_call():
    result = check(_entry(form="history", body="s.drop()\n"), _brief(), 1)
    assert result.code == "undeclared_call"
    assert "s" in result.detail


def test_history_literal_of_the_wrong_sort_is_type_mismatch_from_lifting():
    result = check(_entry(form="history", body='s = DocStore()\ns.put(5, 7)\n'), _brief(), 1)
    assert result.code == "type_mismatch"
    assert result.obligation is None


def test_every_refusal_code_is_a_checker_code():
    brief = _brief()
    bodies = [("s9", "required", "store.DocStore.get", "expr", "key"), ("s1", "x", "store", "expr", "1"),
              ("s1", "required", "nowhere", "expr", "1"), ("s1", "required", "store.total", "expr", "key")]
    for span_id, sign, scope, form, body in bodies:
        result = check(Entry(span_id, sign, scope, None, form, body, None), brief, 1)
        assert result.code in codes.codes_of("checker"), result.code


def test_expression_with_an_event_is_unsupported_form():
    result = check(_entry(event="e1"), _brief(), 1)
    assert result.code == "unsupported_form"
    assert "e1" in result.detail


def test_history_event_must_be_an_event_of_the_history():
    result = check(_entry(scope="store.DocStore", form="history", event="remove_then_get_raises", body=_HISTORY),
                   _brief(), 1)
    assert result.code == "unsupported_form"
    assert "remove_then_get_raises" in result.detail


def test_history_event_naming_a_call_of_the_history_is_kept():
    result = check(_entry(scope="store.DocStore", form="history", event="e2", body=_HISTORY), _brief(), 1)
    assert result.code == "admitted", result.detail
    assert cast(Obligation, result.obligation).scope.event == "e2"


def test_when_becomes_the_obligations_applicability():
    brief = _brief()
    result = check(_entry(when="len(key) > 0", body="result >= 0"), brief, 1)
    assert result.code == "admitted", result.detail
    roles = roles_for(brief.declarations, ("store", "DocStore", "get"))
    assert cast(Obligation, result.obligation).applicability == proposal_expr.parse_expr("len(key) > 0", roles).term
    assert cast(Obligation, result.obligation).applicability != Lit(True)


def test_an_entry_with_no_when_keeps_the_true_applicability():
    result = check(_entry(), _brief(), 1)
    assert cast(Obligation, result.obligation).applicability == Lit(True)


def test_a_bad_when_is_refused_with_its_detail_prefixed():
    brief = _brief()
    result = check(_entry(when="key >"), brief, 1)
    roles = roles_for(brief.declarations, ("store", "DocStore", "get"))
    expected = proposal_expr.parse_expr("key >", roles)
    assert result.code == expected.code and result.obligation is None
    assert result.detail == f"when: {expected.detail}"


def test_a_when_naming_an_undeclared_name_is_refused_as_undeclared_call():
    result = check(_entry(when="missing > 0"), _brief(), 1)
    assert result.code == "undeclared_call"
    assert result.detail.startswith("when: ")


def test_when_on_a_history_is_unsupported_form():
    result = check(_entry(scope="store.DocStore", form="history", body=_HISTORY, when="True"), _brief(), 1)
    assert result.code == "unsupported_form"
    assert result.detail == "when applies to expressions only"


def test_set_of_a_role_admits_as_distinct_and_renders_back_as_set_only_where_it_round_trips():
    from uroboros.proposal_expr import render_term

    brief = read_brief("It counts the distinct tags.", "tagmod", "def count(tags: list) -> int: ...\n")
    result = check(_entry(scope="tagmod.count", body="result == len(set(tags))"), brief, 1)
    assert result.code == "admitted"
    assert result.obligation is not None
    body = result.obligation.body  # type: ignore[union-attr]
    assert body == Op("eq", (Role("result", "int"), Op("len", (Op("distinct", (Role("tags", "list"),)),))))
    assert render_term(body) == "(result == len(set(tags)))"
    bare = Op("sorted", (Op("distinct", (Role("tags", "list"),)),))
    assert render_term(bare) == "sorted(set(tags))"
    assert render_term(Op("getitem", (Op("distinct", (Role("tags", "list"),)), Lit(0)))) == "distinct(tags)[0]"


def test_set_takes_one_positional_argument_only():
    brief = read_brief("It counts the distinct tags.", "tagmod", "def count(tags: list) -> int: ...\n")
    assert check(_entry(scope="tagmod.count", body="result == len(set(tags, tags))"), brief, 1).code == "unsupported_form"
    assert check(_entry(scope="tagmod.count", body="result == len(set())"), brief, 1).code == "unsupported_form"


def test_a_history_with_no_assert_and_no_raises_states_nothing_and_is_refused():
    result = check(_entry(scope="store.DocStore", form="history", body="s = DocStore()\ns.put('k', 1)\n"), _brief(), 1)
    assert (result.code, result.detail) == ("unsupported_form", "a history with no assert or raises states nothing")
    assert result.obligation is None


def test_a_history_with_an_assert_or_a_raises_is_still_admitted():
    assert check(_entry(scope="store.DocStore", form="history", body=_HISTORY), _brief(), 1).code == "admitted"
    raising = "s = DocStore()\nwith raises(KeyError):\n    s.get('k')\n"
    assert check(_entry(scope="store.DocStore", form="history", body=raising), _brief(), 1).code == "admitted"


# 2C unit 0f: the proposal's raises field (S18). Fixture: def f(age: int) -> int, def g(n: int) with no return, class C.

RAISE_DECLARATIONS = "def f(age: int) -> int: ...\ndef g(n: int): ...\n\nclass C:\n    def __init__(self) -> None: ...\n"


def _raise_brief():
    return read_brief("Ages below zero raise ValueError.", "m", RAISE_DECLARATIONS)


def _raise_entry(**changes) -> Entry:
    fields = {"span_id": "s1", "sign": "required", "scope": "m.f", "event": None, "form": "expr",
              "body": "", "when": "age < 0", "raises": "ValueError"}
    fields.update(changes)
    return Entry(**fields)


def test_a_raises_entry_admits_a_raise_obligation_whose_when_is_the_applicability():
    result = check(_raise_entry(), _raise_brief(), 1)
    assert result.code == "admitted", result.detail
    made = cast(Obligation, result.obligation)
    assert made.sign == "required"
    assert made.body == Op("eq", (Role("result", "int"), Lit(Raised("ValueError"))))
    assert made.applicability == Op("lt", (Role("age", "int"), Lit(0)))


def test_a_forbidden_raises_entry_is_admitted_with_the_forbidden_sign():
    result = check(_raise_entry(sign="forbidden"), _raise_brief(), 1)
    assert result.code == "admitted", result.detail
    assert cast(Obligation, result.obligation).sign == "forbidden"


def test_a_raises_entry_with_no_when_has_the_true_applicability():
    result = check(_raise_entry(when=None), _raise_brief(), 1)
    assert cast(Obligation, result.obligation).applicability == Lit(True)


def test_a_raises_entry_with_a_body_is_unsupported_form():
    result = check(_raise_entry(body="result == 0"), _raise_brief(), 1)
    assert result.code == "unsupported_form"
    assert "a raises or a body" in result.detail


def test_a_raises_name_that_is_not_an_exception_is_undeclared_call_naming_it():
    result = check(_raise_entry(raises="valid"), _raise_brief(), 1)
    assert result.code == "undeclared_call"
    assert "valid" in result.detail


def test_a_raises_name_ending_in_error_or_exception_is_admitted_as_declared_elsewhere():
    result = check(_raise_entry(raises="AppError"), _raise_brief(), 1)
    assert result.code == "admitted", result.detail
    assert cast(Obligation, result.obligation).body == Op("eq", (Role("result", "int"), Lit(Raised("AppError"))))


def test_a_raises_on_a_history_entry_is_unsupported_form():
    result = check(_raise_entry(form="history", body="", when=None), _raise_brief(), 1)
    assert result.code == "unsupported_form"
    assert "expressions only" in result.detail


def test_a_raises_at_a_class_scope_is_unsupported_form():
    result = check(_raise_entry(scope="m.C"), _raise_brief(), 1)
    assert result.code == "unsupported_form"
    assert "no outcome to raise from" in result.detail


def test_a_raises_on_a_callable_with_no_declared_return_is_unsupported_form():
    result = check(_raise_entry(scope="m.g"), _raise_brief(), 1)
    assert result.code == "unsupported_form"
    assert "no outcome to raise from" in result.detail


def test_an_entry_with_no_raises_is_checked_as_before():
    result = check(_raise_entry(raises=None, body="result >= 0", when=None), _raise_brief(), 1)
    assert result.code == "admitted", result.detail
    assert cast(Obligation, result.obligation).body == Op("ge", (Role("result", "int"), Lit(0)))

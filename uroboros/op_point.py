"""point_outcome: the sufficiency backstop over grounded histories (docs/SEMANTIC_OPERATORS.md, The backstop;
docs/SEMANTIC_COMPUTER.md, Rival resolution; docs/BUILD_SPEC.md, L4, unit 1).

Frozen interface (L4, unit 1):
    NAME = "point_outcome"; FAMILY = "backstop"; footprint operators.CHANNELS.
    OPERATOR: operators.Operator. Its apply(obligation, roles) gives one inapplicable entry: a point rival needs a grounded
        history, which an obligation alone does not carry, so the rivals come from point_rivals, never from apply. rivals.py
        does not register this operator.
    point_rivals(obligations, probes, brief) -> tuple[operators.Generated, ...]: the point rivals of the confirmed
        obligations (status known or interpolated), built from the grounded histories in probes (the planner's cover, and
        later Detective's survivors):
        - an expression obligation whose scope unit has probes: one rival per probe, its body changed at exactly that
          input assignment: ifelse(<and of eq(input, value)>, not(body), body). Site "point/k=v,...".
        - a history obligation with probes (probe.kind == "history" and probe.unit == ("history", obligation.id)): one rival per expectation, its
          history changed at that one expectation: an assert t becomes assert not(t); a raise is removed; a return v at
          a call with result role r becomes assert not(eq(r, v)). Site "point/<event>/<index>". The rival does not depend
          on which probe grounded it, so it is generated once per obligation. A return whose call has no result role,
          or whose result role has no sort, is skipped, and the skip is recorded as an inapplicable entry.
        - an expression obligation that is an input condition (obligations.is_precondition over the callable's declared
          inputs): one inapplicable entry, "an input condition has no outcome" (the lead's decision): there is no outcome to
          point at, only whether the function is called.
        - a confirmed obligation with no probe for it: one inapplicable entry.
        A ValueError building a variant skips that variant (recorded as above).

Standard library only.
"""

import dataclasses

from uroboros import histories, operators, review, separators
from uroboros.obligations import HistoryObligation, Obligation, is_default, is_precondition
from uroboros.brief import Brief, roles_for
from uroboros.operators import Generated, Operator
from uroboros.proposal_expr import render_term
from uroboros.terms import AtEvent, Lit, Op, Role, Term, at_events

NAME = "point_outcome"
FAMILY = "backstop"
_CONFIRMED = ("known", "interpolated")
_NO_PROBE = "no grounded history for this obligation"
_INPUT_CONDITION = "an input condition has no outcome"
_NEEDS_PROBES = "point_outcome rivals come from grounded histories (op_point.point_rivals), not from an obligation alone"


def _apply_alone(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return (Generated("inapplicable", NAME, ob.id, None, _NEEDS_PROBES),)


OPERATOR = Operator(NAME, FAMILY, operators.CHANNELS, _apply_alone)


def point_rivals(obligations: tuple, probes: tuple[separators.Probe, ...], brief: Brief,
                 ceiling: int | None = None) -> tuple[Generated, ...]:
    out: list[Generated] = []
    for ob in obligations:
        if ob.status not in _CONFIRMED:
            continue
        if isinstance(ob, HistoryObligation):
            out.extend(_history_rivals(ob, probes, brief))
        elif is_default(ob) and ob.sign == "open":
            out.extend(_suspended_rivals(ob, obligations, probes, brief, ceiling))
        else:
            out.extend(_expression_rivals(ob, probes, brief))
    return tuple(out)


# Expression units: one rival per probe of the obligation's unit.

def _expression_rivals(ob: Obligation, probes, brief: Brief) -> tuple[Generated, ...]:
    if is_precondition(ob, review.input_names(brief, ob)):
        return (Generated("inapplicable", NAME, ob.id, None, _INPUT_CONDITION),)
    mine = [probe for probe in probes if probe.kind == "expression" and probe.unit == tuple(ob.scope.unit.path)]
    if not mine:
        return (Generated("inapplicable", NAME, ob.id, None, _NO_PROBE),)
    roles = roles_for(brief.declarations, tuple(ob.scope.unit.path))
    variants: list[tuple[str, str, operators.Ob]] = []
    skipped: list[str] = []
    for probe in mine:
        site = "point/" + ",".join(f"{name}={value!r}" for name, value in probe.assignment)
        try:
            varied = dataclasses.replace(ob, body=_changed_at(ob.body, probe, roles))
        except ValueError as exc:
            skipped.append(f"{site}: {exc}")
            continue
        variants.append((site, f"the body changed at {site}", varied))
    return _with_skips(ob, operators.results(NAME, FAMILY, operators.CHANNELS, ob, tuple(variants), skipped), skipped,
                       bool(variants))


def _changed_at(body: Term, probe: separators.Probe, roles: dict[str, str]) -> Term:
    """ifelse(the probe's input assignment, not(body), body): the body changed at exactly that one assignment."""
    tests = [Op("eq", (Role(name, _sort(roles, name)), Lit(value))) for name, value in probe.assignment]
    return Op("ifelse", (_conjunction(tests), Op("not", (body,)), body))


def _sort(roles: dict[str, str], name: str) -> str:
    sort = roles.get(name, "")
    if not sort:
        raise ValueError(f"the input role {name} has no declared sort")
    return sort


def _conjunction(tests: list[Op]) -> Term:
    if not tests:
        return Lit(True)
    return tests[0] if len(tests) == 1 else Op("and", tuple(tests))


# A suspended default (Phase 2M, unit 16; the lead's decision, 2026-12-08): at each state probe of its method, one rival for each candidate outcome of
# its role, the role's named values there, the value the default kept excepted. The default is open, so the region is open at the floor, and
# these rivals are what the separator plans and the question asks.

def _suspended_rivals(ob: Obligation, premises: tuple, probes, brief: Brief, ceiling: int | None) -> tuple[Generated, ...]:
    from uroboros import state_outcome, state_unit  # here: both import separators, which op_point's callers import first
    path = tuple(ob.scope.unit.path)
    roles = sorted(role for role, event in at_events(ob.body) if event == "after")
    if ceiling is None or not roles:
        return (Generated("inapplicable", NAME, ob.id, None, _NO_PROBE),)
    # Every state probe of the method, not the cover's: no rival of the open default separates yet, so the cover holds none of its probes.
    mine = list(state_unit.StateUnit(brief, path, premises, [], ceiling).probes()[0])
    if not mine:
        return (Generated("inapplicable", NAME, ob.id, None, _NO_PROBE),)
    role = roles[0]
    variants: list[tuple[str, str, operators.Ob]] = []
    for probe in mine:
        _context, domains = state_outcome.domains_at(brief, premises, path, probe.assignment, ceiling)
        kept = dict(probe.assignment).get(f"{role}@before")
        tests = _state_tests(probe, roles_for(brief.declarations, path), brief)
        for value in domains.get(f"{role}@after", state_outcome.Domain(())).values:
            if value == kept:
                continue
            site = "point/" + ",".join(f"{name}={held!r}" for name, held in probe.assignment) + f"/{role}={value!r}"
            changed = Op("ifelse", (_conjunction(tests), Op("eq", (AtEvent(role, "after"), Lit(value))), ob.body))
            variants.append((site, f"the {role} after the call is {value!r} at {site}", dataclasses.replace(ob, body=changed)))
    return operators.results(NAME, FAMILY, operators.CHANNELS, ob, tuple(variants), [])


def _state_tests(probe: separators.Probe, roles: dict[str, str], brief: Brief) -> list[Op]:
    """The probe's assignment as equalities: an argument by its role, the state before the call by its AtEvent."""
    tests = []
    for name, value in probe.assignment:
        term: Term = AtEvent(name.split("@")[0], "before") if name.endswith("@before") else Role(name, _sort(roles, name))
        tests.append(Op("eq", (term, Lit(value))))
    return tests


# History units: one rival per expectation of the history.

def _history_rivals(ob: HistoryObligation, probes, brief: Brief) -> tuple[Generated, ...]:
    if not any(probe.kind == "history" and probe.unit == ("history", ob.id) for probe in probes):
        return (Generated("inapplicable", NAME, ob.id, None, _NO_PROBE),)
    sorts = operators.role_table(ob, brief)
    variants: list[tuple[str, str, operators.Ob]] = []
    skipped: list[str] = []
    for index, expect in enumerate(ob.history.expects):
        site = f"point/{expect.event}/{index}"
        changed = _changed_expectation(ob, index, sorts)
        if isinstance(changed, str):
            skipped.append(f"{site}: {changed}")
            continue
        expects, description = changed
        variant = operators.history_variant(ob, expects, site, description)
        if isinstance(variant, str):
            skipped.append(variant)
        else:
            variants.append(variant)
    return _with_skips(ob, operators.results(NAME, FAMILY, operators.CHANNELS, ob, tuple(variants), skipped), skipped,
                       bool(variants))


def _changed_expectation(ob: HistoryObligation, index: int, sorts: dict[str, str]):
    """The expectations with expectation index changed, and a description; or a str: why it cannot be changed."""
    expects = list(ob.history.expects)
    expect = expects[index]
    if expect.kind == "raise":
        del expects[index]
        return tuple(expects), f"the raise of {expect.exception} at {expect.event} removed"
    if expect.kind == "assert":
        expects[index] = histories.Expect(expect.event, "assert", term=Op("not", (_term_of(expect),)))
        return tuple(expects), f"the assert at {expect.event} negated"
    return _return_as_assert(ob, index, sorts)


def _return_as_assert(ob: HistoryObligation, index: int, sorts: dict[str, str]):
    expect = ob.history.expects[index]
    result = next((call.result for call in ob.history.calls if call.event == expect.event), None)
    if result is None:
        return f"the call at {expect.event} has no result role, so its return cannot be changed"
    sort = sorts.get(result, "")
    if not sort:
        return f"the result role {result} has no sort"
    eq = Op("eq", (Role(result, sort), _term_of(expect)))
    expects = list(ob.history.expects)
    expects[index] = histories.Expect(expect.event, "assert", term=Op("not", (eq,)))
    return tuple(expects), f"the return at {expect.event} changed to not {render_term(eq)}"


def _term_of(expect: histories.Expect) -> Term:
    if expect.term is None:
        raise ValueError(f"the {expect.kind} at {expect.event} has no term")
    return expect.term


def _with_skips(ob, generated: tuple[Generated, ...], skipped: list[str], applicable: bool) -> tuple[Generated, ...]:
    """The generated entries, and an inapplicable entry for each skipped variant when some variant was generated (when none
    was, results() already names the skips in its detail)."""
    if not applicable or not skipped:
        return generated
    return generated + tuple(Generated("inapplicable", NAME, ob.id, None, reason) for reason in skipped)

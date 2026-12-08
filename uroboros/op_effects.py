"""Effect, order and preservation operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 7).

Frozen interface (L3, unit 7): OPERATORS: drop_effect, effect_on_refusal, reorder_effect, effect_target, return_phase,
repeat_policy (family "Effects, order and preservation"). Effects act on histories only: on an Obligation every
operator here is inapplicable. On a history:

- drop_effect, effect_on_refusal and repeat_policy negate the expectations that follow the selected call (an assert
  is negated, a raise is removed). A return expectation has no negation in the realization table, so it is reported
  as unsupported, not varied.
- reorder_effect swaps two consecutive effect calls with no expectation between them; the calls keep their events.
- effect_target and return_phase are unsupported: effects described only by example stay open (2026-12-04 split).

Over state (Phase 2M, unit 13, docs/SEMANTIC_OPERATORS.md, Realization over state): drop_effect and repeat_policy also act on an effect
obligation, a required Obligation with body eq(after.r, T). drop_effect: T becomes before.r (an identity and a constructor's effect have no
variant). repeat_policy, for T rooted at put or append: keep (T := ifelse(in(k, before.r), before.r, T)); accumulate, for put with a numeric
value (the value argument := ifelse(in(k, before.r), add(getitem(before.r, k), v), v)); refuse is unsupported; adjoin is idempotent already.
effect_on_refusal, effect_target and return_phase over state are given the operators.Context (the unit's other obligations, the brief's
abstract values and declarations; the lead's decision, 2026-12-08): effect_on_refusal makes the effect conditional on no refusal (a variant for
each raise obligation's applicability C: applicability := not(C), or and(A, not(C))); effect_target retargets an effect (the key or item argument
to another parameter of its sort; the whole effect to another role of the same abstract sort and element sorts); return_phase reads a result
obligation's before.r as after.r where the method also has an effect on r, and the reverse. Without a context they are inapplicable.

Standard library only.
"""

import dataclasses

from uroboros import histories, obligations, scope, values
from uroboros.operators import Context, Generated, Operator, history_variant, results, static_sort, with_history
from uroboros.scope import Unit
from uroboros.separators import result_role
from uroboros.terms import AtEvent, Lit, Op, Role, Term, at_events, free_roles

FAMILY = "Effects, order and preservation"
_FOOTPRINT = ("later_read",)
_TARGET_REASON = (
    "needs a stated relation over regions / call boundaries; effects by example stay open (2026-12-04 split ruling)"
)


def _positions(ob: obligations.HistoryObligation) -> dict[str, int]:
    return {call.event: index for index, call in enumerate(ob.history.calls)}


def _expects_after(ob: obligations.HistoryObligation, index: int) -> list[int]:
    """Indexes of the expectations whose event comes after the call at index."""
    positions = _positions(ob)
    return [k for k, expect in enumerate(ob.history.expects) if positions[expect.event] > index]


def _union(groups: list[list[int]]) -> list[int]:
    return sorted({index for group in groups for index in group})


def _effect_selector(ob: obligations.HistoryObligation) -> list[int]:
    """After each effect call (no result role) that has an expectation after it."""
    return _union([_expects_after(ob, i) for i, call in enumerate(ob.history.calls) if call.result is None])


def _refusal_selector(ob: obligations.HistoryObligation) -> list[int]:
    """After each call under a raise expectation at its own event."""
    raised = {expect.event for expect in ob.history.expects if expect.kind == "raise"}
    return _union([_expects_after(ob, i) for i, call in enumerate(ob.history.calls) if call.event in raised])


def _repeat_selector(ob: obligations.HistoryObligation) -> list[int]:
    """After each call that repeats an earlier call of the same method on the same receiver with the same arguments."""
    calls = ob.history.calls
    groups = []
    for j, later in enumerate(calls):
        if any(_same_call(earlier, later) for earlier in calls[:j]):
            groups.append(_expects_after(ob, j))
    return _union(groups)


def _same_call(earlier: histories.Call, later: histories.Call) -> bool:
    return (
        earlier.name == later.name
        and earlier.receiver == later.receiver
        and earlier.args == later.args
        and earlier.kwargs == later.kwargs
    )


def _negated(ob: obligations.HistoryObligation, index: int, roles: dict[str, str]):
    """(site, description, expectations) for the negation of expectation index, or a reason (str) when the realization
    table gives none. An assert is negated; a raise is removed; a return of call e becomes an assert at e that the
    call's result role is not equal to the expected value."""
    expects = ob.history.expects
    expect = expects[index]
    site = f"expect/{index}"
    if expect.kind == "assert" and expect.term is not None:
        new = histories.Expect(expect.event, "assert", term=Op("not", (expect.term,)))
        return site, f"{site}: assert negated", expects[:index] + (new,) + expects[index + 1 :]
    if expect.kind == "raise":
        return site, f"{site}: raise {expect.exception} removed", expects[:index] + expects[index + 1 :]
    return _negated_return(ob, index, roles)


def _negated_return(ob: obligations.HistoryObligation, index: int, roles: dict[str, str]):
    expect = ob.history.expects[index]
    site = f"expect/{index}"
    call = next((c for c in ob.history.calls if c.event == expect.event), None)
    if call is None or call.result is None:
        return f"{site}: a return expectation of a call with no result role has no stated negation"
    sort = roles.get(call.result, "")
    if not sort or expect.term is None:
        return f"{site}: the result role {call.result} has no sort to negate the return against"
    equal = Op("eq", (Role(call.result, sort), expect.term))
    new = histories.Expect(expect.event, "assert", term=Op("not", (equal,)))
    return site, f"{site}: return of {call.result} negated", ob.history.expects[:index] + (new,) + ob.history.expects[index + 1 :]


def _negation_operator(name: str, select):
    def apply(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
        if not isinstance(ob, obligations.HistoryObligation):
            return results(name, FAMILY, _FOOTPRINT, ob, ())
        variants: list = []
        skipped: list[str] = []
        reasons: list[str] = []
        for index in select(ob):
            edit = _negated(ob, index, roles)
            if isinstance(edit, str):
                reasons.append(edit)
                continue
            outcome = history_variant(ob, edit[2], edit[0], edit[1])
            if isinstance(outcome, str):
                skipped.append(outcome)
            else:
                variants.append(outcome)
        extra = tuple(Generated("unsupported", name, ob.id, None, reason) for reason in reasons)
        if extra and not variants and not skipped:
            return extra
        return results(name, FAMILY, _FOOTPRINT, ob, tuple(variants), skipped) + extra

    return apply


def _consecutive_effect_pairs(ob: obligations.HistoryObligation) -> list[int]:
    """Indexes i where calls i and i+1 are effect calls and no expectation sits at event i."""
    calls = ob.history.calls
    at = {expect.event for expect in ob.history.expects}
    return [
        i
        for i in range(len(calls) - 1)
        if calls[i].result is None and calls[i + 1].result is None and calls[i].event not in at
    ]


def reorder_effect(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    if not isinstance(ob, obligations.HistoryObligation):
        return results("reorder_effect", FAMILY, _FOOTPRINT, ob, ())
    calls = list(ob.history.calls)
    variants: list = []
    skipped: list[str] = []
    for i in _consecutive_effect_pairs(ob):
        swapped = calls[:i] + [calls[i + 1], calls[i]] + calls[i + 2 :]
        site = f"calls/{i}"
        description = f"{site}: {calls[i].event} and {calls[i + 1].event} swapped"
        try:
            varied = with_history(ob, tuple(swapped), ob.history.expects)
        except ValueError as exc:
            skipped.append(f"{site}: {exc}")
            continue
        variants.append((site, description, varied))
    return results("reorder_effect", FAMILY, _FOOTPRINT, ob, tuple(variants), skipped)


def _unsupported_history(name: str, footprint: tuple[str, ...], reason: str):
    def apply(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
        if not isinstance(ob, obligations.HistoryObligation):
            return results(name, FAMILY, footprint, ob, ())
        return (Generated("unsupported", name, ob.id, None, reason),)

    return apply


# Over state.

_REFUSE_REASON = "needs a raise alongside the effect: a second obligation"


def _effect_of(ob) -> tuple[AtEvent, Term] | None:
    """(after.r, T) when the obligation is a required effect obligation, body eq(after.r, T); else None."""
    if not isinstance(ob, obligations.Obligation) or ob.sign != "required":
        return None
    body = ob.body
    if isinstance(body, Op) and body.name == "eq" and isinstance(body.args[0], AtEvent) and body.args[0].event == "after":
        return body.args[0], body.args[1]
    return None


def _with_target(ob: obligations.Obligation, after: AtEvent, target: Term, site: str, description: str):
    return (site, description, dataclasses.replace(ob, body=Op("eq", (after, target))))


def _drop_effect_over_state(ob, roles: dict[str, str], context: Context | None = None) -> tuple[Generated, ...]:
    found = _effect_of(ob)
    if found is None or ob.scope.unit.path[-1:] == ("__init__",) or found[1] == AtEvent(found[0].role, "before"):
        return results("drop_effect", FAMILY, _FOOTPRINT, ob, ())
    after, _target = found
    variant = _with_target(ob, after, AtEvent(after.role, "before"), "body/1", "body/1: the effect -> none")
    return results("drop_effect", FAMILY, _FOOTPRINT, ob, (variant,))


def _repeat_policy_over_state(ob, roles: dict[str, str], context: Context | None = None) -> tuple[Generated, ...]:
    found = _effect_of(ob)
    root = None if found is None else found[1]
    if found is None or not isinstance(root, Op) or root.name not in ("put", "append") or ob.scope.unit.path[-1:] == ("__init__",):
        return results("repeat_policy", FAMILY, _FOOTPRINT, ob, ())
    after, target = found[0], root
    before = AtEvent(after.role, "before")
    key = target.args[1]
    present = Op("in", (key, before))
    variants = [_with_target(ob, after, Op("ifelse", (present, before, target)), "body/1", "body/1: keep the stored value on a repeat")]
    extra: tuple[Generated, ...] = ()
    if target.name == "put":
        value = target.args[2]
        if static_sort(value, roles) in ("int", "float"):
            summed = Op("ifelse", (present, Op("add", (Op("getitem", (before, key)), value)), value))
            variants.append(_with_target(ob, after, Op("put", (before, key, summed)), "body/1/2", "body/1/2: accumulate on a repeat"))
        extra = (Generated("unsupported", "repeat_policy", ob.id, None, _REFUSE_REASON),)
    return results("repeat_policy", FAMILY, _FOOTPRINT, ob, tuple(variants)) + extra


def _over_state(name: str, history_apply, state_apply):
    def apply(ob, roles: dict[str, str], context: Context | None = None) -> tuple[Generated, ...]:
        if isinstance(ob, obligations.HistoryObligation):
            return history_apply(ob, roles)
        return state_apply(ob, roles, context)

    return apply


def _siblings(ob, context: Context) -> tuple[obligations.Obligation, ...]:
    """The other known or interpolated obligations that speak in the method's own context."""
    unit = Unit("method", ob.scope.unit.path)
    return tuple(other for other in context.obligations if isinstance(other, obligations.Obligation) and other.id != ob.id
                 and other.status in ("known", "interpolated") and scope.applies(other.scope, unit))


def _raises_result(body: Term, result: str) -> bool:
    """Whether the body is eq of the result role and a raise literal, in either order."""
    if not (isinstance(body, Op) and body.name == "eq"):
        return False
    left, right = body.args
    return any(isinstance(a, Role) and a.name == result and isinstance(b, Lit) and values.is_raised(b.value)
               for a, b in ((left, right), (right, left)))


def _effect_obligation(ob) -> tuple[AtEvent, Term] | None:
    found = _effect_of(ob)
    return None if found is None or ob.scope.unit.path[-1:] == ("__init__",) else found


def _on_refusal_over_state(ob, roles: dict[str, str], context: Context | None) -> tuple[Generated, ...]:
    name = "effect_on_refusal"
    if context is None or _effect_obligation(ob) is None:
        return results(name, FAMILY, _FOOTPRINT, ob, ())
    result = result_role(context.brief, ob.scope.unit.path)
    conditions: list[Term] = []
    for other in _siblings(ob, context):
        if result is not None and other.sign == "required" and _raises_result(other.body, result[0]) and other.applicability not in conditions:
            conditions.append(other.applicability)
    variants = []
    for condition in conditions:
        refusal = Op("not", (condition,))
        if ob.applicability == refusal:
            continue
        varied = refusal if ob.applicability == Lit(True) else Op("and", (ob.applicability, refusal))
        variants.append(("applicability", "applicability: the effect is kept off a refused call", dataclasses.replace(ob, applicability=varied)))
    return results(name, FAMILY, _FOOTPRINT, ob, tuple(variants))


def _retargeted(term: Term, old: str, new: str) -> Term:
    if isinstance(term, AtEvent) and term.role == old:
        return AtEvent(new, term.event)
    if isinstance(term, Op):
        return Op(term.name, tuple(_retargeted(arg, old, new) for arg in term.args))
    return term


def _target_over_state(ob, roles: dict[str, str], context: Context | None) -> tuple[Generated, ...]:
    name = "effect_target"
    found = _effect_obligation(ob)
    root = None if found is None else found[1]
    if context is None or found is None or not isinstance(root, Op) or root.name not in ("put", "delete", "adjoin", "append"):
        return results(name, FAMILY, ("later_read", "return"), ob, ())
    after = found[0]
    variants = []
    key, sort = root.args[1], static_sort(root.args[1], roles)
    declared = next((c for c in context.brief.declarations.callables if c.path == ob.scope.unit.path), None)
    for param in (declared.params if declared is not None else ()):
        if sort is not None and param.sort == sort and key != Role(param.name, param.sort):
            varied = Op(root.name, root.args[:1] + (Role(param.name, param.sort),) + root.args[2:])
            variants.append(_with_target(ob, after, varied, "body/1/1", f"body/1/1: the key or item is {param.name}"))
    value = next((v for v in context.brief.abstract if v.unit == ob.scope.unit.path[:-1] and v.status == "known"), None)
    here = None if value is None else next((r for r in value.roles if r.name == after.role), None)
    if value is not None and here is not None:
        for other in value.roles:
            if other.name != here.name and (other.abstract, other.element_sorts) == (here.abstract, here.element_sorts):
                retargeted = dataclasses.replace(ob, body=_retargeted(ob.body, here.name, other.name))
                variants.append(("body", f"body: the effect is on {other.name}", retargeted))
    return results(name, FAMILY, ("later_read", "return"), ob, tuple(variants))


def _swapped_event(term: Term, role: str, old: str, new: str) -> Term:
    if isinstance(term, AtEvent) and (term.role, term.event) == (role, old):
        return AtEvent(role, new)
    if isinstance(term, Op):
        return Op(term.name, tuple(_swapped_event(arg, role, old, new) for arg in term.args))
    return term


def _phase_over_state(ob, roles: dict[str, str], context: Context | None) -> tuple[Generated, ...]:
    name = "return_phase"
    if context is None or not isinstance(ob, obligations.Obligation) or ob.sign != "required":
        return results(name, FAMILY, ("return",), ob, ())
    result = result_role(context.brief, ob.scope.unit.path)
    if result is None or result[0] not in free_roles(ob.body):
        return results(name, FAMILY, ("return",), ob, ())
    changed = {found[0].role for other in _siblings(ob, context) for found in [_effect_obligation(other)]
               if found is not None and found[1] != AtEvent(found[0].role, "before")}
    variants = []
    for role, event in sorted(at_events(ob.body)):
        if role in changed and event in ("before", "after"):
            other = "after" if event == "before" else "before"
            varied = dataclasses.replace(ob, body=_swapped_event(ob.body, role, event, other))
            variants.append(("body", f"body: {role} is read {other} the call", varied))
    return results(name, FAMILY, ("return",), ob, tuple(variants))


drop_effect = _over_state("drop_effect", _negation_operator("drop_effect", _effect_selector), _drop_effect_over_state)
effect_on_refusal = _over_state("effect_on_refusal", _negation_operator("effect_on_refusal", _refusal_selector), _on_refusal_over_state)
repeat_policy = _over_state("repeat_policy", _negation_operator("repeat_policy", _repeat_selector), _repeat_policy_over_state)
effect_target = _over_state("effect_target", _unsupported_history("effect_target", ("later_read", "return"), _TARGET_REASON), _target_over_state)
return_phase = _over_state("return_phase", _unsupported_history("return_phase", ("return",), _TARGET_REASON), _phase_over_state)


OPERATORS: tuple[Operator, ...] = (
    Operator("drop_effect", FAMILY, _FOOTPRINT, drop_effect),
    Operator("effect_on_refusal", FAMILY, _FOOTPRINT, effect_on_refusal, True),
    Operator("reorder_effect", FAMILY, _FOOTPRINT, reorder_effect),
    Operator("effect_target", FAMILY, ("later_read", "return"), effect_target, True),
    Operator("return_phase", FAMILY, ("return",), return_phase, True),
    Operator("repeat_policy", FAMILY, _FOOTPRINT, repeat_policy),
)

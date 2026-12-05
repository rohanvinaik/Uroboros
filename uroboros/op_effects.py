"""Effect, order and preservation operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 7).

Frozen interface (L3, unit 7): OPERATORS: drop_effect, effect_on_refusal, reorder_effect, effect_target, return_phase,
repeat_policy (family "Effects, order and preservation"). Effects act on histories only: on an Obligation every
operator here is inapplicable. On a history:

- drop_effect, effect_on_refusal and repeat_policy negate the expectations that follow the selected call (an assert
  is negated, a raise is removed). A return expectation has no negation in the realization table, so it is reported
  as unsupported, not varied.
- reorder_effect swaps two consecutive effect calls with no expectation between them; the calls keep their events.
- effect_target and return_phase are unsupported: effects described only by example stay open (2026-12-04 split).

Standard library only.
"""

from uroboros import histories, obligations
from uroboros.operators import Generated, Operator, history_variant, results, with_history
from uroboros.terms import Op, Role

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


drop_effect = _negation_operator("drop_effect", _effect_selector)
effect_on_refusal = _negation_operator("effect_on_refusal", _refusal_selector)
repeat_policy = _negation_operator("repeat_policy", _repeat_selector)
effect_target = _unsupported_history("effect_target", ("later_read", "return"), _TARGET_REASON)
return_phase = _unsupported_history("return_phase", ("return",), _TARGET_REASON)


OPERATORS: tuple[Operator, ...] = (
    Operator("drop_effect", FAMILY, _FOOTPRINT, drop_effect),
    Operator("effect_on_refusal", FAMILY, _FOOTPRINT, effect_on_refusal),
    Operator("reorder_effect", FAMILY, _FOOTPRINT, reorder_effect),
    Operator("effect_target", FAMILY, ("later_read", "return"), effect_target),
    Operator("return_phase", FAMILY, ("return",), return_phase),
    Operator("repeat_policy", FAMILY, _FOOTPRINT, repeat_policy),
)

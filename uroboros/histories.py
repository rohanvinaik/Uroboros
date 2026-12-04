"""Event-linked histories (docs/INTENT_LANGUAGE.md, Histories; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 6):
    CHANNELS = ("return", "raise", "later_read", "emitted_output").
    Call(event, receiver, name, args=(), kwargs=(), result=None): frozen dataclass. receiver is a role bound by an
        earlier call's result, or None for a function or constructor. result is the role the return is bound to.
    Expect(event, kind, term=None, exception=None): frozen dataclass. kind is "return" (term: the expected value),
        "raise" (exception: the class name) or "assert" (term: a Boolean term checked after the event).
    History(calls, expects=()): frozen dataclass. ValueError for: duplicate events; duplicate result roles; an
        Expect naming an unknown event; an Expect whose kind and fields do not match; a receiver not bound by an
        earlier call's result; an argument or kwarg term using a role bound at or after its own call (a role bound at
        no call is a declared input and is allowed); an "assert" term using a role bound at a later event than the
        assert's event.
    events(history) -> tuple[str, ...]: the event names in order.
    bound_at(history) -> dict[str, str]: result role -> event.

Standard library only.
"""

from dataclasses import dataclass

from uroboros import terms

CHANNELS: tuple[str, ...] = ("return", "raise", "later_read", "emitted_output")
EXPECT_KINDS: tuple[str, ...] = ("return", "raise", "assert")


@dataclass(frozen=True)
class Call:
    event: str
    receiver: str | None
    name: str
    args: tuple[terms.Term, ...] = ()
    kwargs: tuple[tuple[str, terms.Term], ...] = ()
    result: str | None = None


@dataclass(frozen=True)
class Expect:
    event: str
    kind: str
    term: terms.Term | None = None
    exception: str | None = None

    def __post_init__(self):
        if self.kind not in EXPECT_KINDS:
            raise ValueError(f"unknown expectation kind: {self.kind}")
        if self.kind == "raise":
            if self.exception is None or self.term is not None:
                raise ValueError("a raise expectation names an exception and no term")
        elif self.term is None or self.exception is not None:
            raise ValueError(f"a {self.kind} expectation has a term and no exception")


@dataclass(frozen=True)
class History:
    calls: tuple[Call, ...]
    expects: tuple[Expect, ...] = ()

    def __post_init__(self):
        seen_events: dict[str, int] = {}
        bound: dict[str, int] = {}
        for index, call in enumerate(self.calls):
            if call.event in seen_events:
                raise ValueError(f"duplicate event: {call.event}")
            seen_events[call.event] = index
            if call.result is not None:
                if call.result in bound:
                    raise ValueError(f"duplicate result role: {call.result}")
                bound[call.result] = index
        for index, call in enumerate(self.calls):
            if call.receiver is not None and bound.get(call.receiver, index) >= index:
                raise ValueError(f"receiver {call.receiver} is not bound by an earlier call")
            # Arguments are read before the call runs, so a role bound at this call or later is not yet available.
            # A role bound at no call is a declared input and is allowed.
            for term in [arg for arg in call.args] + [value for _name, value in call.kwargs]:
                for role in terms.free_roles(term):
                    if bound.get(role, -1) >= index:
                        raise ValueError(f"call {call.event} ({call.name}) uses {role}, bound only at or after it")
        for expect in self.expects:
            if expect.event not in seen_events:
                raise ValueError(f"expectation names an unknown event: {expect.event}")
            if expect.kind == "assert" and expect.term is not None:
                here = seen_events[expect.event]
                for role in terms.free_roles(expect.term):
                    if bound.get(role, -1) > here:
                        raise ValueError(f"assert at {expect.event} uses {role}, bound only at a later event")


def events(history: History) -> tuple[str, ...]:
    return tuple(call.event for call in history.calls)


def bound_at(history: History) -> dict[str, str]:
    return {call.result: call.event for call in history.calls if call.result is not None}

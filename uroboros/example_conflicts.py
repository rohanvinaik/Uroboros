"""Conflicting examples (docs/BUILD_SPEC.md, 2C unit 4). Two examples that make the same calls and expect different results
contradict the brief: "only conflicting expectations after identical prefixes contradict the contract" (the earlier system's
rule, `state_contract`).

Frozen interface (2C unit 4):
    Conflict(first, second, event, detail): frozen. first and second are the two block ids, in block order; event is the
        event of the first expectation; detail is one sentence naming both blocks and their first lines.
    conflicts(compiled, brief) -> tuple[Conflict, ...]: over the compiled blocks that have a history (a refused block is
        skipped), each expectation of the form `result == literal` (an assert) or a raise, keyed by the calls up to and
        including its event.

The key of an expectation: each call up to its event as (the class of its receiver, the name called, the position of its
receiver's constructor, the arguments, the keyword arguments sorted by name). A role that stands for an earlier call's result is
written by the position of that call; a literal is compared by values.same. Two expectations with equal keys and unequal expected
values (a raise is equal only to a raise of the same class) are one conflict.

Standard library and the project's own non-model modules only.
"""

from dataclasses import dataclass

from uroboros import histories, terms, values
from uroboros.brief import Brief, ExampleBlock, line_of
from uroboros.example_compiler import Compiled


@dataclass(frozen=True)
class Conflict:
    first: str
    second: str
    event: str
    detail: str


@dataclass(frozen=True)
class _Claim:
    block: str
    event: str
    key: tuple
    expected: object


def conflicts(compiled: tuple[Compiled, ...], brief: Brief) -> tuple[Conflict, ...]:
    blocks = {block.id: block for block in brief.examples}
    claims = [claim for item in compiled if item.history is not None for claim in _claims(item.block_id, item.history)]
    found: list[Conflict] = []
    for index, first in enumerate(claims):
        for second in claims[index + 1:]:
            if first.key == second.key and not _same(first.expected, second.expected):
                found.append(_conflict(first, second, blocks, brief.text))
    return tuple(found)


def _conflict(first: _Claim, second: _Claim, blocks: dict[str, ExampleBlock], text: str) -> Conflict:
    where = {block_id: line_of(text, blocks[block_id].start) for block_id in (first.block, second.block)}
    detail = (f"{first.block} (line {where[first.block]}) and {second.block} (line {where[second.block]}) "
              f"make the same calls and expect {_render(first.expected)} and {_render(second.expected)}")
    return Conflict(first.block, second.block, first.event, detail)


def _claims(block_id: str, history: histories.History) -> list[_Claim]:
    events = [call.event for call in history.calls]
    bound = _bound_positions(history)
    out: list[_Claim] = []
    for expect in history.expects:
        stated = _expected(expect, bound)
        if stated is None:
            continue
        upto = events.index(expect.event)
        out.append(_Claim(block_id, expect.event, _prefix_key(history, upto, bound), stated[0]))
    return out


def _expected(expect: histories.Expect, bound: dict[str, int]) -> tuple[object] | None:
    """The value an expectation states, boxed in a tuple (a value may be None), or a raise; None for any other claim."""
    if expect.kind == "raise":
        return (values.Raised(expect.exception or ""),)
    if expect.kind == "return" and isinstance(expect.term, terms.Lit):
        return (expect.term.value,)
    if expect.kind == "assert" and isinstance(expect.term, terms.Op) and expect.term.name == "eq" and len(expect.term.args) == 2:
        left, right = expect.term.args
        for role, lit in ((left, right), (right, left)):
            if isinstance(role, terms.Role) and role.name in bound and isinstance(lit, terms.Lit):
                return (lit.value,)
    return None


def _bound_positions(history: histories.History) -> dict[str, int]:
    """Each call result role -> the position of the call that bound it."""
    return {call.result: index for index, call in enumerate(history.calls) if call.result is not None}


def _prefix_key(history: histories.History, upto: int, bound: dict[str, int]) -> tuple:
    return tuple(_call_key(history, index, bound) for index in range(upto + 1))


def _call_key(history: histories.History, index: int, bound: dict[str, int]) -> tuple:
    call = history.calls[index]
    if call.receiver is None:
        receiver_class, receiver_at = None, None
    else:
        receiver_at = bound[call.receiver]
        receiver_class = history.calls[receiver_at].name
    args = tuple(_argument_key(arg, bound) for arg in call.args)
    kwargs = tuple((name, _argument_key(value, bound)) for name, value in sorted(call.kwargs, key=lambda pair: pair[0]))
    return (receiver_class, call.name, receiver_at, args, kwargs)


def _argument_key(arg: terms.Term, bound: dict[str, int]) -> object:
    if isinstance(arg, terms.Role) and arg.name in bound:
        return ("result of call", bound[arg.name])
    return arg


def _same(a: object, b: object) -> bool:
    try:
        return values.same(a, b)
    except ValueError:
        return False


def _render(expected: object) -> str:
    if values.is_raised(expected):
        return f"raise {expected.exception}"
    return repr(expected)

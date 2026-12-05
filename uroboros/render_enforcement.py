"""The move rendered as compiler enforcement (docs/BUILD_SPEC.md, L7, the render_enforcement.py row; docs/SEMANTIC_COMPUTER.md,
The controller, item 8, and What the writer sees; Communicating Determinism §6 and §9 item 8).

Rohan's words behind it. Prompt 284: "There should be no split between what the compiler enforces and what the writer is
told, they should be part of ONE loop." Prompts 270 and 258: the writer writes native Python; nothing here replaces it with
a grammar of Uroboros's own. This module is the theorem; render_request.py is the prompt. Both derive from one next_move.Move
(plus the module name and the Brief, for headers and declarations), never from the State: one derivation, N renderers. They
may differ in wording, never in content. The one rendering of a test as Python, histories_as_python, is used by both.

Frozen interface (L7, unit 8):
    Enforcement(slots, excluded, tests, pytest_source, step, refusals): frozen dataclass. slots are the open slots, what the compiler
        admits replies against. excluded is the realization keys the compiler refuses (python_compiler.realization_key of
        each excluded def text of the move). tests are what the observer runs. pytest_source is the same tests as one pytest
        module, for Detective's standing: `import pytest`, `import <module>`, then `def test_<n>():` for each test, n from 0
        in the move's order. step is the move's Step and refusals its compiler refusals, as the move holds them (lead's decision,
        2026-12-07: both renderings carry the same content; the consumer is the run record, which logs the enforcement with each
        request).
    enforce(move, module, brief) -> Enforcement.
    histories_as_python(move, module, brief) -> tuple[(test id, Python source), ...], one per test of the move, in order.
        An expression test: `result = <module>.<function>(<args>)` (a method: `obj = <module>.<Class>()` first, then the call
        on obj), then `assert <claim>`. The args are the probe's values: positional for positional-only and
        positional-or-keyword parameters in declared order, `name=value` for keyword-only ones. The claim is
        separators.claim of the obligation with the probe's values substituted, rendered by proposal_expr.render_term; the
        return role (the declared role that is no parameter) is the name of the result. A callable with no return role has
        a bare call. A history test: each call as `<module>.<name>(...)` (no receiver) or `<receiver>.<name>(...)`, bound to
        its result role when it has one, with the probe's values for the history's parameters; then each expectation of
        its event: an assert is `assert <term>`, a raise is a `with pytest.raises(<Class>):` around the call, a return is
        `assert <result role> == <value>`. A forbidden obligation's claim is rendered as it stands (it carries the not).

A term that no Python form can state (a state read at an event, a named relation) is a ValueError naming it, as the observer
does for the same terms; so is a return expectation on a call that binds no result role, and a probe that is neither
expression nor history. A move whose excluded text is not a def is a ValueError.

Not rendered, and not decided here: a float nan or inf in a probe's value renders by repr (`nan`, `inf`), as render_term does.

Standard library, and the package's own types.
"""

import ast
from dataclasses import dataclass

from uroboros import histories, obligations, observer, proposal_expr, python_compiler, separators, terms
from uroboros.brief import Brief, Callable, roles_for
from uroboros.next_move import Move, Step
from uroboros.python_compiler import Slot

_RESULT_LINE = "{result} = {call}"


@dataclass(frozen=True)
class Enforcement:
    slots: tuple[Slot, ...]
    excluded: frozenset[str]
    tests: tuple[observer.Test, ...]
    pytest_source: str
    step: Step | None
    refusals: tuple[tuple[tuple[str, ...], str, str], ...]


def enforce(move: Move, module: str, brief: Brief) -> Enforcement:
    sources = histories_as_python(move, module, brief)
    return Enforcement(move.slots, frozenset(_realization(text) for text in move.exclusions), move.tests,
                       _pytest_module(module, tuple(source for _id, source in sources)), move.step, move.refusals)


def histories_as_python(move: Move, module: str, brief: Brief) -> tuple[tuple[str, str], ...]:
    return tuple((test.id, _test_source(test, module, brief)) for test in move.tests)


# Exclusions.

def _realization(text: str) -> str:
    for node in ast.parse(text).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return python_compiler.realization_key(node)
    raise ValueError("an excluded realization is not a def")


# The pytest module.

def _pytest_module(module: str, sources: tuple[str, ...]) -> str:
    parts = [f"import pytest\nimport {module}\n"]
    parts.extend(_pytest_function(index, source) for index, source in enumerate(sources))
    return "\n\n".join(parts)


def _pytest_function(index: int, source: str) -> str:
    body = "\n".join(f"    {line}" for line in source.splitlines())
    return f"def test_{index}():\n{body}\n"


# One test as Python.

def _test_source(test: observer.Test, module: str, brief: Brief) -> str:
    if test.probe.kind == "expression" and isinstance(test.obligation, obligations.Obligation):
        return _expression_source(test, module, brief)
    if test.probe.kind == "history" and isinstance(test.obligation, obligations.HistoryObligation):
        return _history_source(test.obligation, test.probe, module)
    raise ValueError(f"no Python form for probe kind {test.probe.kind!r} on {type(test.obligation).__name__}")


def _term_text(term: terms.Term, mapping: dict[str, terms.Term]) -> str:
    """The Python text of a term with the probe's values substituted."""
    if terms.at_events(term):
        raise ValueError("a term reads a state at an event: no Python form")
    return proposal_expr.render_term(terms.substitute(term, mapping))


def _mapping(probe: separators.Probe) -> dict[str, terms.Term]:
    return {role: terms.Lit(value) for role, value in probe.assignment}


# An expression test.

def _expression_source(test: observer.Test, module: str, brief: Brief) -> str:
    probe = test.probe
    target = _callable(brief, probe.unit)
    if target.kind == "class":
        raise ValueError("a class is not an expression target; a constructor has no claim")
    mapping = _mapping(probe)
    returns = _return_role(brief, target)
    lines = _call_lines(target, module, returns, _arguments(target, probe))
    lines.append(f"assert {_term_text(separators.claim(test.obligation), mapping)}")  # type: ignore[arg-type]
    return "\n".join(lines)


def _callable(brief: Brief, path: tuple[str, ...]) -> Callable:
    for candidate in brief.declarations.callables:
        if candidate.path == path:
            return candidate
    raise ValueError(f"the probe's unit is not a declared callable: {path}")


def _return_role(brief: Brief, target: Callable) -> str | None:
    params = {param.name for param in target.params}
    returns = [role for role in roles_for(brief.declarations, target.path) if role not in params]
    return returns[0] if returns else None


def _arguments(target: Callable, probe: separators.Probe) -> str:
    given = dict(probe.assignment)
    positional = [repr(given[param.name]) for param in target.params if param.kind != "keyword_only" and param.name in given]
    keyword = [f"{param.name}={given[param.name]!r}" for param in target.params if param.kind == "keyword_only" and param.name in given]
    return ", ".join(positional + keyword)


def _call_lines(target: Callable, module: str, returns: str | None, arguments: str) -> list[str]:
    lines: list[str] = []
    if target.kind == "method":
        lines.append(f"obj = {module}.{target.path[1]}()")
        call = f"obj.{target.path[2]}({arguments})"
    else:
        call = f"{module}.{target.path[1]}({arguments})"
    lines.append(call if returns is None else _RESULT_LINE.format(result=returns, call=call))
    return lines


# A history test.

def _history_source(obligation: obligations.HistoryObligation, probe: separators.Probe, module: str) -> str:
    mapping = _mapping(probe)
    history = obligation.history
    lines: list[str] = []
    for call in history.calls:
        expects = [expect for expect in history.expects if expect.event == call.event]
        lines.extend(_event_lines(call, expects, module, mapping))
    return "\n".join(lines)


def _event_lines(call: histories.Call, expects: list[histories.Expect], module: str, mapping: dict[str, terms.Term]) -> list[str]:
    indent = ""
    lines: list[str] = []
    for expect in expects:
        if expect.kind == "raise":
            lines.append(f"{indent}with pytest.raises({expect.exception}):")
            indent += "    "
    lines.append(indent + _call_text(call, module, mapping))
    lines.extend(_expectation_line(call, expect, mapping) for expect in expects if expect.kind != "raise")
    return lines


def _call_text(call: histories.Call, module: str, mapping: dict[str, terms.Term]) -> str:
    owner = call.receiver if call.receiver is not None else module
    args = [_term_text(arg, mapping) for arg in call.args]
    args += [f"{name}={_term_text(value, mapping)}" for name, value in call.kwargs]
    text = f"{owner}.{call.name}({', '.join(args)})"
    return text if call.result is None else _RESULT_LINE.format(result=call.result, call=text)


def _expectation_line(call: histories.Call, expect: histories.Expect, mapping: dict[str, terms.Term]) -> str:
    assert expect.term is not None
    if expect.kind == "assert":
        return f"assert {_term_text(expect.term, mapping)}"
    if call.result is None:
        raise ValueError(f"a return expectation at {call.event} has no result role to compare")
    return f"assert {call.result} == {_term_text(expect.term, mapping)}"

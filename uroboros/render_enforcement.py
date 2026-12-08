"""The move rendered as compiler enforcement (docs/BUILD_SPEC.md, L7, the render_enforcement.py row; docs/SEMANTIC_COMPUTER.md,
The controller, item 8, and What the writer sees; Communicating Determinism §6 and §9 item 8).

Rohan's words behind it. Prompt 284: "There should be no split between what the compiler enforces and what the writer is
told, they should be part of ONE loop." Prompts 270 and 258: the writer writes native Python; nothing here replaces it with
a grammar of Uroboros's own. This module is the theorem; render_request.py is the prompt. Both derive from one next_move.Move
(plus the module name and the Brief, for headers and declarations), never from the State: one derivation, N renderers. They
may differ in wording, never in content. The one rendering of a test as Python, histories_as_python, is used by both.

Frozen interface (L7, unit 8):
    Enforcement(slots, excluded, tests, pytest_source, step, refusals, words): frozen dataclass. slots are the open slots, what the compiler
        admits replies against. excluded is the realization keys the compiler refuses (python_compiler.realization_key of
        each excluded def text of the move). tests are what the observer runs. pytest_source is the same tests as one pytest
        module, for Detective's standing: `import pytest`, `import <module>`, then `def test_<n>():` for each test, n from 0
        in the move's order. step is the move's Step and refusals its compiler refusals, as the move holds them (lead's decision,
        2026-12-05: both renderings carry the same content; the consumer is the run record, which logs the enforcement with each
        request).
    enforce(move, module, brief) -> Enforcement.
    realization(text) -> str: the python_compiler.realization_key of the first def in the text; ValueError when the text holds no
        def. Public so that the run loop can key a move's excluded def texts (renamed from _realization; no change of behaviour).
    python_value(value) -> str: a value as Python text: repr, except that a non-finite float is `float('nan')`, `float('inf')` or
        `float('-inf')`, also inside a list, tuple, set, frozenset or dict (lead's decision, 2026-12-05). Every value this module
        renders goes through it: the probe's arguments, and each literal of a claim or expectation term (so render_request, which
        shows only histories_as_python, shows the same text).
    histories_as_python(move, module, brief) -> tuple[(test id, Python source), ...], one per test of the move, in order.
        An expression test: `result = <module>.<function>(<args>)` (a method: `obj = <module>.<Class>()` first, then the call
        on obj), then `assert <claim>`. The args are the probe's values: positional for positional-only and
        positional-or-keyword parameters in declared order, `name=value` for keyword-only ones. The claim is
        separators.claim of the obligation with the probe's values substituted, rendered by proposal_expr.render_term, except
        that where the applicability, evaluated at the probe's literal inputs, is decided True the check is the body alone
        (not(body) when forbidden), with no implication (the lead's decision: both renderings use this one derivation); the
        return role (the declared role that is no parameter) is the name of the result. A callable with no return role has
        a bare call. A history test: each call as `<module>.<name>(...)` (no receiver) or `<receiver>.<name>(...)`, bound to
        its result role when it has one, with the probe's values for the history's parameters; then each expectation of
        its event: an assert is `assert <term>`, a raise is a `with pytest.raises(<Class>):` around the call, a return is
        `assert <result role> == <value>`. A forbidden obligation's claim is rendered as it stands (it carries the not).
    words (2C unit 22): brief.text verbatim, prose and examples. Read-only: nothing enforces it; the request shows it beside
        the checks, and the compiler reads none of its prose.

A term that no Python form can state (a state read at an event, a named relation) is a ValueError naming it, as the observer
does for the same terms; so is a return expectation on a call that binds no result role, and a probe that is neither
expression nor history. A move whose excluded text is not a def is a ValueError.

Standard library, and the package's own types.
"""

import ast
import math
from dataclasses import dataclass

from uroboros import histories, obligations, observer, proposal_expr, python_compiler, separators, terms
from uroboros.brief import Brief, Callable, roles_for
from uroboros.evaluate import evaluate
from uroboros.next_move import Move, Step
from uroboros.operators import term_sites
from uroboros.python_compiler import Slot
from uroboros.values import Raised

_RESULT_LINE = "{result} = {call}"


@dataclass(frozen=True)
class Enforcement:
    slots: tuple[Slot, ...]
    excluded: frozenset[str]
    tests: tuple[observer.Test, ...]
    pytest_source: str
    step: Step | None
    refusals: tuple[tuple[tuple[str, ...], str, str], ...]
    words: str


def enforce(move: Move, module: str, brief: Brief) -> Enforcement:
    sources = histories_as_python(move, module, brief)
    return Enforcement(move.slots, frozenset(realization(text) for text in move.exclusions), move.tests,
                       _pytest_module(module, tuple(source for _id, source in sources)), move.step, move.refusals, brief.text)


def histories_as_python(move: Move, module: str, brief: Brief) -> tuple[tuple[str, str], ...]:
    return tuple((test.id, _test_source(test, module, brief)) for test in move.tests)


# Exclusions.

def realization(text: str) -> str:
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
    return proposal_expr.render_term(_pythonic(terms.substitute(term, mapping)))


# Values as Python.

def python_value(value: object) -> str:
    if not _non_finite(value):
        return repr(value)
    if isinstance(value, float):
        return f"float({repr(str(value))})"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{python_value(k)}: {python_value(v)}" for k, v in value.items()) + "}"
    if isinstance(value, (set, frozenset)):
        inner = "{" + ", ".join(python_value(item) for item in value) + "}"
        return inner if isinstance(value, set) else f"frozenset({inner})"
    items = [python_value(item) for item in value]  # type: ignore[attr-defined]
    if isinstance(value, tuple):
        return "(" + ", ".join(items) + ("," if len(items) == 1 else "") + ")"
    return "[" + ", ".join(items) + "]"


def _non_finite(value: object) -> bool:
    if isinstance(value, float):
        return not math.isfinite(value)
    if isinstance(value, dict):
        return any(_non_finite(k) or _non_finite(v) for k, v in value.items())
    if isinstance(value, (list, tuple, set, frozenset)):
        return any(_non_finite(item) for item in value)
    return False


def _pythonic(term: terms.Term) -> terms.Term:
    """The term with each literal that repr cannot write as Python replaced by a role named for its Python text, which
    render_term writes as that name."""
    if isinstance(term, terms.Lit):
        return terms.Role(python_value(term.value), "") if _non_finite(term.value) else term
    if isinstance(term, terms.Op):
        return terms.Op(term.name, tuple(_pythonic(arg) for arg in term.args))
    if isinstance(term, terms.Apply):
        return terms.Apply(term.relation, tuple(_pythonic(arg) for arg in term.args))
    if isinstance(term, terms.Quant):
        return terms.Quant(term.kind, term.binder, term.domain, _pythonic(term.body))
    if isinstance(term, terms.Comp):
        return terms.Comp(term.kind, term.binder, _pythonic(term.source), _pythonic(term.body))
    return term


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
    arguments = _arguments(target, probe)
    claim = _checked_claim(test.obligation, probe)  # type: ignore[arg-type]
    shape = _raise_shape(claim)
    if shape is not None:
        return _raise_source(target, module, arguments, shape)
    lines = _call_lines(target, module, returns, arguments)
    lines.append(f"assert {_term_text(claim, mapping)}")
    return "\n".join(lines)


def _checked_claim(ob: obligations.Obligation, probe: separators.Probe) -> terms.Term:
    """The claim the check asserts. Where the applicability, evaluated at the probe's literal inputs, is decided True,
    the check is the body alone (the sign's body: not(body) when forbidden), with no implication to reason through (the
    lead's decision: the writer's reply was incomplete on `(not (...)) or (...)`); else the full claim."""
    if ob.sign in ("required", "forbidden") and evaluate(ob.applicability, dict(probe.assignment)) is True:
        return ob.body if ob.sign == "required" else terms.Op("not", (ob.body,))
    return separators.claim(ob)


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
    positional = [python_value(given[param.name]) for param in target.params if param.kind != "keyword_only" and param.name in given]
    keyword = [f"{param.name}={python_value(given[param.name])}" for param in target.params if param.kind == "keyword_only" and param.name in given]
    return ", ".join(positional + keyword)


def _setup_and_call(target: Callable, module: str, arguments: str) -> tuple[list[str], str]:
    """The lines that build the object a method is called on, and the call itself."""
    if target.kind == "method":
        return [f"obj = {module}.{target.path[1]}()"], f"obj.{target.path[2]}({arguments})"
    return [], f"{module}.{target.path[1]}({arguments})"


def _call_lines(target: Callable, module: str, returns: str | None, arguments: str) -> list[str]:
    setup, call = _setup_and_call(target, module, arguments)
    return setup + [call if returns is None else _RESULT_LINE.format(result=returns, call=call)]


# A raise in a claim (S15, S16): the call's outcome is compared with a Raised, and the test asserts it raises (with
# pytest.raises) or does not raise the class (try, except, and pytest.fail).

def _raised_operand(term: terms.Op) -> str | None:
    """The exception a comparison of a role with a Raised literal names, in either order; None otherwise."""
    if len(term.args) != 2:
        return None
    for role, literal in (term.args, term.args[::-1]):
        if isinstance(role, terms.Role) and isinstance(literal, terms.Lit) and isinstance(literal.value, Raised):
            return literal.value.exception
    return None


def _names_raise(term: terms.Term) -> bool:
    return any(isinstance(sub, terms.Lit) and isinstance(sub.value, Raised) for _path, sub in term_sites(term))


def _raise_shape(claim: terms.Term) -> tuple[str, str] | None:
    """("raises", E) for result == raises(E); ("not", E) for result != raises(E) or not(result == raises(E)); None when
    the claim names no raise; ValueError for any other shape that names one."""
    if not _names_raise(claim):
        return None
    if isinstance(claim, terms.Op):
        if claim.name == "eq" and (exception := _raised_operand(claim)) is not None:
            return "raises", exception
        if claim.name == "ne" and (exception := _raised_operand(claim)) is not None:
            return "not", exception
        if claim.name == "not" and len(claim.args) == 1:
            inner = claim.args[0]
            if isinstance(inner, terms.Op) and inner.name == "eq" and (exception := _raised_operand(inner)) is not None:
                return "not", exception
    raise ValueError(f"a raise in this claim has no Python form: {proposal_expr.render_term(claim)}")


def _raise_source(target: Callable, module: str, arguments: str, shape: tuple[str, str]) -> str:
    setup, call = _setup_and_call(target, module, arguments)
    kind, exception = shape
    if kind == "raises":
        return "\n".join(setup + [f"with pytest.raises({exception}):", f"    {call}"])
    return "\n".join(setup + ["try:", f"    {call}", f"except {exception}:", f'    pytest.fail("the call raised {exception}")'])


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

"""The renderers of a proposed obligation as Python-shaped text (docs/BUILD_SPEC.md, L2; Phase 2L unit 15 retired the per-span
reviewer, the abstention check and their prompts: the module keeps the rendering that other modules import).

Frozen interface:
    input_names(brief, obligation) -> tuple: the declared parameter names of the obligation's scope callable.
    render_proposal(obligation, inputs=()) -> str: the proposal as Python-shaped text. An Obligation gives lines "sign:",
        "scope:" (dotted path, " at <event>" when anchored), "when:" (omitted when the applicability is Lit(True)) and
        "body:", or "raises: E" in place of "body:" when the body is eq(result role, raises(E)) (S18). An Obligation that is a precondition over inputs (obligations.is_precondition, with inputs) instead
        gives "scope:", "when:" (as ordinary), "assumes:" (its body, negated when forbidden) and the line that says it is an assumption about the inputs, with no
        sign. A HistoryObligation gives "sign:", "scope:", the history as straight-line Python, then "grounding:"
        with one line per role "<role> = <witness value>", and a line that says each role stands for any value of its
        sort, so the history is read for all such values.
    history_lines(history) -> list[str]: the history as straight-line Python.

Standard library only.
"""

from uroboros import histories, obligations
from uroboros.brief import Brief
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised
from uroboros.proposal_expr import render_term


def input_names(brief: Brief, obligation) -> tuple[str, ...]:
    """The declared parameter names of the callable the obligation's scope is, in declaration order: the inputs that a
    precondition may constrain. () when the scope is not a declared callable."""
    path = tuple(obligation.scope.unit.path)
    for declared in brief.declarations.callables:
        if declared.path == path:
            return tuple(param.name for param in declared.params)
    return ()


def render_proposal(obligation: obligations.Obligation | obligations.HistoryObligation, inputs=()) -> str:
    if isinstance(obligation, obligations.HistoryObligation):
        return _render_history(obligation)
    if obligations.is_precondition(obligation, inputs):
        return _render_precondition(obligation)
    lines = [f"sign: {obligation.sign}", f"scope: {_scope_text(obligation)}"]
    if obligation.applicability != Lit(True):
        lines.append(f"when: {render_term(obligation.applicability)}")
    raised = _raised_name(obligation.body)
    lines.append(f"raises: {raised}" if raised is not None else f"body: {render_term(obligation.body)}")
    return "\n".join(lines)


def _raised_name(body) -> str | None:
    """The exception of a body that is eq(result role, raises(E)) (S18), else None: it is shown as raises: E."""
    if not (isinstance(body, Op) and body.name == "eq" and len(body.args) == 2):
        return None
    for role, literal in (body.args, body.args[::-1]):
        if isinstance(role, Role) and isinstance(literal, Lit) and isinstance(literal.value, Raised):
            return literal.value.exception
    return None


def _scope_text(obligation) -> str:
    path = ".".join(obligation.scope.unit.path)
    if obligation.scope.event is None:
        return path
    return f"{path} at {obligation.scope.event}"


def _render_precondition(obligation: obligations.Obligation) -> str:
    """A precondition is an assumption about the inputs, not a demand on the function: no sign. Its applicability is
    shown as when (omitted when it is Lit(True)), and the assumption is the body, negated for a forbidden one."""
    assumed = obligation.body if obligation.sign == "required" else Op("not", (obligation.body,))
    lines = [f"scope: {_scope_text(obligation)}"]
    if obligation.applicability != Lit(True):
        lines.append(f"when: {render_term(obligation.applicability)}")
    lines.append(f"assumes: {render_term(assumed)}")
    lines.append("(an assumption about the inputs: the function is never called where it is false)")
    return "\n".join(lines)


def _render_history(obligation: obligations.HistoryObligation) -> str:
    lines = [f"sign: {obligation.sign}", f"scope: {_scope_text(obligation)}", "history:"]
    lines.extend(history_lines(obligation.history))
    lines.append("grounding:")
    lines.extend(f"{role} = {value!r}" for role, value in obligation.grounding)
    lines.append("each role stands for any value of its sort; the history is read for all such values.")
    return "\n".join(lines)


def history_lines(history: histories.History) -> list[str]:
    lines: list[str] = []
    for call in history.calls:
        expects = [expect for expect in history.expects if expect.event == call.event]
        indent = ""
        for expect in expects:
            if expect.kind == "raise":
                lines.append(f"{indent}with raises({expect.exception}):")
                indent += "    "
        lines.append(indent + _call_text(call))
        for expect in expects:
            if expect.kind == "assert" and expect.term is not None:
                lines.append(f"assert {render_term(expect.term)}")
            elif expect.kind == "return":
                raise ValueError("a return expectation has no Python form in the history subset")
    return lines


def _call_text(call: histories.Call) -> str:
    args = [render_term(arg) for arg in call.args]
    args += [f"{name}={render_term(value)}" for name, value in call.kwargs]
    target = f"{call.receiver}.{call.name}" if call.receiver is not None else call.name
    text = f"{target}({', '.join(args)})"
    return text if call.result is None else f"{call.result} = {text}"

"""The reviewer: a fresh call that judges whether one proposed obligation says what its sentence says (docs/RULINGS,
2026-12-04 approval of the L2 reviewer; docs/BUILD_SPEC.md, L2).

Frozen interface (L2, part 2):
    ReviewResult(source, code, reason, reply): frozen dataclass. source is "reviewer" for a verdict (code "confirmed",
        "dissent" or "abstained", with a one-sentence reason) or "writer" on an instrument fault (code is the model
        client's writer code). reason is "" on a fault.
    input_names(brief, obligation) -> tuple: the declared parameter names of the obligation's scope callable.
    render_proposal(obligation, inputs=()) -> str: the proposal as Python-shaped text. An Obligation gives lines "sign:",
        "scope:" (dotted path, " at <event>" when anchored), "when:" (omitted when the applicability is Lit(True)) and
        "body:", or "raises: E" in place of "body:" when the body is eq(result role, raises(E)) (S18). An Obligation that is a precondition over inputs (obligations.is_precondition, with inputs) instead
        gives "scope:", "when:" (as ordinary), "assumes:" (its body, negated when forbidden) and the line that says it is an assumption about the inputs, with no
        sign. A HistoryObligation gives "sign:", "scope:", the history as straight-line Python, then "grounding:"
        with one line per role "<role> = <witness value>", and a line that says each role stands for any value of its
        sort, so the history is read for all such values.
    example_turns() -> list[dict]: the two fixed example pairs before the real user message: area over width and height, confirmed;
        remaining over total and used, subtracted the other way, dissent.
    review_messages(brief, span, obligation, gse=None) -> list[dict]: a fresh conversation: the system message, the example pairs, then
        the user message. The user message holds only the span
        text, the declarations as Python headers and render_proposal(obligation, input_names(...)). It never holds the reader's messages
        or reply. GSE is a cross-check for the reviewer (BUILD_SPEC, Codes and wiring): when gse_disagrees (GSE recovered a
        Conditional, a structured result with a proposition of kind "Conditional", and the proposal is an expression
        obligation whose applicability is Lit(True)) the message ends with GSE_CONDITION_LINE, "A structural reader found a
        condition in this sentence; the proposal states none." Nothing else is a disagreement: a result with no Conditional
        is not evidence of no condition, and unread and partial carry no evidence (the lead's decision).
    review_schema() -> dict: the JSON schema for the Ollama format field, required "verdict" and "reason".
    abstention_messages(brief, span) -> list[dict]: a reader's abstention is a proposal ("this sentence states no requirement on the
        code") and is checked (Rohan, 2026-12-05: "anything that the small agent does should be checked"; the lead's decision). The
        check is a direct question as its own fresh call: ABSTENTION_SYSTEM, then the sentence and the declarations; no example turns.
        The held-out evaluation (BUILD_SPEC) rejected asking the reviewer to judge the proposal.
    review_abstention(brief, span, *, num_predict, timeout, chat=model_client.chat) -> ReviewResult. The reply is {answer, reason}
        (abstention_schema): yes is dissent, no is confirmed, unsure is abstained; a fault or a malformed reply as in review.
    review(brief, span, obligation, *, num_predict, timeout, gse=None, chat=model_client.chat) -> ReviewResult. A reply that is
        not "replied" is a writer fault. A reply that is not valid JSON of the schema's shape is an instrument fault:
        source "writer", code "unavailable".

Standard library only.
"""

import json
from dataclasses import dataclass
from typing import NamedTuple

from uroboros import histories, model_client, obligations
from uroboros.brief import Brief, Span
from uroboros.gse_reader import GseResult
from uroboros.reader import declaration_headers
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised
from uroboros.proposal_expr import render_term

VERDICTS: tuple[str, ...] = ("confirmed", "dissent", "abstained")

_SYSTEM = (
    "The sentence is the authority. Never judge whether the sentence is a good or correct requirement; judge only "
    "whether the proposal says what the sentence says. "
    "Read the proposal line by line. "
    "Answer dissent when any line states something the sentence does not say, when the sentence states something "
    "that no line covers, or when a line contradicts the sentence, including a sign that differs from the sentence's. "
    "Answer confirmed when every line says what the sentence says and no part of the sentence is left uncovered. "
    "Answer abstained if you cannot decide. "
    "Name the line that decides the verdict in one sentence of reason."
)

ABSTENTION_SYSTEM = (
    "You read one sentence from a request for Python code. Decide one thing: does the sentence state anything the code must do "
    "or must not do \u2014 a value it returns, a condition it checks, an error it raises, a change it makes, a limit it keeps? "
    "Answer yes if it does. Answer no if the sentence only describes background, purpose, history, users or the kind of data, "
    "and states nothing the code itself must do. Answer unsure if you cannot decide. Give one sentence of reason."
)
_ANSWERS = {"yes": "dissent", "no": "confirmed", "unsure": "abstained"}


@dataclass(frozen=True)
class ReviewResult:
    source: str
    code: str
    reason: str
    reply: model_client.Reply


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


GSE_CONDITION_LINE = "A structural reader found a condition in this sentence; the proposal states none."


def gse_disagrees(obligation, gse: GseResult | None) -> bool:
    """GSE's structure disagrees with the proposal when GSE recovered a Conditional (a structured result with a
    proposition of kind "Conditional") and the proposal is an expression obligation whose applicability is Lit(True). A
    result with no Conditional is not evidence of no condition, and unread and partial carry no evidence: nothing else is
    a disagreement (the lead's decision; the source table: GSE can establish the structure it recovers, not the sign)."""
    if gse is None or gse.code != "structured" or not isinstance(obligation, obligations.Obligation):
        return False
    return obligation.applicability == Lit(True) and any(p.get("kind") == "Conditional" for p in gse.propositions)


class _Example(NamedTuple):
    module: str
    source: str
    sentence: str
    scope: str
    body: str
    verdict: dict[str, str]


_EXAMPLES: tuple[_Example, ...] = (
    _Example("g", "def area(width: int, height: int) -> int: ...\n", "area returns width times height.", "g.area",
             "result == width * height",
             {"verdict": "confirmed",
              "reason": "The result equals width times height, which is what the sentence says area returns."}),
    _Example("h", "def remaining(total: int, used: int) -> int: ...\n", "remaining returns total minus used.", "h.remaining",
             "result == used - total",
             {"verdict": "dissent",
              "reason": "The sentence says total minus used; the proposal subtracts in the other order."}),
)


def example_turns() -> list[dict]:
    """The fixed worked examples, each a prior user/assistant pair (the lead's decision, 2026-12-05; Rohan: "Yes, approved"): a
    confirmation (area) and a dissent (remaining, subtracted in the other order). Each user message is built by review_messages'
    own rendering over a function of no tested brief. The reviewer stays a fresh call: nothing of the run is in them."""
    from uroboros.brief import read_brief
    from uroboros.checker import Entry, check

    turns: list[dict] = []
    for example in _EXAMPLES:
        brief = read_brief(example.sentence, example.module, example.source)
        obligation = check(Entry("s1", "required", example.scope, None, "expr", example.body, None), brief, 1).obligation
        turns.append({"role": "user", "content": _user_message(brief, brief.spans[0], obligation, None)})
        turns.append({"role": "assistant", "content": json.dumps(example.verdict)})
    return turns


def review_messages(brief: Brief, span: Span, obligation, gse: GseResult | None = None) -> list[dict]:
    return [{"role": "system", "content": _SYSTEM}, *example_turns(),
            {"role": "user", "content": _user_message(brief, span, obligation, gse)}]


def abstention_messages(brief: Brief, span: Span) -> list[dict]:
    """The question put as its own fresh call, no example turns (lead's decision, from the held-out evaluation)."""
    user = f"Sentence:\n{span.text}\n\nDeclarations:\n```python\n{declaration_headers(brief.declarations)}\n```"
    return [{"role": "system", "content": ABSTENTION_SYSTEM}, {"role": "user", "content": user}]


def abstention_schema() -> dict:
    return {
        "type": "object",
        "properties": {"answer": {"type": "string", "enum": list(_ANSWERS)}, "reason": {"type": "string"}},
        "required": ["answer", "reason"],
    }


def _user_message(brief: Brief, span: Span, obligation, gse: GseResult | None) -> str:
    parts = [
        f"Sentence:\n{span.text}",
        f"Declarations:\n```python\n{declaration_headers(brief.declarations)}\n```",
        f"Proposed obligation:\n{render_proposal(obligation, input_names(brief, obligation))}",
    ]
    if gse_disagrees(obligation, gse):
        parts.append(GSE_CONDITION_LINE)
    return "\n\n".join(parts)


def review_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "verdict": {"type": "string", "enum": list(VERDICTS)},
            "reason": {"type": "string"},
        },
        "required": ["verdict", "reason"],
    }


def review(brief: Brief, span: Span, obligation, *, num_predict: int, timeout: float, gse: GseResult | None = None,
           chat=model_client.chat) -> ReviewResult:
    return _verdict(chat(review_messages(brief, span, obligation, gse), num_predict=num_predict, timeout=timeout,
                         format=review_schema(), think=False))


def review_abstention(brief: Brief, span: Span, *, num_predict: int, timeout: float, chat=model_client.chat) -> ReviewResult:
    """yes (the sentence states a requirement) is dissent from the abstention, no is confirmed, unsure is abstained."""
    reply = chat(abstention_messages(brief, span), num_predict=num_predict, timeout=timeout, format=abstention_schema(),
                 think=False)
    if reply.code != "replied":
        return ReviewResult("writer", reply.code, "", reply)
    try:
        data = json.loads(reply.text)
    except ValueError:
        data = None
    answer = data.get("answer") if isinstance(data, dict) else None
    reason = data.get("reason") if isinstance(data, dict) else None
    if answer not in _ANSWERS or not isinstance(reason, str):
        return ReviewResult("writer", "unavailable", "", reply)
    return ReviewResult("reviewer", _ANSWERS[answer], reason, reply)


def _verdict(reply: model_client.Reply) -> ReviewResult:
    if reply.code != "replied":
        return ReviewResult("writer", reply.code, "", reply)
    verdict = _parse_reply(reply.text)
    if verdict is None:
        return ReviewResult("writer", "unavailable", "", reply)
    code, reason = verdict
    return ReviewResult("reviewer", code, reason, reply)


def _parse_reply(text: str) -> tuple[str, str] | None:
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    verdict, reason = data.get("verdict"), data.get("reason")
    if verdict not in VERDICTS or not isinstance(reason, str):
        return None
    return verdict, reason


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

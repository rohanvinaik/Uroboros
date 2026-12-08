"""A unit's obligations in plain English, for the unit's confirmer (docs/BUILD_SPEC.md, 2C unit 17).

One derivation, N renderers (Communicating Determinism, section 9 item 8): review.render_proposal is the renderer for the per-span
reviewer; this module is the renderer for the unit's confirmer. They differ in wording, never in what an obligation says.

Frozen interface (pure, 2C unit 17):
    GLOSSARY: the fixed glossary lines.
    Line(id, obligation_ids, start, end): frozen; id "L1", "L2", ...; the offsets of the numbered line in Restatement.text.
    Restatement(unit, text, lines, digest): frozen; digest is the sha256 hex of text.
    unit_key(obligation) -> str: the scope path cut to its first two names, dotted (a module-scope obligation: the module).
    words(term, result=None) -> str: a term in English; result is the callable's result role (None when there is none).
    restate(unit, obligations, brief, values_of_unit=()) -> Restatement.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from uroboros import histories, obligations, op_outcome, proposal_expr, review, terms, values
from uroboros.brief import Brief, Declarations, roles_for
from uroboros.reader import declaration_headers

GLOSSARY: tuple[str, ...] = (
    '- A statement says something only for calls where its "where" part holds. For other calls it says nothing.',
    '- "must hold" is required: a result that violates it is wrong. "must never hold" is forbidden. "may hold" is permitted: '
    'the brief allows it and it requires nothing. "left undecided" is the brief\'s own doubt: it requires nothing.',
    '- "Assumes" is a condition on the inputs that the brief takes for granted. Calls outside it are not decided.',
    '- "result" is the value the call returns.',
    '- "the call raises E" is that the call ends by raising an exception of class E, so that it returns nothing. A statement that '
    'only bounds "result" (such as "result is at least 0") says nothing of a call that raises.',
    '- "<role> as of <event>" is the value of a role at that point of a sequence of calls.',
)
GLOSSARY_HEAD = "Glossary of this restatement's own terms (what the system means by them; not guidance on reading any brief):"
STATEMENTS_HEAD = "Statements, each followed by the brief's own words:"
NO_STATEMENTS = "There are no statements."
CLOSING = "Nothing else is decided. Where no statement applies, the brief is read as saying nothing."

_INFIX = {
    "add": "plus", "sub": "minus", "mul": "times", "truediv": "divided by", "floordiv": "divided by and rounded down",
    "mod": "modulo", "eq": "equals", "ne": "differs from", "lt": "is less than", "le": "is at most", "gt": "is greater than",
    "ge": "is at least", "in": "is among", "not_in": "is not among", "and": "and", "or": "or",
}
# The state operators (Phase 2M, unit 2): put(m, k, v), delete(c, x), adjoin(s, x), append(q, x), tail(q).
_STATE_WORDS = {
    "put": "{0} with {2} stored under {1}", "delete": "{0} without {1}", "adjoin": "{0} with {1} added",
    "append": "{0} with {1} added at the end", "tail": "{0} without its first item",
}
_CALLS = {
    "len": "the length of {0}", "abs": "the absolute value of {0}", "sum": "the sum of {0}",
    "sorted": "{0} in order", "distinct": "the distinct values of {0}",
    "trunc": "the integer part of {0}",
    # all and any over a sequence of Booleans (Phase 2M, unit 3): the wording is the lead's decision, 2026-12-08.
    "all": "every element of {0} holds", "any": "some element of {0} holds",
}


@dataclass(frozen=True)
class Line:
    id: str
    obligation_ids: tuple[str, ...]
    start: int
    end: int


@dataclass(frozen=True)
class Restatement:
    unit: str
    text: str
    lines: tuple[Line, ...]
    digest: str


def digest_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def unit_key(obligation) -> str:
    """The scope path cut to its first two names, dotted: m.f, m.C (for m.C.push), m (a module-scope obligation)."""
    return ".".join(obligation.scope.unit.path[:2])


def words(term: terms.Term, result: str | None = None) -> str:
    """The term in English. The outermost parentheses are not written; each nested binary, comparison or boolean sub-term is.
    A comparison of `result` with a Raised literal reads as a raise (either order); a Raised literal compared with any other
    role reads as a raise of its class (the same rule as op_outcome: the result role is the callable's last role)."""
    return _words(term, nested=False, result=result)


def _words(term: terms.Term, nested: bool, result: str | None) -> str:
    if isinstance(term, terms.Lit):
        if values.is_raised(term.value):
            return f"a raise of {term.value.exception}"
        return repr(term.value)
    if isinstance(term, terms.Role):
        return term.name
    if isinstance(term, terms.Var):
        return term.name
    if isinstance(term, terms.AtEvent):
        if term.event in ("before", "after"):
            return f"the {term.role} {term.event} the call"
        return f"{term.role} as of {term.event}"
    if isinstance(term, terms.Quant):
        word = "every" if term.kind == "all" else "some"
        return f"{word} {term.binder} in {term.domain}: {_words(term.body, nested=False, result=result)}"
    if isinstance(term, terms.Apply):
        return f"{term.relation}({', '.join(_words(arg, nested=False, result=result) for arg in term.args)})"
    if isinstance(term, terms.Comp):
        source, body = _words(term.source, nested=False, result=result), _words(term.body, nested=False, result=result)
        if term.kind == "filter":
            return f"the items of {source} for which {body}"
        return f"{body} for each item of {source}"
    text = _op_words(term, result)
    if nested and (term.name in _INFIX or term.name in ("eq", "ne")):
        return f"({text})"
    return text


def _op_words(term: terms.Op, result: str | None) -> str:
    name, args = term.name, term.args
    if name in ("eq", "ne") and len(args) == 2:
        raised = _raise_comparison(name, args, result)
        if raised is not None:
            return raised
    if name in ("and", "or"):
        return f" {_INFIX[name]} ".join(_words(arg, nested=True, result=result) for arg in args)
    if name in _INFIX:
        left, right = (_words(arg, nested=True, result=result) for arg in args)
        return f"{left} {_INFIX[name]} {right}"
    if name == "neg":
        return f"minus {_words(args[0], nested=True, result=result)}"
    if name == "not":
        return f"not {_words(args[0], nested=True, result=result)}"
    if name in _STATE_WORDS:
        return _STATE_WORDS[name].format(*(_words(arg, nested=True, result=result) for arg in args))
    if name == "ifelse":
        test, then, other = (_words(arg, nested=True, result=result) for arg in args)
        return f"if {test} then {then} otherwise {other}"
    if name == "getitem":
        return f"element {_words(args[1], nested=True, result=result)} of {_words(args[0], nested=True, result=result)}"
    if name in _CALLS:
        return _CALLS[name].format(_words(args[0], nested=True, result=result))
    if name == "min":
        return "the smallest of " + ", ".join(_words(arg, nested=True, result=result) for arg in args)
    if name == "max":
        return "the largest of " + ", ".join(_words(arg, nested=True, result=result) for arg in args)
    if name == "round":
        head = f"{_words(args[0], nested=True, result=result)} rounded"
        return head if len(args) == 1 else f"{head} (to {_words(args[1], nested=True, result=result)} places)"
    raise ValueError(f"no words for the operator {name}")


def _raise_comparison(name: str, args: tuple, result: str | None) -> str | None:
    """`the call raises E` (eq) and `the call does not raise E` (ne) for the result role compared with a Raised literal, either
    order. Any other role compared with a Raised literal reads through the generic rules (a raise of E)."""
    if result is None:
        return None
    for role, literal in (args, args[::-1]):
        if isinstance(role, terms.Role) and role.name == result and isinstance(literal, terms.Lit) and values.is_raised(literal.value):
            exception = literal.value.exception
            return f"the call raises {exception}" if name == "eq" else f"the call does not raise {exception}"
    return None


def restate(unit: str, obligations_of_unit: tuple, brief: Brief, values_of_unit: tuple = ()) -> Restatement:
    """values_of_unit (Phase 2M, unit 16): the unit's abstract values, known or proposed, each a numbered statement of what an instance
    holds, before the obligations; the confirmer confirms them with the unit (a proposed value is promoted by that confirmation). A
    statement is the same whatever the value's status, so promoting it does not change the digest. An obligation with authority
    frame_default is never rendered (_statement gives it none: it is no reading of the brief)."""
    statements = [(value.id, f"{_value_statement(value)} The brief: {_value_clause(brief, value)}") for value in values_of_unit]
    for ob in obligations_of_unit:
        statement = _statement(ob, brief)
        if statement is not None:
            statements.append((ob.id, f"{statement} The brief: {_clause(brief, ob)}"))
    numbered = [f"{n}. [{ident}] {text}" for n, (ident, text) in enumerate(statements, 1)]
    head = [f"Callable: {unit}", _declared(brief, unit), GLOSSARY_HEAD, *GLOSSARY, STATEMENTS_HEAD]
    body = numbered if numbered else [NO_STATEMENTS]
    out = head + body + [CLOSING]
    text = "\n".join(out)
    lines = []
    offset = sum(len(line) + 1 for line in out[: len(head)])
    for n, (ident, _text) in enumerate(statements, 1):
        start, end = offset, offset + len(numbered[n - 1])
        lines.append(Line(f"L{n}", (ident,), start, end))
        offset = end + 1
    return Restatement(unit, text, tuple(lines), digest_of(text))


_VALUE_WORDS = {"map": "a map from {0} keys to {1} values", "set": "a set of {0}", "sequence": "a sequence of {0}",
                "counter": "a counter (an int)", "scalar": "a single {0}"}


def _value_statement(value) -> str:
    """What an instance of the class holds: one clause for each role, by its abstract sort."""
    held = "; ".join(f"{role.name}, {_VALUE_WORDS[role.abstract].format(*role.element_sorts)}" for role in value.roles)
    return f"An instance of {'.'.join(value.unit)} holds {held}."


def _value_clause(brief: Brief, value) -> str:
    span = value.provenance.span
    if span is None:
        return json.dumps("declared in the declarations", ensure_ascii=False)
    return json.dumps(re.sub(r"\s+", " ", brief.text[span[0]:span[1]]), ensure_ascii=False)


def _declared(brief: Brief, unit: str) -> str:
    """`Declared:` and the header of each declared callable of the unit, one per line; for the module, its name."""
    path = tuple(unit.split("."))
    if len(path) == 1:
        return f"Declared:\n{brief.declarations.module}"
    selected = tuple(c for c in brief.declarations.callables if c.path[:2] == path[:2])
    headers = declaration_headers(Declarations(brief.declarations.module, selected))
    return f"Declared:\n{headers}"


def _clause(brief: Brief, ob) -> str:
    start, end = ob.provenance.span
    return json.dumps(re.sub(r"\s+", " ", brief.text[start:end]), ensure_ascii=False)


def result_role_of_scope(brief: Brief, path: tuple[str, ...]) -> str | None:
    """The result role of the declared callable at this path (op_outcome's rule), or None when it is not a declared callable
    or has no declared return (a module-scope or a class-scope obligation)."""
    if not any(c.path == path for c in brief.declarations.callables):
        return None
    return op_outcome.result_role_of(roles_for(brief.declarations, path))


def _statement(ob, brief: Brief) -> str | None:
    if ob.provenance.authority != "brief" or ob.provenance.span is None:
        return None
    scope = ".".join(ob.scope.unit.path)
    result = result_role_of_scope(brief, tuple(ob.scope.unit.path))
    if isinstance(ob, obligations.HistoryObligation):
        return _history(ob, scope, result)
    if obligations.is_precondition(ob, review.input_names(brief, ob)):
        return _precondition(ob, scope, result)
    where = _where(ob, result)
    body = words(ob.body, result)
    if ob.sign == "required":
        return f"For {scope}, {where}it must hold that {body}."
    if ob.sign == "forbidden":
        return f"For {scope}, {where}it must never hold that {body}."
    if ob.sign == "permitted":
        return f"For {scope}, {where}it may hold that {body}. This requires nothing."
    return f"For {scope}, {where}this is left undecided: {body}. This requires nothing."


def _where(ob, result: str | None) -> str:
    if ob.applicability == terms.Lit(True):
        return ""
    return f"where {words(ob.applicability, result)}, "


def _precondition(ob, scope: str, result: str | None) -> str:
    assumed = words(ob.body, result) if ob.sign == "required" else f"not {words(ob.body, result)}"
    return f"For {scope}, {_where(ob, result)}assumes {assumed}. Calls outside it are not decided."


# The modal of a history, by its sign: the history statement carries its sign as the other statements do (Rohan's negative
# specification: a forbidden history must not read as a plain statement).
_HISTORY_MODAL = {
    "required": "must happen",
    "forbidden": "must never happen",
    "permitted": "may happen",
    "open": "is left undecided",
}


def _history(ob: obligations.HistoryObligation, scope: str, result: str | None) -> str:
    witness = ""
    if ob.params:
        names = ", ".join(f"{name} ({sort})" for name, sort in ob.params)
        shown = ", ".join(f"{name} = {value!r}" for name, value in ob.grounding)
        witness = f"for any {names} (the brief's example used {shown}), "
    calls = "; ".join(f"{call.event}: {_call_text(call)}" for call in ob.history.calls)
    expects = "; ".join(_expect_text(e, result) for e in ob.history.expects)
    modal = _HISTORY_MODAL[ob.sign]
    tail = " This requires nothing." if ob.sign in ("permitted", "open") else ""
    return f"For {scope}, {witness}{modal}: the calls in order {calls} give: {expects}.{tail}"


def _call_text(call: histories.Call) -> str:
    target = f"{call.receiver}.{call.name}" if call.receiver is not None else call.name
    args = [proposal_expr.render_term(arg) for arg in call.args]
    args += [f"{name}={proposal_expr.render_term(value)}" for name, value in call.kwargs]
    text = f"{target}({', '.join(args)})"
    return text if call.result is None else f"{call.result} = {text}"


def _expect_text(expect: histories.Expect, result: str | None) -> str:
    if expect.kind == "raise":
        return f"{expect.event} raises {expect.exception}"
    if expect.term is None:  # Expect's own check: a return or an assert has a term
        raise ValueError(f"the expectation at {expect.event} has no term")
    if expect.kind == "return":
        return f"{expect.event} returns {words(expect.term, result)}"
    return f"after {expect.event}, {words(expect.term, result)}"

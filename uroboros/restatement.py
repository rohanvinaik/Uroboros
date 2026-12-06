"""A unit's obligations in plain English, for the unit's confirmer (docs/BUILD_SPEC.md, 2C unit 17).

One derivation, N renderers (Communicating Determinism, section 9 item 8): review.render_proposal is the renderer for the per-span
reviewer; this module is the renderer for the unit's confirmer. They differ in wording, never in what an obligation says.

Frozen interface (pure, 2C unit 17):
    GLOSSARY: the fixed glossary lines.
    Line(id, obligation_ids, start, end): frozen; id "L1", "L2", ...; the offsets of the numbered line in Restatement.text.
    Restatement(unit, text, lines, digest): frozen; digest is the sha256 hex of text.
    unit_key(obligation) -> str: the scope path cut to its first two names, dotted (a module-scope obligation: the module).
    words(term) -> str: a term in English.
    restate(unit, obligations, brief) -> Restatement.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from uroboros import histories, obligations, proposal_expr, review, terms, values
from uroboros.brief import Brief, Declarations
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
_CALLS = {
    "len": "the length of {0}", "abs": "the absolute value of {0}", "sum": "the sum of {0}",
    "sorted": "{0} in order", "distinct": "the distinct values of {0}",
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


def words(term: terms.Term) -> str:
    """The term in English. The outermost parentheses are not written; each nested binary, comparison or boolean sub-term is."""
    return _words(term, nested=False)


def _words(term: terms.Term, nested: bool) -> str:
    if isinstance(term, terms.Lit):
        if values.is_raised(term.value):
            return f"a raise of {term.value.exception}"
        return repr(term.value)
    if isinstance(term, terms.Role):
        return term.name
    if isinstance(term, terms.Var):
        return term.name
    if isinstance(term, terms.AtEvent):
        return f"{term.role} as of {term.event}"
    if isinstance(term, terms.Quant):
        word = "every" if term.kind == "all" else "some"
        return f"{word} {term.binder} in {term.domain}: {_words(term.body, nested=False)}"
    if isinstance(term, terms.Apply):
        raise ValueError(f"no words for the relation {term.relation}")
    text = _op_words(term)
    if nested and (term.name in _INFIX or term.name in ("eq", "ne")):
        return f"({text})"
    return text


def _op_words(term: terms.Op) -> str:
    name, args = term.name, term.args
    if name in ("eq", "ne") and len(args) == 2:
        raised = _raise_comparison(name, args)
        if raised is not None:
            return raised
    if name in ("and", "or"):
        return f" {_INFIX[name]} ".join(_words(arg, nested=True) for arg in args)
    if name in _INFIX:
        left, right = (_words(arg, nested=True) for arg in args)
        return f"{left} {_INFIX[name]} {right}"
    if name == "neg":
        return f"minus {_words(args[0], nested=True)}"
    if name == "not":
        return f"not {_words(args[0], nested=True)}"
    if name == "ifelse":
        test, then, other = (_words(arg, nested=True) for arg in args)
        return f"if {test} then {then} otherwise {other}"
    if name == "getitem":
        return f"element {_words(args[1], nested=True)} of {_words(args[0], nested=True)}"
    if name in _CALLS:
        return _CALLS[name].format(_words(args[0], nested=True))
    if name == "min":
        return "the smallest of " + ", ".join(_words(arg, nested=True) for arg in args)
    if name == "max":
        return "the largest of " + ", ".join(_words(arg, nested=True) for arg in args)
    if name == "round":
        head = f"{_words(args[0], nested=True)} rounded"
        return head if len(args) == 1 else f"{head} (to {_words(args[1], nested=True)} places)"
    raise ValueError(f"no words for the operator {name}")


def _raise_comparison(name: str, args: tuple) -> str | None:
    """`the call raises E` (eq) and `the call does not raise E` (ne) for a role compared with a Raised literal, either order."""
    for role, literal in (args, args[::-1]):
        if isinstance(role, terms.Role) and isinstance(literal, terms.Lit) and values.is_raised(literal.value):
            exception = literal.value.exception
            return f"the call raises {exception}" if name == "eq" else f"the call does not raise {exception}"
    return None


def restate(unit: str, obligations_of_unit: tuple, brief: Brief) -> Restatement:
    statements = []
    for ob in obligations_of_unit:
        statement = _statement(ob, brief)
        if statement is not None:
            statements.append((ob, statement))
    numbered = [f"{n}. [{ob.id}] {statement} The brief: {_clause(brief, ob)}" for n, (ob, statement) in enumerate(statements, 1)]
    head = [f"Callable: {unit}", _declared(brief, unit), GLOSSARY_HEAD, *GLOSSARY, STATEMENTS_HEAD]
    body = numbered if numbered else [NO_STATEMENTS]
    out = head + body + [CLOSING]
    text = "\n".join(out)
    lines = []
    offset = sum(len(line) + 1 for line in out[: len(head)])
    for n, (ob, _statement_text) in enumerate(statements, 1):
        start, end = offset, offset + len(numbered[n - 1])
        lines.append(Line(f"L{n}", (ob.id,), start, end))
        offset = end + 1
    return Restatement(unit, text, tuple(lines), digest_of(text))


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


def _statement(ob, brief: Brief) -> str | None:
    if ob.provenance.authority != "brief" or ob.provenance.span is None:
        return None
    scope = ".".join(ob.scope.unit.path)
    if isinstance(ob, obligations.HistoryObligation):
        return _history(ob, scope)
    if obligations.is_precondition(ob, review.input_names(brief, ob)):
        return _precondition(ob, scope)
    where = _where(ob)
    body = words(ob.body)
    if ob.sign == "required":
        return f"For {scope}, {where}it must hold that {body}."
    if ob.sign == "forbidden":
        return f"For {scope}, {where}it must never hold that {body}."
    if ob.sign == "permitted":
        return f"For {scope}, {where}it may hold that {body}. This requires nothing."
    return f"For {scope}, {where}this is left undecided: {body}. This requires nothing."


def _where(ob) -> str:
    if ob.applicability == terms.Lit(True):
        return ""
    return f"where {words(ob.applicability)}, "


def _precondition(ob, scope: str) -> str:
    assumed = words(ob.body) if ob.sign == "required" else f"not {words(ob.body)}"
    return f"For {scope}, {_where(ob)}assumes {assumed}. Calls outside it are not decided."


def _history(ob: obligations.HistoryObligation, scope: str) -> str:
    witness = ""
    if ob.params:
        names = ", ".join(f"{name} ({sort})" for name, sort in ob.params)
        shown = ", ".join(f"{name} = {value!r}" for name, value in ob.grounding)
        witness = f"for any {names} (the brief's example used {shown}), "
    calls = "; ".join(f"{call.event}: {_call_text(call)}" for call in ob.history.calls)
    expects = "; ".join(_expect_text(e) for e in ob.history.expects)
    return f"For {scope}, {witness}the calls in order {calls} give: {expects}."


def _call_text(call: histories.Call) -> str:
    target = f"{call.receiver}.{call.name}" if call.receiver is not None else call.name
    args = [proposal_expr.render_term(arg) for arg in call.args]
    args += [f"{name}={proposal_expr.render_term(value)}" for name, value in call.kwargs]
    text = f"{target}({', '.join(args)})"
    return text if call.result is None else f"{call.result} = {text}"


def _expect_text(expect: histories.Expect) -> str:
    if expect.kind == "raise":
        return f"{expect.event} raises {expect.exception}"
    if expect.term is None:  # Expect's own check: a return or an assert has a term
        raise ValueError(f"the expectation at {expect.event} has no term")
    if expect.kind == "return":
        return f"{expect.event} returns {words(expect.term)}"
    return f"after {expect.event}, {words(expect.term)}"

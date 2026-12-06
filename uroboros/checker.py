"""The checker: one proposed entry, read as the compiler reads it (docs/RULINGS, 2026-12-04 approval of the L2 proposal
forms, expression subset and reader; docs/BUILD_SPEC.md, L2).

Frozen interface (L2, part 2):
    FORMS = ("expr", "history").
    Entry(span_id, sign, scope, event, form, body, when, raises=None): frozen dataclass, the reader's entry as it arrives.
        scope is a dotted path from the declarations: the module name, a declared class ("store.DocStore"), or a declared
        callable ("store.DocStore.get"). form is "expr" or "history". body is Python text. when is None when the
        entry has no applicability, else Python text: for form "expr" only, one expression over the roles of its scope
        saying when the obligation applies (lead's decision, 2026-12-05, on Rohan's ruling of the same date). raises is
        None, or the name of an exception the call raises where when holds (S18): for form "expr" only, with an empty
        body; the obligation's body is then eq(result role, raises(name)), built here and not parsed.
    Checked(code, obligation, detail): frozen dataclass. code is a checker code (codes.codes_of("checker")).
        obligation is an obligations.Obligation (form "expr") or an obligations.HistoryObligation (form "history")
        when code is "admitted", else None. detail is "" when admitted, else says what was refused.
    check(entry, brief, ordinal) -> Checked. The obligation id is f"{span_id}.{ordinal}". Its provenance is the
        "brief" authority with the span's offsets; its status is "proposed".

An entry's event is null, or, for form "history", the name of an event of the parsed history (e1, e2, ...); any other
event is unsupported_form naming it, and an expression takes no event.

The order of refusal: span_id (unsupported_form), sign (unsupported_form), form (unsupported_form), scope
(undeclared_call), then the body and, for a history, that it states something (an assert or a raises: else unsupported_form,
"a history with no assert or raises states nothing") and its event; for an expression, its when after its body; a history
with a when is unsupported_form ("when applies to expressions only"). A scope is the module, a declared class, a method or a function. Unit kinds are
"module", "class", "method" and "function". An expression at a method or a function sees that callable's roles
(brief.roles_for); at a class or module scope it sees no roles, so any name in it is undeclared_call. A history is
parsed by proposal_history and lifted by lifting; a refusal from either passes through with its code and detail.

Standard library only.
"""

import builtins
from dataclasses import dataclass

from uroboros import codes, histories, lifting, obligations, proposal_expr, proposal_history
from uroboros.brief import Brief, roles_for
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

FORMS: tuple[str, ...] = ("expr", "history")
NOTHING_STATED = "a history with no assert or raises states nothing"
_ROLED_KINDS = ("method", "function")


@dataclass(frozen=True)
class Entry:
    span_id: str
    sign: str
    scope: str
    event: str | None
    form: str
    body: str
    when: str | None
    raises: str | None = None


@dataclass(frozen=True)
class Checked:
    code: str
    obligation: object | None
    detail: str


def check(entry: Entry, brief: Brief, ordinal: int) -> Checked:
    span = _span(brief, entry.span_id)
    if span is None:
        return _refused("unsupported_form", f"no span named {entry.span_id}")
    if entry.sign not in obligations.SIGNS:
        return _refused("unsupported_form", f"sign {entry.sign!r} is not one of {', '.join(obligations.SIGNS)}")
    if entry.form not in FORMS:
        return _refused("unsupported_form", f"form {entry.form!r} is not one of {', '.join(FORMS)}")
    unit = _unit(brief, entry.scope)
    if unit is None:
        return _refused("undeclared_call", f"scope {entry.scope} is not declared")
    refusal = _raises_refusal(entry, brief, unit)
    if refusal is not None:
        return refusal
    obligation_id = f"{entry.span_id}.{ordinal}"
    provenance = obligations.Provenance("brief", (span.start, span.end))
    if entry.form == "expr":
        if entry.event is not None:
            return _refused("unsupported_form", f"an expression takes no event, but names {entry.event}")
        return _check_expr(entry, brief, unit, obligation_id, provenance)
    return _check_history(entry, brief, unit, obligation_id, provenance)


def _refused(code: str, detail: str) -> Checked:
    assert code in codes.codes_of("checker"), code
    return Checked(code, None, detail)


def _span(brief: Brief, span_id: str):
    return next((span for span in brief.spans if span.id == span_id), None)


def _unit(brief: Brief, scope: str) -> Unit | None:
    path = tuple(scope.split("."))
    if path == (brief.declarations.module,):
        return Unit("module", path)
    for callable_ in brief.declarations.callables:
        if callable_.path == path:
            return Unit(callable_.kind, path)
    return None


def _callable(brief: Brief, unit: Unit):
    return next((callable_ for callable_ in brief.declarations.callables if callable_.path == unit.path), None)


def _result_role(brief: Brief, unit: Unit) -> tuple[str, str] | None:
    """The result role of a callable scope, its name and sort; None when it has no declared return (S19)."""
    target = _callable(brief, unit)
    if unit.kind not in _ROLED_KINDS or target is None:
        return None
    roles = roles_for(brief.declarations, unit.path)
    params = {param.name for param in target.params}
    names = [name for name in roles if name not in params]
    return (names[0], roles[names[0]]) if names else None


def _is_exception_name(name: str) -> bool:
    """A built-in exception, or a name that ends in Error or Exception (its declaration is not checked here)."""
    if not name.isidentifier():
        return False
    builtin = getattr(builtins, name, None)
    return (isinstance(builtin, type) and issubclass(builtin, BaseException)) or name.endswith(("Error", "Exception"))


def _raises_refusal(entry: Entry, brief: Brief, unit: Unit) -> Checked | None:
    """The refusals of a raises field, in order: its form, an empty body, its name, and a result role to raise from."""
    if entry.raises is None:
        return None
    if entry.form != "expr":
        return _refused("unsupported_form", "raises applies to expressions only")
    if entry.body.strip():
        return _refused("unsupported_form", "an entry has a raises or a body")
    if not _is_exception_name(entry.raises):
        return _refused("undeclared_call", f"raises {entry.raises} is not a built-in exception or an Error or Exception")
    if _result_role(brief, unit) is None:
        return _refused("unsupported_form", "no outcome to raise from")
    return None


def _raise_body(brief: Brief, unit: Unit, exception: str):
    """eq(result role, raises(exception)) (S15, S18): the body a raises field admits."""
    result = _result_role(brief, unit)
    if result is None:
        raise ValueError("a raises field reached the body with no result role")
    name, sort = result
    return Op("eq", (Role(name, sort), Lit(Raised(exception))))


def _check_expr(entry: Entry, brief: Brief, unit: Unit, obligation_id: str, provenance) -> Checked:
    roles = roles_for(brief.declarations, unit.path) if unit.kind in _ROLED_KINDS else {}
    if entry.raises is not None:
        body = _raise_body(brief, unit, entry.raises)
    else:
        parsed = proposal_expr.parse_expr(entry.body, roles)
        if parsed.code != "admitted" or parsed.term is None:
            return _refused(parsed.code, parsed.detail)
        body = parsed.term
    applicability = Lit(True)
    if entry.when is not None:
        when = proposal_expr.parse_expr(entry.when, roles)
        if when.code != "admitted" or when.term is None:
            return _refused(when.code, f"when: {when.detail}")
        applicability = when.term
    made = obligations.Obligation(obligation_id, entry.sign, body, Scope(unit, entry.event), "proposed",
                                  provenance, applicability)
    return Checked("admitted", made, "")


def _check_history(entry: Entry, brief: Brief, unit: Unit, obligation_id: str, provenance) -> Checked:
    if entry.when is not None:
        return _refused("unsupported_form", "when applies to expressions only")
    code, history, detail = proposal_history.parse_history(entry.body, brief.declarations)
    if code != "admitted" or history is None:
        return _refused(code, detail)
    if entry.event is not None and entry.event not in histories.events(history):
        return _refused("unsupported_form", f"event {entry.event} is not an event of the history")
    lifted = lifting.lift(history, brief.declarations)
    if lifted.code != "admitted" or lifted.history is None:
        return _refused(lifted.code, lifted.detail)
    if not history.expects:
        return _refused("unsupported_form", NOTHING_STATED)
    made = obligations.HistoryObligation(obligation_id, entry.sign, lifted.history, lifted.params, lifted.grounding,
                                         Scope(unit, entry.event), "proposed", provenance)
    return Checked("admitted", made, "")

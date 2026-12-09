"""The scripted instruments of the tests that drive a whole run (docs/BUILD_SPEC.md, Phase 2L, unit 14): the one loop reads a span by
closure, so a test hands it readings through a scripted `read_code` (what the deterministic reader read whole is a strict premise: known at
closure), the 4B's clauses are unattested (they add no candidate), and the confirmer audits (it confirms). A reading the deterministic reader
refuses is a site that ends silent: the 4B is then asked, once for the clauses and once for the formula proposal, and the sentence handed back.
A test fixture: no module of uroboros/ imports this file."""

from uroboros import checker, clauses, confirm, gse_code, gse_code_emit, model_client
from uroboros.obligations import HistoryObligation, Obligation

REPLY = model_client.Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)


def refused(span) -> gse_code.Reading:
    return gse_code.Reading("refused", (), (), (gse_code.Refusal(0, len(span.text), span.text, "unread_token"),), (), {})


def read_code(brief, span, *, number_from):
    return refused(span)


def read_code_of(entries: dict, non_bearing: tuple[str, ...] = ()):
    """A scripted deterministic reader: a sentence of `entries` is read whole as the entries (sign, scope, form, body[, when]) say, a sentence of
    `non_bearing` is found to state no requirement, any other is refused whole."""

    def reader(brief, span, *, number_from):
        rows = entries.get(span.text, ())
        if span.text in non_bearing and not rows:
            return gse_code.Reading("non_bearing", (), (), (), ((0, len(span.text), "supplied"),), {})
        found = [checker.check(_entry(span.id, row), brief, number_from + n) for n, row in enumerate(rows)]
        admitted = [c.obligation for c in found if c.code == "admitted" and isinstance(c.obligation, (Obligation, HistoryObligation))]
        if not admitted:
            return refused(span)
        origins = tuple(gse_code_emit.Origin(ob.id, 0, len(span.text), span.text) for ob in admitted)
        return gse_code.Reading("read", tuple(admitted), origins, (), (), {})

    return reader


def _entry(span_id: str, row: tuple) -> checker.Entry:
    """(sign, scope, body), (sign, scope, form, body) or (sign, scope, form, body, when) as a checker entry; a three-tuple is an expression."""
    if len(row) == 3:
        return checker.Entry(span_id, row[0], row[1], None, "expr", row[2], None)
    return checker.Entry(span_id, row[0], row[1], None, row[2], row[3], row[4] if len(row) > 4 else None)


def unattested_clauses(brief, span, *, num_predict, timeout, previous=()):
    return clauses.ClausesResult(clauses.SOURCE, "unattested", (), REPLY)


def confirming(brief, unit, restatement, *, num_predict, timeout):
    return confirm.ConfirmResult(confirm.SOURCE, "confirmed", "supplied", None, None, REPLY)


def defaults() -> dict:
    """The keyword arguments run.Instruments takes for the three instruments."""
    return {"read_code": read_code, "clauses": unattested_clauses, "confirm": confirming}

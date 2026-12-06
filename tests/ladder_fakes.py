"""The three instruments of 2C unit 21, as the existing end-to-end tests give them (docs/BUILD_SPEC.md, unit 21, Test defaults), so that
every scripted reading of those tests still reaches the formula rung and every unit is confirmed: the deterministic reader refuses
every span, the 4B's clauses are unattested (never abstained: an abstention would reach the abstention check and settle the span
before the formula rung ran), and the confirmer confirms. A test fixture: no module of uroboros/ imports this file."""

from uroboros import clauses, confirm, gse_code, model_client

REPLY = model_client.Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)


def read_code(brief, span, *, number_from):
    return gse_code.Reading("refused", (), (), (gse_code.Refusal(0, len(span.text), span.text, "unread_token"),), (), {})


def unattested_clauses(brief, span, *, num_predict, timeout, previous=()):
    return clauses.ClausesResult(clauses.SOURCE, "unattested", (), REPLY)


def confirming(brief, unit, restatement, *, num_predict, timeout):
    return confirm.ConfirmResult(confirm.SOURCE, "confirmed", "supplied", None, None, REPLY)


def defaults() -> dict:
    """The keyword arguments run.Instruments takes for the three instruments."""
    return {"read_code": read_code, "clauses": unattested_clauses, "confirm": confirming}

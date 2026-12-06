"""The confirmer (docs/BUILD_SPEC.md, 2C unit 18): one fresh 4B call per unit sees the whole brief, the declarations and the
restatement, never the reader's prompt. It confirms, dissents with a class and checked quotes, or abstains. A quote is checked by
substring (whitespace aside) before a dissent is acted on. The reason of a dissent is kept in the record and is never shown to a reader.

Frozen interface (2C unit 18):
    SOURCE = "confirmer"; CLASSES = the five dissent classes; INSTRUCTIONS (the lead's draft, no example turn).
    Dissent(kind, brief_quote, restatement_quote, reason), Attested(spans, examples, lines, broad=()), ConfirmResult(source, code, reason,
    dissent, attested, reply): frozen.
    confirm_messages(brief, unit, restatement) -> list[dict]; confirm_schema() -> dict.
    locate(quote, text) -> tuple[tuple[int, int], ...]; check_quotes(dissent, brief, restatement) -> Attested | None.
    confirm(brief, unit, restatement, *, num_predict, timeout, chat=model_client.chat) -> ConfirmResult.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from uroboros import model_client
from uroboros.brief import Brief
from uroboros.reader import declaration_headers
from uroboros.restatement import Restatement

SOURCE = "confirmer"
CLASSES: tuple[str, ...] = ("addition", "omission", "contradiction", "decided_but_open", "open_but_decided")
DECISIONS: tuple[str, ...] = ("confirm", "dissent", "abstain")

INSTRUCTIONS = (
    "You are an independent confirmer for Uroboros. You are a fresh, separate call, and you did not write the "
    "restatement. You are given a request for Python code in full, with its sentences and its worked examples, the "
    "declared interface, and a restatement of what one callable must do, written by a program from a reading of the "
    "request. Compare the whole request with the restatement, using only this sheet. Rejecting is a correct and "
    "useful outcome wherever the restatement does not say what the request means. A sentence about another callable "
    "is not a missing statement. A worked example is part of the request. Confirm only if every statement agrees "
    "with the request, nothing the request states about this callable is missing, and nothing contradicts it. "
    "Otherwise dissent, with one class. addition: a statement says something the request does not say. omission: "
    "the request states something about this callable that no statement covers. contradiction: a statement says the "
    "opposite of the request, or something incompatible with it. decided_but_open: a statement decides something "
    "the request leaves open. open_but_decided: a statement leaves open, or only permits, something the request "
    "decides. A dissent quotes. restatement_quote is words copied exactly from the restatement. brief_quote is "
    "words copied exactly from the request. addition needs restatement_quote. omission needs brief_quote. The other "
    "three need both. A quote that is not in the text is refused. Abstain when the text does not settle a material "
    "distinction. Return only the JSON the schema asks for."
)


@dataclass(frozen=True)
class Dissent:
    kind: str | None
    brief_quote: str | None
    restatement_quote: str | None
    reason: str


@dataclass(frozen=True)
class Attested:
    spans: tuple[str, ...]  # the prose span ids the brief quote lies in
    examples: tuple[str, ...]  # the example block ids the brief quote lies in
    lines: tuple  # the restatement lines the restatement quote lies in
    broad: tuple[str, ...] = ()  # the ids of those lines when the restatement has two or more numbered lines and the quote selects every one (rule 4); else ()


@dataclass(frozen=True)
class ConfirmResult:
    source: str  # "confirmer" for a verdict; "writer" on an instrument fault
    code: str  # confirmed, abstained, unattested or a class; or the writer code
    reason: str
    dissent: Dissent | None
    attested: Attested | None
    reply: object


def confirm_messages(brief: Brief, unit: str, restatement: Restatement) -> list[dict]:
    user = (
        "The request, in full:\n" + brief.text
        + "\n\nDeclared interface:\n```python\n" + declaration_headers(brief.declarations) + "\n```"
        + f"\n\nRestatement of {unit}:\n" + restatement.text
    )
    return [{"role": "system", "content": INSTRUCTIONS}, {"role": "user", "content": user}]


def confirm_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "decision": {"type": "string", "enum": list(DECISIONS)},
            "kind": {"type": ["string", "null"], "enum": [*CLASSES, None]},
            "brief_quote": {"type": ["string", "null"]},
            "restatement_quote": {"type": ["string", "null"]},
            "reason": {"type": "string"},
        },
        "required": ["decision", "kind", "brief_quote", "restatement_quote", "reason"],
    }


def locate(quote: str, text: str) -> tuple[tuple[int, int], ...]:
    """Every non-overlapping match of the quote's words in text, the words joined by runs of whitespace; () for an empty quote."""
    words = quote.split()
    if not words:
        return ()
    pattern = re.compile(r"\s+".join(re.escape(word) for word in words))
    return tuple(match.span() for match in pattern.finditer(text))


def _overlaps(found: tuple[tuple[int, int], ...], start: int, end: int) -> bool:
    return any(a < end and start < b for a, b in found)


def check_quotes(dissent: Dissent, brief: Brief, restatement: Restatement) -> Attested | None:
    """The attested quotes of a dissent, or None when a dissent's quote is not found or selects nothing it may select (rules 2 and 4)."""
    if dissent.kind not in CLASSES:
        return None
    needs_brief = dissent.kind != "addition"
    needs_restatement = dissent.kind != "omission"
    if (needs_brief and dissent.brief_quote is None) or (needs_restatement and dissent.restatement_quote is None):
        return None
    brief_found = locate(dissent.brief_quote, brief.text) if dissent.brief_quote is not None else ()
    restatement_found = locate(dissent.restatement_quote, restatement.text) if dissent.restatement_quote is not None else ()
    if (dissent.brief_quote is not None and not brief_found) or (dissent.restatement_quote is not None and not restatement_found):
        return None
    lines = tuple(line for line in restatement.lines if _overlaps(restatement_found, line.start, line.end))
    if dissent.restatement_quote is not None and not lines:
        return None
    spans = tuple(span.id for span in brief.spans if _overlaps(brief_found, span.start, span.end))
    examples = tuple(block.id for block in brief.examples if _overlaps(brief_found, block.start, block.end))
    if dissent.brief_quote is not None and not spans and not examples:
        return None
    broad = tuple(line.id for line in lines) if len(restatement.lines) >= 2 and set(lines) == set(restatement.lines) else ()
    return Attested(spans, examples, lines, broad)


def confirm(brief: Brief, unit: str, restatement: Restatement, *, num_predict: int, timeout: float,
            chat=model_client.chat) -> ConfirmResult:
    reply = chat(confirm_messages(brief, unit, restatement), num_predict=num_predict, timeout=timeout,
                 format=confirm_schema(), think=False)
    if reply.code != "replied":
        return ConfirmResult("writer", reply.code, "", None, None, reply)
    verdict = _parse(reply.text)
    if verdict is None:
        return ConfirmResult("writer", "unavailable", "", None, None, reply)
    decision, dissent = verdict
    if decision == "confirm":
        return ConfirmResult(SOURCE, "confirmed", dissent.reason, None, None, reply)
    if decision == "abstain":
        return ConfirmResult(SOURCE, "abstained", dissent.reason, None, None, reply)
    attested = check_quotes(dissent, brief, restatement)
    if attested is None or dissent.kind is None:
        return ConfirmResult(SOURCE, "unattested", dissent.reason, dissent, None, reply)
    return ConfirmResult(SOURCE, dissent.kind, dissent.reason, dissent, attested, reply)


def _parse(text: str) -> tuple[str, Dissent] | None:
    """The decision and its dissent of a reply of the schema's shape, or None."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    decision, kind = data.get("decision"), data.get("kind")
    brief_quote, restatement_quote, reason = data.get("brief_quote"), data.get("restatement_quote"), data.get("reason")
    if decision not in DECISIONS or not isinstance(reason, str):
        return None
    if kind is not None and not isinstance(kind, str):
        return None
    if brief_quote is not None and not isinstance(brief_quote, str):
        return None
    if restatement_quote is not None and not isinstance(restatement_quote, str):
        return None
    return decision, Dissent(kind, brief_quote, restatement_quote, reason)

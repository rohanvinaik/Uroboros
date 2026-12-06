"""The 4B's plain-English clauses for a span the deterministic reader refused (docs/BUILD_SPEC.md, 2C unit 16).

The 4B restates one sentence as short clauses, each citing exact words of the span (checked by substring); each clause then goes
back through the deterministic reader. The 4B writes no formula here. A span with no callable to read it for (gse_code.chosen_callable
is None) never reaches this module: the ladder skips the rung and records why (decision of the lead, 2026-12-06).

Frozen interface (2C unit 16):
    SOURCE = "clauses"
    Restated(source, text): frozen; one clause and the words of the span it cites.
    ClausesResult(source, code, clauses, reply): frozen; source "clauses" for a reading, "writer" on an instrument fault.
    clauses_messages(brief, span, *, previous=()) -> list[dict]; clauses_schema() -> dict.
    propose(brief, span, *, num_predict, timeout, chat=model_client.chat, previous=()) -> ClausesResult.
    read_clauses(result, brief, span, lexicon=None) -> gse_code.Reading.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from uroboros import gse_code, model_client
from uroboros.brief import Brief, Span, roles_for
from uroboros import gse_code_lexicon
from uroboros.gse_code_lexicon import Lexicon
from uroboros.gse_code_tokens import frame_for
from uroboros.reader import declaration_headers

SOURCE = "clauses"

SYSTEM = (
    "You restate one sentence of a request for Python code as short plain-English clauses. Each clause states one thing the code must do "
    "or must not do, in the plainest words, naming the declared inputs. For each clause give `source`: the exact words of the sentence it "
    "comes from, copied unchanged. Write only what the sentence states. Do not add a requirement, a bound, a rounding rule or an example the "
    "sentence does not state. If restating the sentence would require deciding something it leaves open, return no clauses and set abstain "
    "to true. If the sentence states no requirement, return no clauses and set abstain to true. Return only the JSON the schema asks for."
)
PREVIOUS_HEADER = "Your last restatement for this sentence was not accepted:"


@dataclass(frozen=True)
class Restated:
    source: str  # the exact words of the span the clause cites
    text: str  # the clause, in plain English


@dataclass(frozen=True)
class ClausesResult:
    source: str  # "clauses" for a reading; "writer" on an instrument fault
    code: str  # proposed, abstained or unattested; or the writer code (replied is never a result code)
    clauses: tuple[Restated, ...]
    reply: object


def clauses_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "clauses": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"source": {"type": "string"}, "text": {"type": "string"}},
                    "required": ["source", "text"],
                },
            },
            "abstain": {"type": "boolean"},
        },
        "required": ["clauses", "abstain"],
    }


def clauses_messages(brief: Brief, span: Span, *, previous: tuple[str, ...] = ()) -> list[dict]:
    """The system message, then the user message: the span, the declarations, the roles and sorts, and (when previous is given) the
    lines of the earlier restatements. No example turn, no other span, no other brief text (Q7)."""
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": _user(brief, span, previous)}]


def _user(brief: Brief, span: Span, previous: tuple[str, ...]) -> str:
    parts = [
        f"Sentence:\n{span.text}",
        f"Declarations:\n```python\n{declaration_headers(brief.declarations)}\n```",
        "Roles and sorts:\n" + "\n".join(_roles_line(brief, c.path) for c in brief.declarations.callables),
    ]
    if previous:
        parts.append(PREVIOUS_HEADER + "\n" + "\n".join(previous))
    return "\n\n".join(parts)


def _roles_line(brief: Brief, path: tuple[str, ...]) -> str:
    roles = roles_for(brief.declarations, path)
    return f"{path[-1]}: " + ", ".join(f"{name} ({sort})" for name, sort in roles.items())


def propose(brief: Brief, span: Span, *, num_predict: int, timeout: float, chat=model_client.chat,
            previous: tuple[str, ...] = ()) -> ClausesResult:
    reply = chat(clauses_messages(brief, span, previous=previous), num_predict=num_predict, timeout=timeout,
                 format=clauses_schema(), think=False)
    if reply.code != "replied":
        return ClausesResult("writer", reply.code, (), reply)
    clauses = _parse(reply.text)
    if clauses is None:
        return ClausesResult("writer", "unavailable", (), reply)
    if not clauses:
        return ClausesResult(SOURCE, "abstained", (), reply)
    if any(clause.source not in span.text for clause in clauses):
        return ClausesResult(SOURCE, "unattested", clauses, reply)
    return ClausesResult(SOURCE, "proposed", clauses, reply)


def _parse(text: str) -> tuple[Restated, ...] | None:
    """The clauses of a reply of the schema's shape, or None when the reply is not of that shape."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("abstain"), bool):
        return None
    items = data.get("clauses")
    if not isinstance(items, list):
        return None
    clauses = []
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("source"), str) or not isinstance(item.get("text"), str):
            return None
        clauses.append(Restated(item["source"], item["text"]))
    return tuple(clauses)


def read_clauses(result: ClausesResult, brief: Brief, span: Span, lexicon: Lexicon | None = None) -> gse_code.Reading:
    """Each clause read by the deterministic reader, in the frame of the callable the span is read for. A refusal of any clause
    refuses the span at this rung; the obligations of the clauses are numbered on from 1 under the span's id."""
    if result.code != "proposed":
        raise ValueError(f"read_clauses takes a proposed result, not {result.code!r}")
    chosen = gse_code.chosen_callable(brief, span, lexicon)
    if chosen is None:
        raise ValueError("no callable to read the clauses for")
    frame = frame_for(brief, chosen.path)
    unbuilt = gse_code.frame_unbuilt(frame, span.text, lexicon or gse_code_lexicon.seed())
    if unbuilt is not None:
        return unbuilt
    readings: list[gse_code.Reading] = []
    number = 1
    for clause in result.clauses:
        reading = gse_code.read(clause.text, frame, lexicon, span=(span.start, span.end), id_prefix=span.id, number_from=number)
        if reading.code == "refused":
            return reading
        readings.append(reading)
        number += len(reading.obligations)
    non_bearing = tuple(item for reading in readings for item in reading.non_bearing)
    trace = readings[0].trace
    if any(reading.code == "read" for reading in readings):
        obligations = tuple(ob for reading in readings for ob in reading.obligations)
        origins = tuple(origin for reading in readings for origin in reading.origins)
        return gse_code.Reading("read", obligations, origins, (), non_bearing, trace)
    return gse_code.Reading("non_bearing", (), (), (), non_bearing, trace)

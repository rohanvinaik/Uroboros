"""uroboros.harness.junction — where Detective's pins meet the intent (docs/ARCHITECTURE.md, The build, item 1).

Detective's distinguishing witnesses are the near misses of the written code: each separates it from one first-order
neighbour. The junction reads each one against the function's intent with a judge that is not the writer, and types
what it finds. The shapes below are frozen for the build; change them only with the integrator.

record    One pinned behaviour, read through Detective's own pinned-property store where it can be (one owner of the
          format), else from the pin file:
          {"id": "r<i>", "call": "<f(a=1, b=2)>", "observed": {"returns": "<repr>"} | {"raises": "<Type>", "message":
          str | None}, "mutant_id": str, "category": str, "source": "detective_store" | "test_file"}
          A pin the harness cannot read: {"id": "r<i>", "unread": "<why>", "source": ...}.
judged    The judge's answer for one record, held at decode time:
          {"verdict": "entailed" | "contradicts:<intent test name>" | "contradicts:covers[<j>]" | "not_entailed" |
          "cannot_tell", "expected": "<Python literal the intent decides>" | None, "clause": "<what was cited>" | None}.
          ``expected`` and ``clause`` are required for a contradiction and null otherwise. The harness adds two
          verdicts of its own that are never asked: "unread" and "outside_domain".
reply     The judge's reply: {"verdicts": {"r<i>": judged, ...}}, one entry per readable, in-domain record.
prompt    Each record the judge reads is one line, "- r<i>: <call> -> <observed as JSON>".
junction  What one function's junction leaves, at play.json["junction"][<qualname>]:
          {"judge": <model key>, "writer": <model key>, "self_judged": bool, "pin_file": <path relative to the unit>,
          "pin_digest": <sha256 hex of the pin file>, "records": [record], "judged": {"r<i>": judged},
          "derived": [<derived intent test, contract.DERIVED_KEYS>], "handbacks": [handback]}
handback  {"function": <qualname>, "ending": decisions.INTENT_*, "evidence": {"record": record, "judged": judged},
          "receivers": decisions.handback_receivers(ending), "decisions": list(decisions.RECEIVER_DECISIONS)}.
          A contradiction's handback also names its derived test: evidence["derived"].
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path


def read_records(unit: Path, qualname: str, pin_file: str, eng: dict) -> list:
    """The records Detective pinned for one function, exactly the set its certified pin file holds, read through
    Detective's pinned-property store in the engine's interpreter (it re-executes properties, so never in this
    process); a record that cannot be read is ``unread``."""
    raise NotImplementedError


def judge_key(writer_key: str) -> str:
    """The model that judges a unit written by ``writer_key``: a configured profile that is not the writer
    (falsifiability: a judge that cannot disagree with the writer certifies nothing). The writer itself only when no
    other is configured, and then the junction records ``self_judged``."""
    raise NotImplementedError


def judge(node: dict, qualname: str, records: list, judge_key: str, chat: Callable | None = None) -> tuple:
    """One call: each readable, in-domain record read against the function's prose, intent tests and coverage lines.
    ``("checked", {"r<i>": judged})``, ``("nothing_to_check", {})``, or the call's ``call_<status>:<reason>``."""
    raise NotImplementedError


def outside_domain(node: dict, record: dict) -> bool:
    """Whether a record's call lies outside the function's declared ``domain`` (False when none is declared)."""
    raise NotImplementedError


def run(unit: Path, contract: dict, qualname: str, pin_file: str, writer_key: str, chat: Callable | None = None, eng: dict | None = None) -> dict:
    """The junction for one function whose Detective run reached done: its records, the judge's verdicts, the derived
    intent tests its contradictions propose, and its hand-backs, as the ``junction`` shape above."""
    raise NotImplementedError


def reusable(junction: dict, unit: Path) -> bool:
    """Whether admission may reuse a recorded junction: its pin file is unchanged (same digest) and it was judged by a
    model that is not the writer, or is recorded as self-judged."""
    raise NotImplementedError

"""uroboros.harness.answer — the teacher's questions, and the contract revision their answers make
(docs/ARCHITECTURE.md, The build, item 2).

By the automation boundary only the teacher supplies the teaching set. The junction finds exactly where it is
missing; this module asks there, and writes each answer back into the contract as an authored obligation.

questions  RUN/questions.json:
           {"format": "uroboros.questions/1", "contract": "<path of the filled snapshot the questions were asked of>",
            "contract_digest": "<contract.contract_digest of that snapshot>",
            "questions": [{"id": "q<i>", "kind": "ask" | "confirm", "function": <qualname>, "call": "<f(...)>",
                           "observed": {"returns": "<repr>"} | {"raises": "<Type>", "message": str | None},
                           "clauses": [str], "derived": <derived intent test> | None (confirm only),
                           "mutant_id": str, "coverage": int}]}
           Ordered by coverage, highest first (the completeness equation: teach the facts that resolve most).
answers    {"format": "uroboros.answers/1", "contract_digest": "<the same digest>",
            "answers": [{"id": "q<i>", "kind": "intended"}                     # ask: the observed value is meant
                        | {"id", "kind": "expected", "value": "<Python literal>"}  # ask: it should be this
                        | {"id", "kind": "outside_domain", "domain": "<boolean expression over the parameters>"}
                        | {"id", "kind": "confirmed"}                          # confirm: the derived test is meant
                        | {"id", "kind": "rejected", "value": "<Python literal>"}]}  # confirm: it should be this
"""

from __future__ import annotations


def questions(contract: dict, contract_path: str, junctions: dict) -> dict:
    """The questions a played unit leaves: an ``ask`` for each ``intent:not_entailed`` record and a ``confirm`` for each
    derived intent test the contract holds, in the ``questions`` shape. ``junctions`` is play.json["junction"]."""
    raise NotImplementedError


def apply_answers(contract: dict, questions: dict, answers: dict) -> tuple:
    """The next contract revision (pure): ``("revised", next)`` with each answer written back as an authored intent
    test or a domain, each confirmed derived test made authored, the filled cells kept, and the revision referencing
    the snapshot it revises; or ``(code, contract)``: ``digest_mismatch`` · ``unknown_question:<id>`` ·
    ``unanswered:<id>`` · ``bad_value:<id>`` · ``bad_domain:<id>`` · a contract verdict."""
    raise NotImplementedError

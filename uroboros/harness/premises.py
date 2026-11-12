"""uroboros.harness.premises — a function's typed specification, and the two exact deciders over it
(docs/ARCHITECTURE.md, The build, items 6 to 8).

The contract author translates the brief into premises; the teacher confirms them from a restatement generated here
from the compiled premises, never from the author's wording. Rules are decided by ``entail``; relations are evaluated
at the witness's call inside the sandbox (``detective.sandboxed``), reading only parameters, ``result``, ``raised``,
allowlisted builtins (``contract.RELATION_BUILTINS``) and other functions' defining relations — never written code.

Frozen shapes (change only with the integrator):

judged    What ``decide_witness`` returns for one junction record: the junction's ``judged`` shape,
          ``{"verdict": "entailed" | "contradicts:rule:<id>" | "contradicts:relation:<id>" | "not_entailed" |
          "cannot_tell" | "outside_domain" | "spec_conflict", "expected": "<Python literal>" | "raises:<Name>" |
          "!=<Python literal>" | None, "clause": "<the deciding premise's clause>" | None, "by": [premise ids]}``.
          A contradiction's expected is the outcome the premises entail; when they refute the observed outcome but
          entail none, expected is ``!=<observed literal>``, a derived negative test. ``spec_conflict``: two confirmed
          premises decide different outcomes at this call.
finding   One authoring-gate result: ``{"function": <qualname>, "code": <code>, "detail": str}``, codes:
          ``premises:missing`` · ``premises:unconfirmed`` · ``premises:uncompilable:<why>`` ·
          ``premises:intent_unsatisfied:<test name>`` (the reference the premises define fails an intent test) ·
          ``premises:uncovered`` (detail names the region; a teacher question before any code) ·
          ``premises:overlap:<id>,<id>`` (two rules decide differently; the author's).
"""

from __future__ import annotations

from collections.abc import Callable


def compile_premises(contract: dict, qualname: str) -> dict | str:
    """A function's premises compiled for both deciders: its ``entail.Premise`` rules with integer-normalised
    comparisons and one joint result enumeration, its relations as checked expressions, its types; or a refusal code
    (``premises:missing`` · ``premises:uncompilable:<why>``)."""
    raise NotImplementedError


def restatement(compiled: dict) -> str:
    """The premises in plain words, generated from the compiled form, for the teacher to confirm or correct."""
    raise NotImplementedError


def confirm(contract: dict, qualname: str, by: str) -> tuple:
    """``("confirmed", contract)`` with the function's premises' status ``known`` and the confirmation recorded
    (who, and the digest of the restatement confirmed), or ``(code, contract)``."""
    raise NotImplementedError


def decide_witness(contract: dict, qualname: str, record: dict, eng: dict | None = None) -> dict:
    """One junction record (``junction`` record shape) decided by the function's confirmed premises: its rules through
    ``entail``, its relations evaluated in the sandbox at the record's call. Returns a ``judged`` shape."""
    raise NotImplementedError


def reference(contract: dict, qualname: str) -> Callable | None:
    """The function the premises define, where they define one (rules over a closed outcome set, or a defining
    relation ``result == <expression>``), for running the intent tests against the premises; None when they only
    state properties."""
    raise NotImplementedError


def authoring_gate(contract: dict) -> list:
    """Every finding for the contract, before any code: missing or unconfirmed premises, premises that do not
    compile, intent tests the premises' reference fails, regions of the declared domain the premises leave
    undecided, and rules that overlap with different outcomes."""
    raise NotImplementedError

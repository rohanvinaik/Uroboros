"""uroboros.semantics.emit — L6, committed claims to a function's contract parts (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator; ``frame["prose"]`` added with the integrator, 2026-11-12):

emit(claims, frame) -> dict  ``frame`` is ``{"inputs", "functions", "prose"}``: the reading's frame and the prose its
                             claims' spans index. Returns ``{"premises": <the contract's premises form, status proposed> | None, "domain": <a
                             contract domain expression> | None, "frame": {"inputs", "returns", "raises",
                             "functions"}, "refused": [{"span", "why"}], "non_bearing": [{"span", "why"}]}``.
                             Rules come from Conditionals over one input against literals; relations from everything
                             else (defining ``result == E``, refusal ``(raised == 'Exc') == cond``, properties,
                             ``SILENT`` where the brief is silent); each with its clause, the claim's exact span. A
                             claim it cannot emit is refused by span, never dropped. Premises pass
                             ``contract._premises_ok``.

The first register's emission, ported from ``uroboros.harness.brief._premises`` and ``reading``. Claims carry
``(start, end)`` offsets and a contract part carries exact text, cut from ``frame["prose"]``; a rule whose result is
no name is named by its claim's provenance (its sign word). emit only renders: every refusal and every complement was
decided in ``claims``. Rules keep each comparison exactly as stated and are listed
in prose order with unique ids; ``results`` lists each outcome once, in order. The refused spans are listed sorted and
once each, the non-bearing ones sorted; a reading with nothing read and nothing refused is refused as ``no_rule``,
over the whole prose. A reading is never partial: any refusal means no premises. The first register reads no domain
and no relation.
"""

from __future__ import annotations

import copy
import re

from uroboros.semantics.predicates import Outcome, Refusal

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_OP = {frozenset({-1}): "<", frozenset({-1, 0}): "<=", frozenset({1}): ">", frozenset({0, 1}): ">=", frozenset({0}): "==", frozenset({-1, 1}): "!="}


def outcome(predicate: object) -> str:
    """An Outcome or Refusal in the premises form: ``returns:<literal>`` or ``raises:<Exception>`` (pure)."""
    if isinstance(predicate, Refusal):
        return f"raises:{predicate.exception.value}"
    if isinstance(predicate, Outcome):
        return f"returns:{predicate.value.value!r}"
    raise ValueError(f"not an outcome: {predicate!r}")


def _rule_id(predicate: object, sign: str | None, n: int) -> str:
    """A rule's id: its result when that is a name-like string, else its sign word, else ``r<n>`` (pure)."""
    if isinstance(predicate, Outcome) and isinstance(predicate.value.value, str) and _IDENT.fullmatch(predicate.value.value):
        return predicate.value.value
    return sign or f"r{n}"


def _premises(rules: list, inputs: dict, prose: str) -> dict:
    """The rule claims as proposed premises in the contract's form, in prose order with unique ids."""
    out, seen = [], set()
    for n, claim in enumerate(rules, 1):
        rule = claim.predicate
        base = _rule_id(rule.consequent, claim.provenance.get("sign"), n)
        rid, k = base, 2
        while rid in seen:
            rid, k = f"{base}_{k}", k + 1
        seen.add(rid)
        when = [[c.lhs.name, _OP[c.signs], c.rhs.value] for c in rule.condition.parts]
        start, end = claim.span
        out.append({"id": rid, "when": when, "then": outcome(rule.consequent), "clause": prose[start:end]})
    results = list(dict.fromkeys(rule["then"] for rule in out))
    return {"status": "proposed", "inputs": copy.deepcopy(inputs), "results": results, "rules": out}


def _why(claim: object) -> str:
    return "heading" if claim.predicate is None else "type_restatement"


def emit(claims: list, frame: dict) -> dict:
    """A function's contract parts from its claims."""
    prose, inputs = frame["prose"], frame["inputs"]
    rules = [c for c in claims if c.commitment == "rule"]
    refused = [(c.predicate.span, c.predicate.why) for c in claims if c.commitment == "unresolved"]
    if not refused and not rules:
        refused.append(((0, len(prose)), "no_rule"))
    non_bearing = sorted((c.span, _why(c)) for c in claims if c.commitment == "non_bearing")
    refused = [{"span": prose[s:e], "why": why} for (s, e), why in sorted(dict.fromkeys(refused))]
    premises = None if refused else _premises(rules, inputs, prose)
    then = [outcome(c.predicate.consequent) for c in rules]
    return {
        "premises": premises,
        "domain": None,
        "frame": {
            "inputs": copy.deepcopy(inputs),
            "returns": list(dict.fromkeys(t for t in then if t.startswith("returns:"))),
            "raises": list(dict.fromkeys(t.removeprefix("raises:") for t in then if t.startswith("raises:"))),
            "functions": list(frame.get("functions") or []),
        },
        "refused": refused,
        "non_bearing": [{"span": prose[s:e], "why": why} for (s, e), why in non_bearing],
    }

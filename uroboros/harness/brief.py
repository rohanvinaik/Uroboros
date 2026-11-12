"""uroboros.harness.brief — a controlled-register reader from brief prose to premises (docs/ARCHITECTURE.md, The build,
item 10).

It follows GSE's design without importing GSE's tree: clause linkers, scope and commitment, and an explicit refusal gate.
The probe of GSE (2026-11-12) found that the leverage for briefs is in grammar, operators and predicate types, not in a
lexicon: comparators and their inclusivity, postfix bounds ("or older"), range links ("through"), signs ("negative"),
quantifiers, and outcomes ("is refused with E", "the result is X"). What this reader cannot read it refuses, naming
the span, and the contract author translates that part. Its output counts only when its premises satisfy the intent
tests and match the author's (``premises.authoring_gate``).

Frozen shapes (change only with the integrator):

read      ``read(prose, inputs)`` returns ``("read", premises)`` with ``premises`` in the contract's premises form
          (``status`` always ``proposed``), or ``("refused", [{"span": <exact text>, "why": <code>}])`` when any sentence
          that bears on the result is outside the register. A reading is never partial: a refused sentence refuses the
          brief, so nothing it said is silently dropped.
lexicon   ``LEXICON``: entries ``{"forms": [[word, ...], ...], "class": <COMPARATOR | POSTFIX_BOUND | RANGE_LINK |
          INCLUSIVITY | SIGN | QUANTIFIER | OUTCOME | CONNECTIVE>, "denotes": {...}}``; multiword forms are first-class.
"""

from __future__ import annotations

LEXICON: list = []


def read(prose: str, inputs: dict) -> tuple:
    """The brief's prose read into proposed premises over ``inputs`` (``{name: type}``), or the refusal."""
    raise NotImplementedError

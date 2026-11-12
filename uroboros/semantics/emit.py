"""uroboros.semantics.emit — L6, committed claims to a function's contract parts (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator):

emit(claims, frame) -> dict  ``{"premises": <the contract's premises form, status proposed> | None, "domain": <a
                             contract domain expression> | None, "frame": {"inputs", "returns", "raises",
                             "functions"}, "refused": [{"span", "why"}], "non_bearing": [{"span", "why"}]}``.
                             Rules come from Conditionals over one input against literals; relations from everything
                             else (defining ``result == E``, refusal ``(raised == 'Exc') == cond``, properties,
                             ``SILENT`` where the brief is silent); each with its clause, the claim's exact span. A
                             claim it cannot emit is refused by span, never dropped. Premises pass
                             ``contract._premises_ok``.
"""

from __future__ import annotations


def emit(claims: list, frame: dict) -> dict:
    raise NotImplementedError

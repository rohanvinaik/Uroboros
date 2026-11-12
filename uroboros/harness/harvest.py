"""uroboros.harness.harvest — the line's measured record, as calibration and as curriculum
(docs/ARCHITECTURE.md, The build, item 4).

Forward, the σ-gap ranks a learner; backward, the same verified evidence trains it.

row      One per write call, appended to RUN/round_NN/calibration.jsonl:
         {"model": <model key>, "form": "holes:expr" | "holes:body" | "holes:<kinds joined by +>" | "choices" | "ast",
          "qualname": str, "score": int, "prompt_chars": int, "thinking": bool, "output_tokens": int | None,
          "prompt_tokens": int | None, "done_reason": str | None, "fill": "<fill code>",
          "route": "done" | "handback" | "skipped", "ending": str,
          "sigma": {"total_mutants": int | None, "killed": int | None, "minimal_test_count": int | None},
          "correct": bool}
         ``correct``: the fill was admitted, its function routed done, and every junction verdict on it was entailed
         or outside_domain. The write call's own fields are known when it returns; route, ending, sigma and correct
         when Detective and the junction have read the function.
example  One verified training pair:
         {"model", "form", "qualname", "messages": [...], "format": {...}, "reply": "<the raw reply>",
          "sigma": {...}, "run": "<round folder>"}
"""

from __future__ import annotations

from pathlib import Path


def collect(runs: list[Path]) -> list:
    """Every verified (request, fill) pair in the given run folders: a fill whose row is ``correct``, paired with
    the exact request ``calls.jsonl`` recorded for it, as ``example`` records."""
    raise NotImplementedError

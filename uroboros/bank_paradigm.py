"""The language/paradigm-fit bank (docs/FORM.md, The banks; docs/BUILD_SPEC.md, L6; DETERMINISTIC_SICP §4.1).

Detective's computation-shape templates are read as votes. A template that matches a region is a smell: the region's
computation has a shape the implementation idiom could express more cheaply. The matched template names its same-language
move by Detective's TEMPLATE_GRAMMAR, with that move's gate. This bank never decides what the code should do.

The recognizers abstain on doubt (templates.py), so no match is no opinion: it votes 0, not +1. A recognizer that raises
is a non-measurement and votes "unmeasured".

Frozen interface (L6, unit 2):
    votes(source, module) -> tuple[Vote, ...]: one Vote per region, in source order (detective_banks.regions).
    family(node) -> str | None: the transform name of the first template matched on this function, else None. bank_budget
        uses it to name a budget −1's move.

Standard library and Detective only.
"""

import ast

from Detective.templates import TEMPLATE_GRAMMAR, template_matches

from uroboros.detective_banks import UNMEASURED, Vote, regions

BANK = "language/paradigm fit"
_SMELL = "-1"
_NO_OPINION = "0"


def votes(source: str, module: str) -> tuple[Vote, ...]:
    """One Vote per region of the source."""
    return tuple(region_vote(path, node) for path, node in regions(source, module))


def region_vote(path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef) -> Vote:
    """The paradigm read of one region: a match is −1, no match is 0, a raising recognizer is unmeasured."""
    try:
        matches = template_matches(node)
    except Exception as exc:  # noqa: BLE001 — a raising recognizer is a non-measurement, never a verdict
        return Vote(BANK, path, UNMEASURED, None, "not read", f"recognizer raised {type(exc).__name__}: {exc}")
    if not matches:
        return Vote(
            BANK,
            path,
            _NO_OPINION,
            None,
            "no template matched",
            "no recognized shape; the library abstains on doubt, so this is no opinion, not evidence of fit",
        )
    raw = ", ".join(match.template for match in matches)
    detail = "; ".join(f"line {match.line}: {match.template} ({match.evidence})" for match in matches)
    return Vote(BANK, path, _SMELL, TEMPLATE_GRAMMAR[matches[0].template][0], raw, detail)


def family(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str | None:
    """The transform name of the first template matched on this function (its same-language move), else None."""
    matches = template_matches(node)
    return TEMPLATE_GRAMMAR[matches[0].template][0] if matches else None

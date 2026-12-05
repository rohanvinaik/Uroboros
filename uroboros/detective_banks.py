"""The Detective parsimony banks, adapted (docs/FORM.md, The banks; docs/BUILD_SPEC.md, L6).

Detective built eight parsimony lenses for a region: complexity, cohesion, overload, interface width, seam, γ-seam,
regime and purity. This module reads them through Detective's own static reader (plan.region_lenses) and renders each
one as a Vote. Detective's values are carried unchanged: nothing is re-thresholded here. The regime lens needs a live
mutation profile, which the static read never runs, so regime is a named non-measurement.

This module also owns the Vote type every L6 bank returns, and the region enumeration every bank uses.

Frozen interface (L6, unit 1):
    Vote(bank, region, code, family, raw, detail): frozen dataclass. bank is the bank's name as FORM.md's table
        gives it; region is the procedure path (module, function) or (module, Class, method); code is one of
        codes.codes_of("taste_bank") ("+1", "0", "-1", "unmeasured"); family is the move family a -1 supports, else None;
        raw is the raw fact read, rendered; detail names the evidence.
    regions(source, module) -> tuple[(path, node), ...]: the top-level defs and the methods of top-level classes, in
        source order. SyntaxError from ast.parse propagates.
    votes(source, module) -> tuple[Vote, ...]: one Vote per region per bank, region-major; within a region, the
        lenses in the order plan.region_lenses gives them, then regime.

Standard library and Detective only.
"""

import ast
from dataclasses import dataclass

from Detective import plan
from Detective.parsimony import ParsimonyLens

UNMEASURED = "unmeasured"
FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)
EXTRACT_FUNCTION = "extract_function"

Region = tuple[tuple[str, ...], ast.FunctionDef | ast.AsyncFunctionDef]


@dataclass(frozen=True)
class Vote:
    """One bank's read of one region. The shape every L6 bank returns."""

    bank: str
    region: tuple[str, ...]
    code: str
    family: str | None
    raw: str
    detail: str


# Detective's lens name → the bank's name as FORM.md's table gives it.
_BANK_NAMES = {
    "complexity": "complexity",
    "cohesion": "cohesion",
    "overload": "overload",
    "interface_width": "interface width",
    "seam": "seam",
    "gamma_seam": "γ-seam",
    "purity": "purity",
}
# A −1 from these lenses supports the extract-function move. Purity never supports a move (it carries no family).
_EXTRACT_LENSES = frozenset({"complexity", "cohesion", "overload", "interface_width", "seam", "gamma_seam"})
_VOTE_CODES = {-1: "-1", 0: "0", 1: "+1"}
_REGIME_BANK = "regime"
_REGIME_DETAIL = "regime needs a live profile"


def regions(source: str, module: str) -> tuple[Region, ...]:
    """The top-level defs and the methods of top-level classes, in source order (nested classes and nested defs are
    not regions; they belong to the region that contains them)."""
    tree = ast.parse(source)
    found: list[Region] = []
    for node in tree.body:
        if isinstance(node, FUNCTION_NODES):
            found.append(((module, node.name), node))
        elif isinstance(node, ast.ClassDef):
            found.extend(_class_regions(module, node))
    return tuple(found)


def _class_regions(module: str, node: ast.ClassDef) -> list[Region]:
    return [((module, node.name, item.name), item) for item in node.body if isinstance(item, FUNCTION_NODES)]


def votes(source: str, module: str) -> tuple[Vote, ...]:
    """One Vote per region per bank: the seven lenses Detective's static reader returns, then regime."""
    out: list[Vote] = []
    for path, node in regions(source, module):
        out.extend(region_votes(path, node))
    return tuple(out)


def region_votes(path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[Vote, ...]:
    """The eight bank votes for one region, in _BANK_ORDER."""
    is_method = len(path) == 3
    dof = plan.static_dof_proxy(node, is_method)
    lenses = plan.region_lenses(node, is_method, dof)
    return (*(lens_vote(path, lens) for lens in lenses), regime_vote(path))


def lens_vote(path: tuple[str, ...], lens: ParsimonyLens) -> Vote:
    """Detective's lens as a Vote. An unmeasured lens is "unmeasured", never its abstaining 0."""
    bank = _BANK_NAMES.get(lens.name, lens.name)
    if not lens.measured:
        return Vote(bank, path, UNMEASURED, None, "not read", lens.detail)
    code = _VOTE_CODES[lens.vote]
    family = EXTRACT_FUNCTION if lens.vote == -1 and lens.name in _EXTRACT_LENSES else None
    return Vote(bank, path, code, family, str(lens.raw), lens.detail)


def regime_vote(path: tuple[str, ...]) -> Vote:
    """Regime is absent from the static read by construction; it is a named non-measurement."""
    return Vote(_REGIME_BANK, path, UNMEASURED, None, "not read", _REGIME_DETAIL)

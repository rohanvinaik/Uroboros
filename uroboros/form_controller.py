"""The form controller: the interference verdicts over the taste banks (docs/FORM.md, What taste may do before delivery;
docs/BUILD_SPEC.md, L6).

Each bank votes on a region (detective_banks.Vote). A −1 supports the move family its vote names; a clean, abstaining or
unmeasured vote orients to 0 (Detective's orient_for_change). A fence is an authored form obligation against a family in a
region, and it carries its warrant (Detective: opposition needs a warrant). The verdict per region and family is Detective's
controller.controller_verdict, used exactly, except for the families in EXEMPT: a naming, lint or duplication finding is a
deterministic structural fact against a fixed standard, so it goes straight to its gated move (rulings, 2026-12-05).

Frozen interface (L6, unit 1):
    FAMILY_BANKS: family -> the banks whose −1 supports it, in the order verdicts reports them.
    EXEMPT: the families exempt from the two-bank rule.
    Fence(region, family, warrant): an authored form obligation against a family in a region.
    Verdict(region, family, code, supports, fences, detail): family is None only for a region's silent verdict.
    verdicts(votes, fences=()) -> tuple[Verdict, ...]: per region in first-appearance order, one Verdict per family with
        a supporting −1 or a fence, in FAMILY_BANKS order; a region with none gets one silent Verdict.

Standard library, Detective, and uroboros.detective_banks for the Vote type only.
"""

from dataclasses import dataclass

from Detective.controller import controller_verdict, orient_for_change
from Detective.templates import TEMPLATE_GRAMMAR

from uroboros.detective_banks import Vote

EXEMPT_DETAIL = (
    "deterministic finding: exempt from the two-bank rule (rulings, 2026-12-05: naming and lint surface; "
    "rulings, 2026-12-05: duplication)"
)
_VOTE_VALUE = {"-1": -1, "+1": 1, "0": 0}  # unmeasured and any other code read as 0 (see _supports)
_PARADIGM_AND_BUDGET = ("language/paradigm fit", "budget")
_TEMPLATE_FAMILIES = {transform: _PARADIGM_AND_BUDGET for transform, _gate in TEMPLATE_GRAMMAR.values()}

FAMILY_BANKS: dict[str, tuple[str, ...]] = {
    "extract_function": ("complexity", "cohesion", "overload", "interface width", "seam", "γ-seam", "regime"),
    "deduplicate": ("duplication",),
    "relocate": ("organization",),
    "lint_fix": ("lint surface",),
    "rename": ("naming",),
    **_TEMPLATE_FAMILIES,
}
# The exempt families: naming and lint surface (2026-12-05), and duplication (2026-12-05: "I can accept that
# expansion as well").
EXEMPT: frozenset[str] = frozenset({"lint_fix", "rename", "deduplicate"})


@dataclass(frozen=True)
class Fence:
    """An authored form obligation against a move family in a region, with the warrant that forbids it."""

    region: tuple[str, ...]
    family: str
    warrant: str


@dataclass(frozen=True)
class Verdict:
    """One form verdict for a region. family is None only for a region's silent verdict."""

    region: tuple[str, ...]
    family: str | None
    code: str
    supports: tuple[str, ...]
    fences: tuple[str, ...]
    detail: str


def verdicts(votes: tuple[Vote, ...], fences: tuple[Fence, ...] = ()) -> tuple[Verdict, ...]:
    """The form verdicts of every region the votes or fences name."""
    _check_families(votes, fences)
    out: list[Verdict] = []
    for region in _regions(votes, fences):
        out.extend(_region_verdicts(region, votes, fences))
    return tuple(out)


def _check_families(votes: tuple[Vote, ...], fences: tuple[Fence, ...]) -> None:
    """A family outside FAMILY_BANKS is refused, never dropped: an unmapped family would be a silent skip."""
    named = {vote.family for vote in votes if vote.family is not None} | {fence.family for fence in fences}
    unknown = sorted(named - FAMILY_BANKS.keys())
    if unknown:
        raise ValueError(f"no bank mapping for move family {unknown}; add it to FAMILY_BANKS")


def _regions(votes: tuple[Vote, ...], fences: tuple[Fence, ...]) -> tuple[tuple[str, ...], ...]:
    """Each region once, in the order the votes then the fences first name it."""
    return tuple(dict.fromkeys([vote.region for vote in votes] + [fence.region for fence in fences]))


def _region_verdicts(
    region: tuple[str, ...], votes: tuple[Vote, ...], fences: tuple[Fence, ...]
) -> tuple[Verdict, ...]:
    found = [_family_verdict(region, family, votes, fences) for family in FAMILY_BANKS]
    kept = tuple(verdict for verdict in found if verdict is not None)
    if kept:
        return kept
    return (Verdict(region, None, "silent", (), (), "no bank reads a smell here and no fence applies"),)


def _family_verdict(
    region: tuple[str, ...], family: str, votes: tuple[Vote, ...], fences: tuple[Fence, ...]
) -> Verdict | None:
    supports = _supporting_banks(region, family, votes)
    fenced = tuple(fence.warrant for fence in fences if fence.region == region and fence.family == family)
    if not supports and not fenced:
        return None
    code, detail = _code_and_detail(family, supports, fenced)
    return Verdict(region, family, code, supports, fenced, detail)


def _supporting_banks(region: tuple[str, ...], family: str, votes: tuple[Vote, ...]) -> tuple[str, ...]:
    """The banks, in FAMILY_BANKS order, whose oriented vote supports this family in this region. A bank outside the
    family's mapping does not support it."""
    banks = {vote.bank for vote in votes if vote.region == region and vote.family == family and _supports(vote)}
    return tuple(bank for bank in FAMILY_BANKS[family] if bank in banks)


def _supports(vote: Vote) -> bool:
    """Detective's orientation: a smell (−1) supports change; every other code orients to 0."""
    return orient_for_change(_VOTE_VALUE.get(vote.code, 0)) == 1


def _code_and_detail(family: str, supports: tuple[str, ...], fenced: tuple[str, ...]) -> tuple[str, str]:
    if family in EXEMPT:
        return _exempt_code(supports, fenced)
    code = controller_verdict(len(supports), len(fenced)).lower()
    return code, f"supports {_listed(supports)}; {len(fenced)} fence(s)"


def _exempt_code(supports: tuple[str, ...], fenced: tuple[str, ...]) -> tuple[str, str]:
    """An exempt finding: a fence makes it destructive; otherwise the finding is itself the constructive signal.
    Reached only when the family has a support or a fence (see _family_verdict)."""
    if fenced:
        return "destructive", f"fenced by {len(fenced)} warrant(s) against an exempt finding"
    if not supports:
        raise ValueError("an exempt family with no fence must have a support")  # _family_verdict guarantees this
    return "constructive", EXEMPT_DETAIL


def _listed(banks: tuple[str, ...]) -> str:
    return ", ".join(banks) if banks else "none"

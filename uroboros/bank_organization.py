"""The organization bank (docs/FORM.md, The banks; docs/BUILD_SPEC.md, L6; DETERMINISTIC_SICP §4.1).

In the single-module build every region votes "unmeasured": placement is fixed by the declarations, and in one module there
is no import graph to read. The import graph is read in the multi-module phase (L8).

The 2026-12-05 ruling in docs/rulings.md says this bank "votes 0 in the single-module build". That zero is the
not-measured zero: FORM.md says "a bank whose input was not measured votes 0", and "we did not measure this" and "we
measured it and it is clean" never render identically. So the vote is code "unmeasured", not "0" (the code "0" is the
measured no-opinion).

Frozen interface (L6, unit 5):
    votes(source, module) -> tuple[Vote, ...]: one Vote per region, in source order (detective_banks.regions).

Standard library and uroboros.detective_banks only.
"""

from uroboros.detective_banks import UNMEASURED, Vote, regions

BANK = "organization"
_DETAIL = (
    "the declarations fix placement in a single-module build; the import graph is read in the multi-module phase (L8)"
)


def votes(source: str, module: str) -> tuple[Vote, ...]:
    """One unmeasured Vote per region: placement is not read in a single-module build."""
    return tuple(Vote(BANK, path, UNMEASURED, None, "not read", _DETAIL) for path, _node in regions(source, module))

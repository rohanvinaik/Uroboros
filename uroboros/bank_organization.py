"""The organization bank (docs/FORM.md, The banks; docs/BUILD_SPEC.md, L6; DETERMINISTIC_SICP §4.1).

In the single-module build every region votes "unmeasured": placement is fixed by the declarations, and in one module there
is no import graph to read. The import graph is read in the multi-module phase (L8). Rohan's ruling (2026-12-05): the
organization bank votes 0 in the single-module build and reads the import graph in L8.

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

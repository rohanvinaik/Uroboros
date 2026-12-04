"""Entry contexts and the scope formula (docs/INTENT_LANGUAGE.md, Entry contexts; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 4):
    UNIT_KINDS: ("module", "class", "method", "function", "export").
    Unit(kind, path): frozen dataclass; kind validated against UNIT_KINDS; path is a tuple of names.
    Scope(unit, event=None): frozen dataclass; event is an optional anchoring event in a history.
    applies(scope, context) -> bool:
        export scope: applies iff context.path == scope.unit.path.
        otherwise: applies iff scope.unit.path is a prefix of context.path (a class obligation applies to its methods).

Standard library only.
"""

from dataclasses import dataclass

UNIT_KINDS: tuple[str, ...] = ("module", "class", "method", "function", "export")


@dataclass(frozen=True)
class Unit:
    kind: str
    path: tuple[str, ...]

    def __post_init__(self):
        if self.kind not in UNIT_KINDS:
            raise ValueError(f"unknown unit kind: {self.kind}")


@dataclass(frozen=True)
class Scope:
    unit: Unit
    event: str | None = None


def applies(scope: Scope, context: Unit) -> bool:
    """Whether an obligation with this scope speaks in the asked entry context."""
    if scope.unit.kind == "export":
        return context.path == scope.unit.path
    width = len(scope.unit.path)
    return context.path[:width] == scope.unit.path

"""Typed values and exact-typed equality (docs/INTENT_LANGUAGE.md, Primitives; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 1):
    SORTS: tuple of the ten sort names.
    PROPERTIES: dict sort -> frozenset of property names ("ordered", "mutable", "keyed").
    sort_of(value) -> str: the exact sort of a value. bool is "bool", never "int". ValueError for any other type.
    same(a, b) -> bool: exact-typed and recursive. 1 is not True; 1 is not 1.0; [1] is not (1,). Sets, frozensets and
        dict items (key and value together) match one-to-one: each element of one side is used at most once, so {nan, nan} is not {nan, 1.0}.
    has_property(sort, prop) -> bool: ValueError for a sort not in SORTS.
    Raised(exception): frozen dataclass; the outcome "the call raised an exception of this class" (S15). Not a sort:
        sort_of(Raised) is ValueError. ValueError also for an exception name that is not a Python identifier or is a keyword.
        same(a, b) on a Raised: equal only to a Raised of the same exception, and to nothing else (S16).
    is_raised(value) -> bool.

Standard library only.
"""

import keyword
import math
from dataclasses import dataclass
from typing import TypeGuard

SORTS: tuple[str, ...] = ("int", "bool", "float", "str", "none", "list", "tuple", "dict", "set", "frozenset")

PROPERTIES: dict[str, frozenset[str]] = {
    "int": frozenset({"ordered"}),
    "float": frozenset({"ordered"}),
    "str": frozenset({"ordered"}),
    "list": frozenset({"ordered", "mutable"}),
    "tuple": frozenset({"ordered"}),
    "dict": frozenset({"mutable", "keyed"}),
    "set": frozenset({"mutable"}),
    "bool": frozenset(),
    "none": frozenset(),
    "frozenset": frozenset(),
}

_SORT_BY_TYPE: dict[type, str] = {
    bool: "bool",
    int: "int",
    float: "float",
    str: "str",
    type(None): "none",
    list: "list",
    tuple: "tuple",
    dict: "dict",
    set: "set",
    frozenset: "frozenset",
}


@dataclass(frozen=True)
class Raised:
    """The outcome of a call that raised an exception of this class (docs/BUILD_SPEC.md, Phase 2C, S15)."""

    exception: str

    def __post_init__(self):
        if not self.exception.isidentifier() or keyword.iskeyword(self.exception):
            raise ValueError(f"not an exception name: {self.exception!r}")


def is_raised(value: object) -> TypeGuard[Raised]:
    """Whether a value is a raise."""
    return isinstance(value, Raised)


def sort_of(value: object) -> str:
    """The exact sort of a value. ValueError for a type outside SORTS (subclasses included)."""
    try:
        return _SORT_BY_TYPE[type(value)]
    except KeyError:
        raise ValueError(f"no sort for type {type(value).__name__}") from None


def same(a: object, b: object) -> bool:
    """Exact-typed, recursive equality. A Raised is equal only to a Raised of the same exception (S16)."""
    if is_raised(a) or is_raised(b):
        return is_raised(a) and is_raised(b) and a.exception == b.exception
    sort = sort_of(a)
    if type(a) is not type(b):
        return False
    if sort in ("bool", "int", "str", "none"):
        return a == b
    if isinstance(a, float) and isinstance(b, float):
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b)
        return a == b and math.copysign(1.0, a) == math.copysign(1.0, b)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return _same_dict(a, b)
    if isinstance(a, (set, frozenset)) and isinstance(b, (set, frozenset)):
        return _same_set(a, b)
    return False


def _same_set(a, b) -> bool:
    """One-to-one: each element of b is matched by at most one element of a, so {nan, nan} is not {nan, 1.0}."""
    if len(a) != len(b):
        return False
    unmatched = list(b)
    for x in a:
        index = next((i for i, y in enumerate(unmatched) if same(x, y)), None)
        if index is None:
            return False
        del unmatched[index]
    return True


def _same_dict(a: dict, b: dict) -> bool:
    """Items match one-to-one: each (key, value) of a is paired with an unused item of b whose key and value are
    both same, so the pairing of one key cannot hide a better one for another."""
    if len(a) != len(b):
        return False
    unmatched = list(b.items())
    for key, value in a.items():
        index = next((i for i, (k, v) in enumerate(unmatched) if same(key, k) and same(value, v)), None)
        if index is None:
            return False
        del unmatched[index]
    return True


def has_property(sort: str, prop: str) -> bool:
    """Whether a sort carries a property. ValueError for a sort not in SORTS."""
    if sort not in SORTS:
        raise ValueError(f"unknown sort: {sort}")
    return prop in PROPERTIES[sort]

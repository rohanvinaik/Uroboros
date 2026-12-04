"""Typed values and exact-typed equality (docs/INTENT_LANGUAGE.md, Primitives; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 1):
    SORTS: tuple of the ten sort names.
    PROPERTIES: dict sort -> frozenset of property names ("ordered", "mutable", "keyed").
    sort_of(value) -> str: the exact sort of a value. bool is "bool", never "int". ValueError for any other type.
    same(a, b) -> bool: exact-typed and recursive. 1 is not True; 1 is not 1.0; [1] is not (1,).
    has_property(sort, prop) -> bool: ValueError for a sort not in SORTS.

Standard library only.
"""

import math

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


def sort_of(value: object) -> str:
    """The exact sort of a value. ValueError for a type outside SORTS (subclasses included)."""
    try:
        return _SORT_BY_TYPE[type(value)]
    except KeyError:
        raise ValueError(f"no sort for type {type(value).__name__}") from None


def same(a: object, b: object) -> bool:
    """Exact-typed, recursive equality."""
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
        if len(a) != len(b):
            return False
        for ka, va in a.items():
            match = next((kb for kb in b if same(ka, kb)), _MISSING)
            if match is _MISSING or not same(va, b[match]):
                return False
        return True
    if isinstance(a, (set, frozenset)) and isinstance(b, (set, frozenset)):
        if len(a) != len(b):
            return False
        return all(any(same(x, y) for y in b) for x in a)
    return False


_MISSING: object = object()


def has_property(sort: str, prop: str) -> bool:
    """Whether a sort carries a property. ValueError for a sort not in SORTS."""
    if sort not in SORTS:
        raise ValueError(f"unknown sort: {sort}")
    return prop in PROPERTIES[sort]

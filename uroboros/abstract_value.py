"""The abstract value of a class: its state roles, their abstract sorts, and the solver's keys (docs/INTENT_LANGUAGE.md, State and effects; docs/BUILD_SPEC.md, Phase 2M, unit 1).

Frozen interface (Phase 2M, unit 1):
    ABSTRACT_SORTS = ("map", "set", "sequence", "counter", "scalar").
    RESERVED_EVENTS = ("before", "after"): the events of the call under obligation.
    StateRole(name, abstract, element_sorts): frozen. abstract is in ABSTRACT_SORTS; element_sorts is (key, value) for a map,
        (element,) for a set or sequence, () for a counter, (the sort,) for a scalar. ValueError for an unknown abstract sort,
        the wrong number of element sorts, an element sort outside values.SORTS, or a name that is not an identifier.
        StateRole.concrete: map "dict", set "set", sequence "list", counter "int", scalar its sort.
    AbstractValue(id, unit, roles, status, provenance): frozen. unit is the class path; roles a tuple of StateRole. ValueError:
        no roles, a duplicate role name, a role named "before" or "after", and a status and provenance that the rules of an
        Obligation refuse (obligations._validate).
    state_roles(av) -> dict[str, str]: role name -> concrete sort.
    role_key(role, event) -> str: "values@before", the solver's key; ValueError for an event outside RESERVED_EVENTS.
    constructor_path(unit) -> tuple[str, ...]: the class path plus "__init__".

Standard library only, and the values and obligations rules it reuses.
"""

from dataclasses import dataclass

from uroboros import obligations, values

ABSTRACT_SORTS: tuple[str, ...] = ("map", "set", "sequence", "counter", "scalar")
RESERVED_EVENTS: tuple[str, ...] = ("before", "after")

# The number of element sorts each abstract sort takes, and the concrete sort of each one that is not a scalar's.
_ARITY: dict[str, int] = {"map": 2, "set": 1, "sequence": 1, "counter": 0, "scalar": 1}
_CONCRETE: dict[str, str] = {"map": "dict", "set": "set", "sequence": "list", "counter": "int"}


@dataclass(frozen=True)
class StateRole:
    name: str
    abstract: str
    element_sorts: tuple[str, ...]

    def __post_init__(self):
        if self.abstract not in ABSTRACT_SORTS:
            raise ValueError(f"unknown abstract sort: {self.abstract}")
        if len(self.element_sorts) != _ARITY[self.abstract]:
            raise ValueError(f"{self.abstract} takes {_ARITY[self.abstract]} element sorts, got {len(self.element_sorts)}")
        for sort in self.element_sorts:
            if sort not in values.SORTS:
                raise ValueError(f"element sort outside the value sorts: {sort}")
        if not self.name.isidentifier():
            raise ValueError(f"a role name is an identifier: {self.name!r}")

    @property
    def concrete(self) -> str:
        if self.abstract == "scalar":
            return self.element_sorts[0]
        return _CONCRETE[self.abstract]


@dataclass(frozen=True)
class AbstractValue:
    id: str
    unit: tuple[str, ...]
    roles: tuple[StateRole, ...]
    status: str
    provenance: obligations.Provenance

    def __post_init__(self):
        if not self.roles:
            raise ValueError("an abstract value has at least one role")
        names = [role.name for role in self.roles]
        if len(set(names)) != len(names):
            raise ValueError("an abstract value has two roles of one name")
        for name in names:
            if name in RESERVED_EVENTS:
                raise ValueError(f"a role is named for a reserved event: {name}")
        # The rules of an Obligation's status and provenance; a declaration has no sign, so the sign is a fixed valid one.
        obligations._validate("required", self.status, self.provenance)


def state_roles(av: AbstractValue) -> dict[str, str]:
    """Role name -> concrete sort, in the declaration's order."""
    return {role.name: role.concrete for role in av.roles}


def role_key(role: str, event: str) -> str:
    """The solver's key for a role read at an event: "values@before"."""
    if event not in RESERVED_EVENTS:
        raise ValueError(f"an event outside the reserved events: {event}")
    return f"{role}@{event}"


def constructor_path(unit: tuple[str, ...]) -> tuple[str, ...]:
    """The unit of a class's constructor: the class path and "__init__" (Phase 2M, M-S2)."""
    return tuple(unit) + ("__init__",)

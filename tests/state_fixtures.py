"""Shared fixtures of the Phase 2M tests (docs/BUILD_SPEC.md, Phase 2M, the order's frames): the Store, Tally and Line classes with their
abstract values and the obligations the units' tables name. A helper module, not a test."""

import dataclasses

from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import Brief, read_brief
from uroboros.frame_default import defaults
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role, Term

SPAN = Provenance("brief", (0, 5))

STORE_DECLARATIONS = """
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...
    def drop(self, key: str) -> None: ...
    def size(self) -> int: ...
"""
STORE = ("m", "Store")
BEFORE, AFTER = AtEvent("values", "before"), AtEvent("values", "after")
KEY, VALUE, RESULT = Role("key", "str"), Role("value", "int"), Role("result", "int")
STORE_VALUE = AbstractValue("av1", STORE, (StateRole("values", "map", ("str", "int")),), "known", SPAN)


def store_brief() -> Brief:
    return dataclasses.replace(read_brief("A store.", "m", STORE_DECLARATIONS), abstract=(STORE_VALUE,))


def ob(oid: str, cls: tuple[str, ...], method: str, body: Term, applicability: Term = Lit(True), sign: str = "required",
       status: str = "known") -> Obligation:
    return Obligation(oid, sign, body, Scope(Unit("method", cls + (method,))), status, SPAN, applicability)


def eq(left: Term, right: Term) -> Term:
    return Op("eq", (left, right))


def store_ob(oid: str, method: str, body: Term, applicability: Term = Lit(True)) -> Obligation:
    return ob(oid, STORE, method, body, applicability)


C = store_ob("C", "__init__", eq(AFTER, Lit({})))
P = store_ob("P", "put", eq(AFTER, Op("put", (BEFORE, KEY, VALUE))))
G = store_ob("G", "get", eq(RESULT, Op("getitem", (BEFORE, KEY))))
D = store_ob("D", "drop", eq(AFTER, Op("delete", (BEFORE, KEY))))
S = store_ob("S", "size", eq(RESULT, Op("len", (BEFORE,))))
# Two worked examples lifted to premises: they name the keys "a" and "b" and the values 1 and 2, which the planner's domains then hold.
A1 = store_ob("A1", "get", eq(RESULT, Lit(1)), Op("and", (eq(KEY, Lit("a")), eq(BEFORE, Lit({"a": 1})))))
B2 = store_ob("B2", "get", eq(RESULT, Lit(2)), Op("and", (eq(KEY, Lit("b")), eq(BEFORE, Lit({"b": 2})))))
KNOWN = (C, P, G, D, S)
NAMED = KNOWN + (A1, B2)


def premises(brief: Brief, *known: Obligation) -> tuple[Obligation, ...]:
    """The known obligations with the frame defaults of the brief."""
    return tuple(known) + defaults(brief, tuple(known))

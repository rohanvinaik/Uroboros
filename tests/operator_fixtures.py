"""Shared fixtures for the operator tests (L3): a DocStore brief, a history and an expression obligation on it.

The history is the approved relation: restored_expiry == restore_time + (original_expiry - capture_time), with the
calls capture (expiry_e1), now (now_e2), now (now_e3) and restore (r). Standard library only.
"""

from uroboros.brief import read_brief
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role

BRIEF_TEXT = "A document store keeps each document for its lifetime. Restoring keeps the remaining lifetime."

DECLARATIONS = '''
class DocStore:
    def __init__(self) -> None: ...
    def capture(self, key: str) -> int: ...
    def now(self) -> int: ...
    def restore(self, key: str) -> int: ...

def size(n: int) -> int: ...

def pick(a: int, b: int) -> int: ...
'''

INT = "int"
SPAN = (0, 5)


def brief():
    return read_brief(BRIEF_TEXT, "docs", DECLARATIONS)


def store_history(assertion):
    """The DocStore history with one assert at the final event, e4, whose term is assertion."""
    calls = (
        Call("e0", None, "DocStore", (), (), "store"),
        Call("e1", "store", "capture", (Lit("k"),), (), "expiry_e1"),
        Call("e2", "store", "now", (), (), "now_e2"),
        Call("e3", "store", "now", (), (), "now_e3"),
        Call("e4", "store", "restore", (Lit("k"),), (), "r"),
    )
    return History(calls, (Expect("e4", "assert", term=assertion),))


def relation_term():
    """r == now_e3 + (expiry_e1 - now_e2)."""
    return Op(
        "eq",
        (
            Role("r", INT),
            Op("add", (Role("now_e3", INT), Op("sub", (Role("expiry_e1", INT), Role("now_e2", INT))))),
        ),
    )


def history_obligation(assertion=None, sign="required", oid="h1"):
    return HistoryObligation(
        id=oid,
        sign=sign,
        history=store_history(relation_term() if assertion is None else assertion),
        params=(),
        grounding=(),
        scope=Scope(Unit("function", ("docs", "size"))),
        status="known",
        provenance=Provenance("brief", SPAN),
    )


def expression_obligation(body=None, sign="required", oid="o1", applicability=None):
    kwargs = {}
    if applicability is not None:
        kwargs["applicability"] = applicability
    return Obligation(
        id=oid,
        sign=sign,
        body=Op("lt", (Role("n", INT), Lit(10))) if body is None else body,
        scope=Scope(Unit("function", ("docs", "size"))),
        status="known",
        provenance=Provenance("brief", SPAN),
        **kwargs,
    )

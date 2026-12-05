"""The duplication bank (docs/FORM.md, The banks; docs/BUILD_SPEC.md, L6; DETERMINISTIC_SICP §4.1).

A block is a run of at least two consecutive statements in one body. That floor is Detective's statement minimum
(`Detective/decompose.py:1081`, `find_extraction_candidates(min_statements=2)`). Detective's complexity floor
(`decompose.py:32`, `_MIN_BLOCK_CC = 3`) is a separate gate for whether a block is worth extracting, and this bank does not
apply it. Detective caps block width at 20 statements (`decompose.py:31`), and this bank mirrors that bound: a block is at
most 19 statements wide, as Detective's exclusive enumeration bound gives. Its key is its structure after two reductions:
local names are renamed by first occurrence (v0, v1, …), and each literal is replaced by a marker of its sort. Two blocks
with the same key are alpha-equivalent: the same computation on different names and different values of one sort.

A region votes −1 (family "deduplicate") when one of its blocks has the key of a block at another place: in another
region, or at a non-overlapping place in the same region. Otherwise +1. Near-twins that need a similarity threshold are not
read: no corpus norm exists for one (Law 5).

Frozen interface (L6, unit 4):
    votes(source, module) -> tuple[Vote, ...]: one Vote per region, in source order (detective_banks.regions).
    block_key(block, local_names) -> str: the canonical key of a run of statements (exposed for tests and for L7).

Standard library and uroboros.values only.
"""

import ast
import copy
from collections.abc import Iterator
from dataclasses import dataclass

from uroboros import detective_banks, values
from uroboros.detective_banks import UNMEASURED, Region, Vote

BANK = "duplication"
FAMILY = "deduplicate"
MIN_BLOCK = 2  # the statements in a block: the approved rule (rulings, 2026-12-05); Detective's statement floor
# Detective caps block width at 20 (decompose.py:31) to bound the enumeration's cost, and its enumeration stops before
# start + 20 (decompose.py:1102, an exclusive bound): its widest block is 19 statements. This bank mirrors that bound.
MAX_BLOCK_EXCLUSIVE = 20
_STATEMENT_LISTS = ("body", "orelse", "finalbody")


@dataclass(frozen=True)
class Place:
    """One block's place in the source: its region, its line span, and the identities of its statements."""

    path: tuple[str, ...]
    first: int
    last: int
    statements: frozenset[int]


def votes(source: str, module: str) -> tuple[Vote, ...]:
    """One Vote per region of the source. Keys are read over all the regions together."""
    found = detective_banks.regions(source, module)
    index = _index(found)
    return tuple(_region_vote(path, node, index) for path, node in found)


def block_key(block: list[ast.stmt], local_names: frozenset[str]) -> str:
    """The canonical key of a run of statements: locals renamed by first occurrence, literals reduced to their sort."""
    canonical = _Canonical(local_names)
    renamed = [canonical.visit(copy.deepcopy(statement)) for statement in block]
    return ast.dump(ast.Module(body=renamed, type_ignores=[]))


def _index(found: tuple[Region, ...]) -> dict[str, list[Place]]:
    index: dict[str, list[Place]] = {}
    for path, node in found:
        names = _local_names(node)
        for key, place in _blocks(path, node, names):
            index.setdefault(key, []).append(place)
    return index


def _region_vote(
    path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef, index: dict[str, list[Place]]
) -> Vote:
    try:
        smells = _smells(path, node, index)
    except Exception as exc:  # noqa: BLE001 — a region whose blocks cannot be read is a non-measurement
        return Vote(BANK, path, UNMEASURED, None, "not read", f"could not read blocks: {type(exc).__name__}: {exc}")
    if not smells:
        return Vote(BANK, path, "+1", None, "no repeated block", "no block of two or more statements repeats elsewhere")
    detail = "; ".join(smells)
    return Vote(BANK, path, "-1", FAMILY, f"{len(smells)} repeated block(s)", detail)


def _smells(
    path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef, index: dict[str, list[Place]]
) -> list[str]:
    """The repeats of this region's blocks, each named with both places."""
    names = _local_names(node)
    smells: list[str] = []
    for key, mine in _blocks(path, node, names):
        others = [place for place in index.get(key, []) if not _overlaps(place, mine)]
        for other in others:
            smells.append(
                f"{_name(path)} lines {mine.first}–{mine.last} repeats "
                f"{_name(other.path)} lines {other.first}–{other.last}"
            )
    return smells


def _blocks(
    path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef, names: frozenset[str]
) -> Iterator[tuple[str, Place]]:
    """Every run of MIN_BLOCK or more consecutive statements in one body of the region, with its key and place."""
    for body in _bodies(node):
        for start in range(len(body)):
            for stop in range(start + MIN_BLOCK, min(len(body) + 1, start + MAX_BLOCK_EXCLUSIVE)):
                block = body[start:stop]
                place = Place(
                    path,
                    block[0].lineno,
                    block[-1].end_lineno or block[-1].lineno,
                    frozenset(id(statement) for statement in block),
                )
                yield block_key(block, names), place


def _bodies(node: ast.AST) -> Iterator[list[ast.stmt]]:
    """Every statement list in the node and its descendants (bodies, else and finally blocks, handler bodies)."""
    for child in ast.walk(node):
        for field in _STATEMENT_LISTS:
            value = getattr(child, field, None)
            if isinstance(value, list) and value and isinstance(value[0], ast.stmt):
                yield value


def _local_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> frozenset[str]:
    """The region's own names: its parameters, and every name it binds or deletes anywhere within it."""
    params = {arg.arg for arg in ast.walk(node.args) if isinstance(arg, ast.arg)}
    bound = {
        child.id
        for child in ast.walk(node)
        if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del))
    }
    return frozenset(params | bound)


def _overlaps(first: Place, second: Place) -> bool:
    return first.path == second.path and bool(first.statements & second.statements)


def _name(path: tuple[str, ...]) -> str:
    return ".".join(path)


class _Canonical(ast.NodeTransformer):
    """Renames names by first occurrence, and replaces each literal by a marker of its sort. A name is renamed when it is
    one of the region's locals, when a parameter of a lambda or nested def binds it, when an except clause binds it, or
    when it was bound earlier in the block (so its later uses follow the binder)."""

    def __init__(self, local_names: frozenset[str]) -> None:
        self._local = local_names
        self._renamed: dict[str, str] = {}

    def _rename(self, name: str) -> str:
        return self._renamed.setdefault(name, f"v{len(self._renamed)}")

    def visit_Name(self, node: ast.Name) -> ast.Name:
        if node.id in self._local or node.id in self._renamed:
            node.id = self._rename(node.id)
        return node

    def visit_arg(self, node: ast.arg) -> ast.arg:
        node.arg = self._rename(node.arg)
        return node

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> ast.ExceptHandler:
        if node.name is not None:
            node.name = self._rename(node.name)
        self.generic_visit(node)
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        node.value = _sort_marker(node.value)
        node.kind = None
        return node


def _sort_marker(value: object) -> str:
    """The sort of a literal, as the marker that replaces it. A value outside values.SORTS keeps its type's name."""
    try:
        return values.sort_of(value)
    except ValueError:
        return type(value).__name__

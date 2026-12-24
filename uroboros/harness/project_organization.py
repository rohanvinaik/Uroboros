"""Pure part of the checked project organization contract.

An author supplies a separate JSON contract describing structural
constraints on a project: how many modules it has, which module owns which
function, and which import edges between modules must or must not exist.
Designs still express the proposed layout elsewhere; this file only
validates the contract and compares it with a layout and an import graph.

Everything here is a pure function. Nothing reads files, mutates its
arguments, or calls a language model. The optional ``guidance`` strings are
advisory prose carried verbatim; no check ever consults them.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from graphlib import CycleError, TopologicalSorter
from typing import Any

from . import module_layout

INVALID = "project:organization_invalid"

CODE_MODULE_COUNT = "project:organization_module_count"
CODE_OWNER = "project:organization_owner"
CODE_REQUIRED_EDGE = "project:organization_required_edge"
CODE_FORBIDDEN_EDGE = "project:organization_forbidden_edge"

MODULE_COUNTS = (2, 3)

# Bounds keep the receipt wire small and the contract reviewable.
MAX_OWNERS = 64
MAX_EDGES = 64
MAX_GUIDANCE_ITEMS = 16
MAX_GUIDANCE_CHARS = 500

KEYS = ("module_count", "owners", "requires_edges", "forbids_edges", "guidance")

Edge = tuple[str, str]
Residual = dict[str, Any]


# --------------------------------------------------------------------------
# Validation: spellings first, set/dict operations only on checked values.
# --------------------------------------------------------------------------


def _require(ok: bool) -> None:
    if not ok:
        raise ValueError(INVALID)


def _no_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    decoded = dict(pairs)
    _require(len(decoded) == len(pairs))
    return decoded


def decode(data: bytes) -> dict[str, Any]:
    """Decode and validate persisted/explicit contract bytes, or raise INVALID."""
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_no_repeats)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(INVALID) from exc
    return validate(value)


def _is_function_name(x: Any) -> bool:
    return isinstance(x, str) and bool(module_layout._name(x))


def _is_module_name(x: Any) -> bool:
    return isinstance(x, str) and bool(module_layout._module(x))


def _module_count(value: Any) -> int:
    # type() is int excludes bool, which would otherwise pass as 1 or 0.
    _require(type(value) is int and value in MODULE_COUNTS)
    return value


def _owners(value: Any) -> dict[str, str]:
    _require(type(value) is dict and 0 < len(value) <= MAX_OWNERS)
    _require(all(_is_function_name(f) and _is_module_name(m) for f, m in value.items()))
    return {f: value[f] for f in sorted(value)}


def _edge_list(value: Any) -> list[Edge]:
    _require(type(value) is list and 0 < len(value) <= MAX_EDGES)
    for item in value:
        _require(type(item) is list and len(item) == 2)
        _require(all(_is_module_name(m) for m in item))
        _require(item[0] != item[1])
    edges = [(item[0], item[1]) for item in value]
    _require(len(set(edges)) == len(edges))
    return sorted(edges)


def _guidance(value: Any) -> list[str]:
    _require(type(value) is list and 0 < len(value) <= MAX_GUIDANCE_ITEMS)
    _require(
        all(
            type(s) is str and s.strip() and len(s) <= MAX_GUIDANCE_CHARS for s in value
        )
    )
    return list(value)


_FIELD_VALIDATORS = {
    "module_count": _module_count,
    "owners": _owners,
    "requires_edges": _edge_list,
    "forbids_edges": _edge_list,
    "guidance": _guidance,
}


def validate(value: Any) -> dict[str, Any]:
    """Return the canonical contract, or raise ValueError(INVALID).

    Only supplied fields appear in the result; absent fields stay absent and
    mean "no constraint". Guidance alone can inform the proposal.
    """
    _require(type(value) is dict)
    _require(all(type(k) is str and k in KEYS for k in value))
    _require(bool(value))

    checked = {k: _FIELD_VALIDATORS[k](value[k]) for k in KEYS if k in value}

    # Cross-field facts knowable without the command name.
    owner_modules = set(checked.get("owners", {}).values())
    required = checked.get("requires_edges", [])
    needed = owner_modules | {m for e in required for m in e}
    _require(len(needed) <= checked.get("module_count", max(MODULE_COUNTS)))
    graph: dict[str, set[str]] = {}
    for importer, imported in required:
        graph.setdefault(importer, set()).add(imported)
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError(INVALID) from exc
    _require(
        not (
            set(checked.get("requires_edges", ()))
            & set(checked.get("forbids_edges", ()))
        )
    )

    return {
        k: ([list(e) for e in v] if k.endswith("_edges") else v)
        for k, v in checked.items()
    }


# --------------------------------------------------------------------------
# Checks: each returns the first typed residual, or None when satisfied.
# --------------------------------------------------------------------------


def check_layout(
    spec: Mapping[str, Any], layout: Mapping[str, str], cli: Mapping[str, Any]
) -> Residual | None:
    """Compare module count and function owners with a proposed layout.

    The module set is the union of the layout's modules and the CLI module.
    """
    modules = set(layout.values()) | {cli["module"]}

    if "module_count" in spec and len(modules) != spec["module_count"]:
        return {
            "code": CODE_MODULE_COUNT,
            "required": spec["module_count"],
            "observed": len(modules),
            "modules": sorted(modules),
        }

    for function, required in spec.get("owners", {}).items():
        observed = layout.get(function)  # None when the function is unnamed
        if observed != required:
            return {
                "code": CODE_OWNER,
                "function": function,
                "required": required,
                "observed": observed,
            }
    return None


def check_edges(
    spec: Mapping[str, Any], edges: Mapping[str, list[str]]
) -> Residual | None:
    """Compare required and forbidden module edges with the import graph.

    Edges come from the concrete module_layout receipt, so this sees exactly
    the graph that function sees. A required edge whose importer is absent
    fails; a forbidden edge whose importer is absent holds.
    """

    def present(edge: list[str]) -> bool:
        importer, imported = edge
        return imported in edges.get(importer, ())

    for edge in spec.get("requires_edges", ()):
        if not present(edge):
            return {
                "code": CODE_REQUIRED_EDGE,
                "edge": list(edge),
                "required": True,
                "observed": False,
            }

    for edge in spec.get("forbids_edges", ()):
        if present(edge):
            return {
                "code": CODE_FORBIDDEN_EDGE,
                "edge": list(edge),
                "required": False,
                "observed": True,
            }
    return None
